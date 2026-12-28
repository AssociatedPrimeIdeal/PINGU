from scipy import ndimage
from scipy.spatial import cKDTree
import networkx as nx
import numpy as np

from pingu.algorithms.centerline.graph import (
    _edge_is_in_label,
    _sample_graph_labels,
    graph_to_networkx,
)
from pingu.core.models import GraphData, validate_junction_cluster_parameters
from pingu.runtime.tasks import check_cancelled


def _rank(network):
    return int(network.number_of_edges() - network.number_of_nodes()
               + nx.number_connected_components(network))


def _components_preserved(original, current):
    retained = set(current)
    for component in original:
        remaining = component & retained
        if not remaining or not nx.is_connected(current.subgraph(remaining)):
            return False
    return True


def _route_label_interfaces(graph, segmentation_labels, spacing=(1, 1, 1), *,
                               origin=(0, 0, 0), enabled=True,
                               max_extent_voxels=0.0, min_cycle_rank=2):
    enabled, max_extent_voxels, min_cycle_rank = validate_junction_cluster_parameters(
        enabled, max_extent_voxels, min_cycle_rank)
    points = np.asarray(graph.points, dtype=float).reshape(-1, 3)
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Junction-cluster spacing must contain three positive finite values")
    if not np.all(np.isfinite(points)):
        raise ValueError("Junction-cluster points must be finite")
    network = graph_to_networkx(graph)
    report = {"schema": "pingu.junction_cluster_cleanup.v1",
        "algorithm": "junction_cluster_shortest_paths", "status": "unchanged",
        "stage": "after_triangle_contraction_before_flow_filter",
        "enabled": enabled, "max_extent_voxels": max_extent_voxels,
        "extent_limit_applied": max_extent_voxels > 0,
        "min_cycle_rank": min_cycle_rank, "minimum_node_degree": 3,
        "cycle_rank_before": _rank(network), "cycle_rank_after": _rank(network),
        "detected_cluster_count": 0, "candidate_count": 0, "simplified_cluster_count": 0,
        "removed_edge_count": 0, "removed_node_count": 0,
        "protected_edge_count": 0, "unknown_node_count": 0,
        "original_endpoints_preserved": True, "interface_ports_preserved": True,
        "component_connectivity_preserved": True, "label_component_connectivity_preserved": True,
        "boundary_ports_preserved": True, "outside_edges_preserved": True,
        "clusters": [], "removed_edges": []}
    if not enabled:
        report.update(status="disabled", reason="disabled_by_configuration")
        return graph, report
    if segmentation_labels is None:
        report.update(status="skipped", reason="label_volume_unavailable")
        return graph, report
    labels = np.asarray(segmentation_labels)
    if labels.ndim != 3:
        raise ValueError("Junction-cluster cleanup requires a 3-D label volume")
    if not len(points) or not network.number_of_edges():
        return graph, report
    node_labels = _sample_graph_labels(points, labels, spacing, origin)
    report["unknown_node_count"] = int(np.count_nonzero(node_labels <= 0))
    original = network.copy()
    original_components = list(nx.connected_components(original))
    original_endpoints = {n for n, degree in original.degree() if degree == 1}

    def key(node):
        return tuple(np.round(points[node], 12))

    def edge_key(edge):
        return tuple(sorted((key(edge[0]), key(edge[1]))))

    owned, protected, interface_ports = {}, set(), set()
    for left, right in sorted(original.edges(), key=edge_key):
        value = int(node_labels[left])
        if (value > 0 and value == node_labels[right]
                and _edge_is_in_label(points[[left, right]], value, labels, spacing, origin)):
            owned.setdefault(value, nx.Graph()).add_edge(left, right)
        else:
            protected.add(tuple(sorted((int(left), int(right)))))
            interface_ports.update((int(left), int(right)))
    label_components = {value: list(nx.connected_components(local)) for value, local in owned.items()}
    report["protected_edge_count"] = len(protected)
    high_degree = original.subgraph([n for n, degree in original.degree() if degree >= 3])
    clusters = [set(component) for component in nx.connected_components(high_degree) if len(component) >= 3]
    clusters.sort(key=lambda component: tuple(sorted(key(node) for node in component)))
    removed = set()
    boundary_ports, cluster_edges = set(), set()
    for cluster_id, component in enumerate(clusters):
        nodes = sorted(component, key=key)
        patch = original.subgraph(nodes)
        extent = np.ptp(points[nodes] / spacing, axis=0)
        boundary = {n for n in component if any(other not in component for other in original[n])}
        boundary_ports.update(boundary)
        cluster_edges.update(tuple(sorted((int(a), int(b)))) for a, b in patch.edges())
        values, counts = np.unique(node_labels[nodes], return_counts=True)
        record = {"cluster_id": cluster_id, "status": "skipped",
            "input_node_indices": list(map(int, nodes)), "points_mm": points[nodes].tolist(),
            "input_node_count": len(nodes), "input_edge_count": patch.number_of_edges(),
            "cycle_rank_before": _rank(patch), "cycle_rank_after": _rank(patch),
            "extent_voxels": extent.tolist(),
            "bounds_mm": [points[nodes].min(axis=0).tolist(), points[nodes].max(axis=0).tolist()],
            "source_labels": {str(int(v)): int(c) for v, c in zip(values, counts)},
            "boundary_port_indices": list(map(int, sorted(boundary, key=key))),
            "boundary_port_points_mm": points[sorted(boundary, key=key)].tolist(),
            "removed_edge_count": 0, "label_patches": []}
        report["clusters"].append(record)
        report["detected_cluster_count"] += 1
        if record["cycle_rank_before"] < min_cycle_rank:
            record["reason"] = "cycle_rank_below_minimum"
            continue
        if max_extent_voxels > 0 and np.any(extent > max_extent_voxels + 1e-10):
            record["reason"] = "extent_exceeds_limit"
            continue
        if len({key(node) for node in component}) != len(component):
            record["reason"] = "coincident_graph_points"
            continue
        report["candidate_count"] += 1
        for value, local in sorted(owned.items()):
            local_patch = local.subgraph(component)
            parts = list(nx.connected_components(local_patch))
            parts.sort(key=lambda part: tuple(sorted(key(node) for node in part)))
            for part in parts:
                inner = local_patch.subgraph(part)
                if _rank(inner) == 0:
                    continue
                part = set(part)
                ports = {node for node in part if any(other not in part for other in network[node])}
                required = ports | (original_endpoints & part)
                detail = {"label": int(value), "status": "skipped",
                    "input_node_indices": list(map(int, sorted(part, key=key))),
                    "cycle_rank_before": _rank(inner), "cycle_rank_after": _rank(inner),
                    "required_node_indices": list(map(int, sorted(required, key=key))),
                    "interface_points_mm": points[sorted(required, key=key)].tolist(),
                    "removed_edge_count": 0}
                record["label_patches"].append(detail)
                if len(required) < 2:
                    detail["reason"] = "fewer_than_two_preserved_ports"
                    continue
                centre = points[sorted(part, key=key)].mean(axis=0)
                hub = min(part, key=lambda node: (float(np.linalg.norm(points[node] - centre)), key(node)))
                canonical = nx.Graph()
                canonical.add_nodes_from(sorted(part, key=key))
                for left, right in sorted(inner.edges(), key=edge_key):
                    left, right = sorted((left, right), key=key)
                    weight = float(np.linalg.norm(points[left] - points[right]))
                    canonical.add_edge(left, right, weight=weight)
                paths = nx.single_source_dijkstra_path(canonical, hub, weight="weight")
                keep = nx.Graph()
                for node in sorted(required, key=key):
                    keep.add_edges_from(zip(paths[node], paths[node][1:]))
                while True:
                    leaves = [node for node, degree in keep.degree() if degree == 1 and node not in required]
                    if not leaves:
                        break
                    keep.remove_nodes_from(leaves)
                if not required.issubset(keep) or not nx.is_tree(keep):
                    raise RuntimeError("Junction routing did not retain a connected interface tree")
                retained = {tuple(sorted((int(a), int(b)))) for a, b in keep.edges()}
                cut = {tuple(sorted((int(a), int(b)))) for a, b in inner.edges()} - retained
                network.remove_edges_from(cut)
                network.remove_nodes_from([node for node in part if network.degree(node) == 0 and node not in required])
                removed.update(cut)
                detail.update(status="simplified", hub_input_node_index=int(hub),
                    hub_mm=points[hub].tolist(), removed_edge_count=len(cut), cycle_rank_after=0)
                for left, right in sorted(cut, key=edge_key):
                    report["removed_edges"].append({"cluster_id": cluster_id, "label": int(value),
                        "input_node_indices": [left, right], "points_mm": points[[left, right]].tolist()})
                record["removed_edge_count"] += len(cut)
        record["cycle_rank_after"] = _rank(network.subgraph(component & set(network)))
        if record["removed_edge_count"]:
            record["status"] = "simplified"
            report["simplified_cluster_count"] += 1
        else:
            record["reason"] = "no_eligible_label_owned_patch"
    retained_edges = {tuple(sorted((int(a), int(b)))) for a, b in network.edges()}
    report.update(original_endpoints_preserved=original_endpoints.issubset(network),
        interface_ports_preserved=interface_ports.issubset(network),
        boundary_ports_preserved=boundary_ports.issubset(network),
        outside_edges_preserved=({tuple(sorted((int(a), int(b)))) for a, b in original.edges()} - cluster_edges).issubset(retained_edges),
        component_connectivity_preserved=_components_preserved(original_components, network),
        label_component_connectivity_preserved=all(
            _components_preserved(label_components[value], local.edge_subgraph(
                [edge for edge in local.edges() if tuple(sorted(edge)) not in removed]))
            for value, local in owned.items()))
    if (not protected.issubset(retained_edges) or not all(report[name] for name in (
            "original_endpoints_preserved", "interface_ports_preserved",
            "boundary_ports_preserved", "outside_edges_preserved",
            "component_connectivity_preserved", "label_component_connectivity_preserved"))):
        raise RuntimeError("Junction cleanup changed a protected interface, endpoint or component")
    if not removed:
        return graph, report
    used = sorted(network.nodes())
    lookup = {node: index for index, node in enumerate(used)}
    edges = np.asarray([[lookup[a], lookup[b]] for a, b in sorted(retained_edges)], dtype=int).reshape(-1, 2)
    cleaned = GraphData(points=points[used].copy(), edges=edges)
    report.update(status="simplified", cycle_rank_after=_rank(network),
        removed_edge_count=len(removed), removed_node_count=len(points) - len(used),
        retained_input_node_indices=list(map(int, used)))
    return cleaned, report


def simplify_junction_clusters(graph, segmentation_labels, spacing=(1, 1, 1), *,
                               origin=(0, 0, 0), enabled=True,
                               max_extent_voxels=0.0, min_cycle_rank=2,
                               flow=None, flow_spacing=None, flow_origin=(0, 0, 0)):
    routed, report = _route_label_interfaces(
        graph, segmentation_labels, spacing, origin=origin, enabled=enabled,
        max_extent_voxels=max_extent_voxels, min_cycle_rank=min_cycle_rank)
    if not enabled or segmentation_labels is None:
        return routed, report
    cleaned, local = simplify_remaining_junctions(
        routed, segmentation_labels, spacing, report, flow, flow_spacing,
        origin=origin, flow_origin=flow_origin, min_cycle_rank=min_cycle_rank)
    report['schema'] = 'pingu.junction_cluster_cleanup.v2'
    report['local_cleanup'] = local
    report['algorithm'] = 'junction_label_routes_and_contact_cleanup'
    report['interface_port_policy'] = 'preserve_external_ports_and_each_contact_patch'
    if not local['removed_edges']:
        return routed, report
    report['label_routing_removed_edge_count'] = report['removed_edge_count']
    report['removed_edge_count'] += local['removed_edges']
    report['removed_node_count'] = len(graph.points)-len(cleaned.points)
    original_index = {tuple(point): index for index, point in enumerate(graph.points)}
    report['retained_input_node_indices'] = [int(original_index[tuple(point)]) for point in cleaned.points]
    report['cycle_rank_after'] = local['after_cycles']
    report['status'] = 'simplified'
    lookup = {tuple(point): index for index, point in enumerate(graph.points)}
    for points in local['removed_edge_points_mm']:
        report['removed_edges'].append(dict(reason='local_junction_routing', points_mm=points,
            input_node_indices=[int(lookup[tuple(p)]) for p in points]))
    for cluster in report['clusters']:
        detail = next((r for r in local['clusters'] if r['cluster_id'] == cluster['cluster_id']), None)
        if detail is not None:
            cluster['local_cleanup'] = detail
            if detail['status'] == 'simplified':
                cluster.update(status='simplified', cycle_rank_after=detail['after_cycles'])
                cluster['removed_edge_count'] += detail['removed_edges']
                cluster.pop('reason', None)
    report['simplified_cluster_count'] = sum(c['status'] == 'simplified' for c in report['clusters'])
    return cleaned, report


def rank(g):
    return g.number_of_edges() - len(g) + nx.number_connected_components(g) if len(g) else 0

def simplify_remaining_junctions(graph, labels, spacing, old_report, flow=None, flow_spacing=None, *, origin=(0, 0, 0), flow_origin=(0, 0, 0), min_cycle_rank=2):
    points = np.asarray(graph.points)
    spacing = np.asarray(spacing)
    origin = np.asarray(origin)
    net = graph_to_networkx(graph)
    original = net.copy()
    lookup = {tuple(p): i for i, p in enumerate(points)}
    values = _sample_graph_labels(points, labels, spacing, origin)
    candidates = [c for c in old_report.get('clusters', []) if c['cycle_rank_before'] >= max(2, min_cycle_rank) and c.get('reason') not in {'coincident_graph_points', 'extent_exceeds_limit'}]
    candidates = [c for c in candidates if rank(net.subgraph([lookup[tuple(p)] for p in c['points_mm'] if tuple(p) in lookup])) > 0]
    if not candidates:
        return (graph, dict(schema='pingu.local_junction_routes.v1', before_cycles=rank(net), after_cycles=rank(net), removed_edges=0, removed_nodes=0, checks={}, clusters=[], removed_edge_points_mm=[]))
    key = lambda n: tuple(points[n])
    edge = lambda a, b: tuple(sorted((int(a), int(b))))
    original_edges = {edge(a, b) for a, b in net.edges()}
    old_ends = {n for n, d in net.degree() if d == 1}
    lo = np.maximum(np.floor((points.min(0) - origin) / spacing).astype(int) - 3, 0)
    hi = np.minimum(np.ceil((points.max(0) - origin) / spacing).astype(int) + 4, labels.shape)
    crop = labels[tuple((slice(a, b) for a, b in zip(lo, hi)))]
    edt = ndimage.distance_transform_edt(np.pad(crop > 0, 1), sampling=spacing)
    ijk = np.clip(np.rint((points - origin) / spacing - lo + 1).astype(int), 0, np.asarray(edt.shape) - 1)
    radii = edt[tuple(ijk.T)]
    velocity = None
    if flow is not None:
        field = np.asarray(flow)
        native_spacing = np.asarray(flow_spacing if flow_spacing is not None else spacing, dtype=float)
        if field.ndim != 5 or field.shape[-1] != 3:
            raise ValueError('Junction flow must have shape (X, Y, Z, T, 3)')
        if native_spacing.shape != (3,) or not np.all(np.isfinite(native_spacing)) or np.any(native_spacing <= 0):
            raise ValueError('Junction flow spacing must contain three positive finite values')
        vox = np.clip(np.rint((points - np.asarray(flow_origin)) / native_spacing).astype(int), 0, np.asarray(field.shape[:3]) - 1)
        samples = field[tuple(vox.T)]
        finite = np.isfinite(samples)
        counts = finite.sum(1)
        velocity = np.divide(np.where(finite, samples, 0).sum(1), counts, out=np.zeros((len(points), 3)), where=counts > 0)

    def metrics(a, b):
        v = points[b] - points[a]
        length = float(np.linalg.norm(v))
        radius = float(0.5 * (radii[a] + radii[b]))
        alignment = None
        if velocity is not None:
            f = 0.5 * (velocity[a] + velocity[b])
            den = np.linalg.norm(f) * length
            if den > 1e-10:
                alignment = float(abs(np.dot(f, v)) / den)
        cost = length / (0.5 * spacing.min() + radius) ** 2 * (1 + 0.5 * (1 - (alignment if alignment is not None else 1.0)))
        return dict(length_mm=length, radius_mm=radius, absolute_mean_flow_alignment=alignment, cost=float(cost))

    def weight(a, b, _):
        return metrics(a, b)['cost']
    original_components = list(nx.connected_components(original))
    label_components = {int(v): list(nx.connected_components(original.subgraph(np.flatnonzero(values == v)))) for v in np.unique(values) if v > 0}
    records = []
    all_scope = set()
    protected = set(old_ends)

    def validate(scope):
        retained = {edge(a, b) for a, b in net.edges()}
        used = set(net)
        return dict(no_new_edges=retained <= original_edges, original_endpoints_preserved=old_ends <= used, boundary_ports_preserved=protected <= used, outside_region_edges_preserved=original_edges - scope <= retained, component_connectivity_preserved=all((bool(c & used) and nx.is_connected(net.subgraph(c & used)) for c in original_components)), label_component_connectivity_preserved=all((bool(c & used) and nx.is_connected(net.subgraph(c & used)) for comps in label_components.values() for c in comps)))
    for cluster in candidates:
        check_cancelled()
        nodes = {lookup[tuple(p)] for p in cluster['points_mm'] if tuple(p) in lookup and lookup[tuple(p)] in net}
        if len(nodes) < 3 or rank(net.subgraph(nodes)) == 0:
            continue
        previous = net.copy()
        previous_protected = set(protected)
        previous_scope = set(all_scope)
        all_scope.update((edge(a, b) for a, b in original.subgraph(nodes).edges()))
        ports = {n for n in nodes if any((x not in nodes for x in net[n]))}
        protected.update(ports)
        rec = dict(cluster_id=cluster['cluster_id'], input_nodes=len(nodes), before_cycles=rank(net.subgraph(nodes)), ports_mm=[points[n].tolist() for n in sorted(ports, key=key)], single_ports=[], contacts=[])
        for value in sorted(set(values[list(nodes)])):
            if value <= 0:
                continue
            local = net.subgraph([n for n in nodes if values[n] == value]).copy()
            for comp in list(nx.connected_components(local)):
                if rank(local.subgraph(comp)) < 2:
                    continue
                required = {n for n in comp if any((x not in comp for x in net[n]))} | comp & old_ends
                if len(required) != 1:
                    continue
                port = next(iter(required))
                part = nx.Graph()
                part.add_nodes_from(sorted(comp, key=key))
                part.add_edges_from(sorted(net.subgraph(comp).edges(), key=lambda e: tuple(sorted((key(e[0]), key(e[1]))))))
                distal = max(comp, key=lambda n: (float(np.linalg.norm(points[n] - points[port])), float(radii[n]), key(n)))
                route = nx.shortest_path(part, port, distal, weight=weight)
                keep = {edge(a, b) for a, b in zip(route, route[1:])}
                cut = {edge(a, b) for a, b in part.edges()} - keep
                net.remove_edges_from(cut)
                net.remove_nodes_from([n for n in comp if net.degree(n) == 0 and n not in required])
                protected.add(distal)
                rec['single_ports'].append(dict(label=int(value), before_cycles=rank(part), after_cycles=0, port_mm=points[port].tolist(), distal_mm=points[distal].tolist(), kept_path_mm=points[route].tolist(), removed_edges=len(cut)))
        nodes &= set(net)
        pairs = {tuple(sorted((int(values[a]), int(values[b])))) for a, b in net.subgraph(nodes).edges() if values[a] > 0 and values[b] > 0 and (values[a] != values[b])}
        for pair in sorted(pairs):
            check_cancelled()
            pidx = np.asarray(sorted(nodes))
            ll = np.maximum(np.floor((points[pidx].min(0) - origin) / spacing).astype(int) - 2, 0)
            hh = np.minimum(np.ceil((points[pidx].max(0) - origin) / spacing).astype(int) + 3, labels.shape)
            lab = labels[tuple((slice(a, b) for a, b in zip(ll, hh)))]
            a, b = pair
            aa = lab == a
            bb = lab == b
            faces = ndimage.generate_binary_structure(3, 1)
            contact = aa & ndimage.binary_dilation(bb, structure=faces) | bb & ndimage.binary_dilation(aa, structure=faces)
            cc, ncc = ndimage.label(contact, structure=np.ones((3, 3, 3)))
            coords = np.argwhere(cc > 0)
            if not len(coords):
                continue
            tree = cKDTree((coords + ll) * spacing + origin)
            patches = {}
            for u, v in list(net.subgraph(nodes).edges()):
                if tuple(sorted((int(values[u]), int(values[v])))) != pair:
                    continue
                distance, index = tree.query(0.5 * (points[u] + points[v]))
                if distance > 2 * spacing.min():
                    continue
                cid = int(cc[tuple(coords[index])])
                patches.setdefault(cid, []).append(edge(u, v))
            for cid, edges in sorted(patches.items()):
                if len(edges) < 2:
                    continue
                ordered = sorted(edges, key=lambda e: (metrics(*e)['cost'], tuple(sorted((key(e[0]), key(e[1]))))))
                cut = []
                for u, v in ordered[::-1]:
                    retained = [e for e in edges if net.has_edge(*e)]
                    if len(retained) <= 1:
                        break
                    net.remove_edge(u, v)
                    if nx.has_path(net.subgraph(nodes), u, v):
                        cut.append([u, v])
                    else:
                        net.add_edge(u, v)
                kept = [e for e in edges if net.has_edge(*e)]
                protected.update((n for e in kept for n in e))
                rec['contacts'].append(dict(labels=list(pair), contact_component=cid, before_edges=len(edges), after_edges=len(kept), removed_edges=len(cut), kept=[dict(points_mm=points[list(e)].tolist(), **metrics(*e)) for e in kept]))
        while set(previous.edges()) != set(net.edges()) or set(previous) != set(net):
            leaves = [n for n in nodes if n in net and net.degree(n) <= 1 and (n not in protected) and (values[n] > 0)]
            if not leaves:
                break
            net.remove_nodes_from(leaves)
        rec['checks'] = validate(all_scope)
        if not all(rec['checks'].values()):
            net = previous
            protected = previous_protected
            all_scope = previous_scope
            rec.update(status='retained', reason='connectivity_check_failed')
        else:
            rec['status'] = 'simplified' if {edge(a, b) for a, b in previous.edges()} != {edge(a, b) for a, b in net.edges()} else 'unchanged'
        rec.update(after_cycles=rank(net.subgraph(nodes & set(net))), remaining_nodes=len(nodes & set(net)), removed_edges=len({edge(a, b) for a, b in previous.edges()} - {edge(a, b) for a, b in net.edges()}))
        records.append(rec)
    retained = {edge(a, b) for a, b in net.edges()}
    removed = original_edges - retained
    checks = validate(all_scope)
    if not all(checks.values()):
        raise RuntimeError('Junction cleanup changed a protected endpoint or component')
    ids = sorted(net)
    index = {n: i for i, n in enumerate(ids)}
    out = GraphData(points=points[ids].copy(), edges=np.asarray([[index[a], index[b]] for a, b in sorted(retained)], int).reshape(-1, 2))
    report = dict(schema='pingu.local_junction_routes.v1', stage='after_label_routing_before_flow', before_cycles=rank(original), after_cycles=rank(net), removed_edges=len(removed), removed_nodes=len(points) - len(ids), checks=checks, clusters=records, removed_edge_points_mm=[points[[a, b]].tolist() for a, b in sorted(removed)], cost='length/(0.5*min_spacing+mean_radius)^2 * (1+0.5*(1-abs_mean_flow_alignment))', scope='existing junction clusters only')
    return (graph if not removed else out, report)
