from collections import Counter
import hashlib
import json

from scipy.ndimage import distance_transform_edt
import networkx as nx
import numpy as np

from pingu.algorithms.centerline.graph import (
    _sample_graph_labels,
    graph_to_networkx,
    weighted_flow_direction,
)
from pingu.core.models import (
    DEFAULT_LOOP_PATH_FLOW_THRESHOLD,
    GraphData,
    validate_cycle_cleanup_parameters,
)
from pingu.runtime.tasks import check_cancelled


def _rank(network):
    return network.number_of_edges() - network.number_of_nodes() + nx.number_connected_components(network)


def _chains(network, ports):
    stops = set(ports) | {node for node, degree in network.degree() if degree != 2}
    seen, result = set(), []

    def walk(start, following):
        chain = [start, following]
        seen.add(tuple(sorted((start, following))))
        previous, current = start, following
        while current not in stops:
            others = sorted(node for node in network[current] if node != previous)
            if not others:
                break
            nxt = others[0]
            edge = tuple(sorted((current, nxt)))
            if edge in seen:
                break
            seen.add(edge)
            chain.append(nxt)
            previous, current = current, nxt
        return chain

    for start in sorted(stops & set(network)):
        for following in sorted(network[start]):
            if tuple(sorted((start, following))) not in seen:
                result.append(walk(start, following))
    for left, right in sorted(tuple(sorted(edge)) for edge in network.edges()):
        if (left, right) not in seen:
            result.append(walk(left, right))
    return result


def _connectivity_preserved(original_components, remaining, required_nodes, interface_ports):
    kept_nodes = set(remaining)
    if not required_nodes.issubset(kept_nodes):
        return False
    for component in original_components:
        kept = component & kept_nodes
        if not kept:
            continue
        if not nx.is_connected(remaining.subgraph(kept)):
            return False
        if len(kept) == 1 and not kept.issubset(interface_ports):
            return False
    return True



def _chain_trial_preserves_connectivity(chain, remaining, required_nodes, interface_ports,
                                        original_components):
    if required_nodes.intersection(chain[1:-1]):
        return _connectivity_preserved(original_components, remaining, required_nodes, interface_ports)
    attachments = {node for node in (chain[0], chain[-1]) if node in remaining}
    if len(attachments) == 2:
        left, right = attachments
        return nx.has_path(remaining, left, right)
    if len(attachments) == 1:
        node = next(iter(attachments))
        return remaining.degree(node) > 0 or node in interface_ports
    return True


def _evaluate_chain(chain, points, node_labels, flow, labels, mask, spacing, origin, threshold, iteration):
    from pingu.algorithms.centerline.graph import weighted_flow_direction

    curve = points[np.asarray(chain, dtype=int)]
    direction = weighted_flow_direction(curve, flow, labels, mask, spacing, origin, include_phase_score=True)
    score = direction["phase_flow_confidence"]
    available = direction["flow_signal_available"] and score is not None and np.isfinite(score)
    geometry = tuple(map(tuple, np.round(curve, 9)))
    geometry = min(geometry, geometry[::-1])
    chain_labels = sorted({int(node_labels[n]) for n in chain})
    record = {
        "audit_id": hashlib.sha256(json.dumps((chain_labels, geometry)).encode()).hexdigest()[:16],
        "label": chain_labels[0] if len(chain_labels) == 1 else 0,
        "source_labels": chain_labels, "cross_label": len(chain_labels) > 1,
        "removal_unit": "flow_inconsistent_path", "input_node_indices": list(chain),
        "points_mm": curve.tolist(), "length_mm": float(np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()),
        "direction_status": direction["flow_direction_status"],
        "direction_confidence": direction["flow_confidence"],
        "flow_C": float(score) if available else None,
        "flow_alignment": float(direction["flow_alignment"]) if direction["flow_alignment"] is not None else None, "flow_threshold": threshold,
        "flow_evidence": direction, "decision": "retained", "evaluation_pass": iteration,
        "reason": "flow_C_at_or_above_threshold" if available else "flow_signal_unavailable",
    }
    priority = (round(float(score), 12), geometry) if available and score < threshold else None
    return record, priority


def _try_remove_chain(current, chain, required, ports, components, node_labels, values, preserve, fixed):
    edges = list(zip(chain, chain[1:]))
    edge_data = [(a, b, dict(current[a][b])) for a, b in edges]
    current.remove_edges_from(edges)
    isolated = [n for n in set(chain) if current.degree(n) == 0 and n not in required]
    node_data = [(n, dict(current.nodes[n])) for n in isolated]
    current.remove_nodes_from(isolated)
    reason = ""
    used_fixed_route = False
    if preserve:
        if values.difference(int(node_labels[n]) for n in current):
            reason = "preserve_positive_label_coverage"
        elif not _chain_trial_preserves_connectivity(chain, current, required, ports, components):
            used_fixed_route = bool(fixed.number_of_edges()) and _chain_trial_preserves_connectivity(
                chain, nx.compose(current, fixed), required, ports, components)
            if not used_fixed_route:
                reason = "preserve_component"
    if reason:
        current.add_nodes_from(node_data)
        current.add_edges_from(edge_data)
    return reason, used_fixed_route


def remove_intralabel_cycles(graph, segmentation_labels, spacing=(1, 1, 1), *,
                            support_mask=None, flow=None, temporal_mask=None, origin=(0, 0, 0),
                            flow_threshold=0.25, preserve_connectivity=True, flow_spacing=None,
                            native_labels=None, boundary_nodes=()):
    threshold, preserve_connectivity = validate_cycle_cleanup_parameters(flow_threshold, preserve_connectivity)
    network = graph_to_networkx(graph)
    report = {"schema": "pingu.flow_cycle_cleanup.v7", "connectivity_scope": "full_physical_graph", "status": "unchanged",
        "algorithm": "flow_alignment_filter", "sampling": "native_centerline_nearest", "flow_threshold": threshold,
        "score_aggregation": "sum_abs_per_phase",
        "preserve_connectivity": preserve_connectivity, "stage": "before_terminal_pruning",
        "policy": "all_positive_labels", "protect_original_endpoints": False, "cross_label_protection": False,
        "cycle_rank_before": int(_rank(network)), "cycle_rank_after": int(_rank(network)),
        "protected_edge_count": 0, "unknown_node_count": 0, "labels": [],
        "removed_paths": [], "rejected_paths": [], "path_evaluations": [], "protected_edges": [],
        "removed_edge_count": 0, "cross_label_candidate_edge_count": 0, "cross_label_removed_edge_count": 0,
        "chain_build_count": 0, "filter_pass_count": 0, "evaluated_path_count": 0, "candidate_count": 0, "flow_unavailable_path_count": 0,
        "original_endpoints_preserved": True, "interface_ports_preserved": True,
        "component_connectivity_preserved": True, "label_component_connectivity_preserved": True,
        "label_presence_preserved": True}
    if segmentation_labels is None:
        report.update(status="skipped", reason="label_volume_unavailable")
        return graph, report
    labels = np.asarray(segmentation_labels)
    if labels.ndim != 3:
        raise ValueError("Flow cleanup requires a 3-D label volume")
    points = np.asarray(graph.points, dtype=float)
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    if not len(points) or not network.number_of_edges():
        return graph, report
    node_labels = _sample_graph_labels(points, labels, spacing, origin)
    for node in boundary_nodes:
        if node_labels[node] == 0:
            for neighbor in network[node]:
                interior = points[node] + 1e-6 * (points[neighbor] - points[node])
                value = _sample_graph_labels([interior], labels, spacing, origin)[0]
                if value:
                    node_labels[node] = value
                    break
    report["unknown_node_count"] = int(np.count_nonzero(node_labels <= 0))
    local, protected, ports, label_ports = nx.Graph(), set(), set(), set()
    for left, right in sorted(tuple(sorted(edge)) for edge in network.edges()):
        a, b = int(node_labels[left]), int(node_labels[right])
        if a > 0 and b > 0:
            local.add_edge(left, right)
            if a != b:
                report["cross_label_candidate_edge_count"] += 1
                label_ports.update((left, right))
        else:
            protected.add((left, right));ports.update((left, right))
            report["protected_edges"].append({"points_mm": points[[left, right]].tolist(),
                "node_labels": [a, b], "decision": "retained", "reason": "unknown_label_edge"})
    report["protected_edge_count"] = len(protected)
    sample_spacing = spacing if flow_spacing is None else np.asarray(flow_spacing, float)
    if (native_labels is None and flow is not None and labels.shape == flow.shape[:3]
            and np.allclose(sample_spacing, spacing)):
        native_labels = labels
    fixed = network.edge_subgraph(protected)
    components = [part for part in nx.connected_components(network) if len(part) > 1
                  or any(network.degree(n) for n in part)]
    positive_components = list(nx.connected_components(local))
    required = ports.intersection(local)
    values = {int(node_labels[n]) for n in local}
    current = local.copy()
    removed_edges = set()
    active = {}
    while True:
        report["chain_build_count"] += 1
        iteration = report["chain_build_count"]
        next_active = {}
        candidates = []
        for chain in _chains(current, ports):
            nodes = tuple(chain)
            key = min(nodes, nodes[::-1])
            if key in active:
                record, priority = active[key]
            else:
                record, priority = _evaluate_chain(chain, points, node_labels, flow, native_labels,
                    temporal_mask, sample_spacing, origin, threshold, iteration)
                report["path_evaluations"].append(record)
                report["evaluated_path_count"] += 1
                report["candidate_count"] += int(priority is not None)
                report["flow_unavailable_path_count"] += int(record["reason"] == "flow_signal_unavailable")
            next_active[key] = (record, priority)
            if priority is not None:
                candidates.append((priority, key, record))

        for key in active.keys() - next_active.keys():
            old_record = active[key][0]
            if old_record["decision"] != "removed":
                old_record.update(decision="superseded", reason="path_resegmented", superseded_pass=iteration)
        active = next_active
        if candidates:
            report["filter_pass_count"] += 1
        rejected = []
        for _, _, record in sorted(candidates, key=lambda item: item[:2]):
            chain = record["input_node_indices"]
            reason, used_fixed_route = _try_remove_chain(
                current, chain, required, ports, components, node_labels, values, preserve_connectivity, fixed)
            if reason:
                record["reason"] = reason
                rejected.append(record)
                continue
            record.update(decision="removed", reason="flow_C_below_threshold", removal_pass=iteration, alternate_route_uses_protected_edges=used_fixed_route)
            report["removed_paths"].append(record)
            removed_edges.update(tuple(sorted(edge)) for edge in zip(chain, chain[1:]))
            break
        else:
            report["rejected_paths"] = rejected
            break

    physical = nx.compose(current, fixed) if protected else current
    local_report = {
        "label": next(iter(values)) if len(values) == 1 else 0, "source_labels": sorted(values),
        "cycle_rank_before": int(_rank(local)), "component_count": len(positive_components),
        "removed_path_count": len(report["removed_paths"]), "rejected_path_count": len(report["rejected_paths"]),
    }
    erased = [part for part in components if part.isdisjoint(physical.nodes)]
    report["removed_component_count"] = len(erased)
    local_report.update(removed_component_count=len(erased), cycle_rank_after=int(_rank(current)),
        component_connectivity_preserved=_connectivity_preserved(components,physical,required,ports))
    report["labels"].append(local_report)
    if not removed_edges:
        if report["evaluated_path_count"] and report["flow_unavailable_path_count"]==report["evaluated_path_count"]:
            report.update(status="skipped",reason="flow_signal_unavailable")
        return graph,report
    retained = sorted(tuple(sorted(e)) for e in network.edges() if tuple(sorted(e)) not in removed_edges)
    used = sorted({n for e in retained for n in e}|{n for n,d in network.degree() if d==0})
    lookup={n:i for i,n in enumerate(used)}
    cleaned=GraphData(points=points[used].copy(),edges=np.asarray([[lookup[a],lookup[b]] for a,b in retained],int).reshape(-1,2))
    terminals={n for n,d in network.degree() if d==1}
    report.update(original_endpoints_preserved=terminals.issubset(used),interface_ports_preserved=label_ports.issubset(used),
        component_connectivity_preserved=bool(local_report["component_connectivity_preserved"]),
        label_presence_preserved=values.issubset({int(node_labels[n]) for n in used}))
    report["label_component_connectivity_preserved"] = all(
        not (set(part) & set(current)) or nx.is_connected(current.subgraph(set(part) & set(current)))
        for v in values for part in nx.connected_components(local.subgraph([n for n in local if node_labels[n] == v])))
    if not protected.issubset(retained) or not ports.issubset(used):
        raise RuntimeError("Flow filtering changed an unknown-label edge")
    if preserve_connectivity and (not report["component_connectivity_preserved"] or not report["label_presence_preserved"]):
        raise RuntimeError("Flow filtering violated a component or label-coverage guard")
    report.update(status="applied",removed_edge_count=len(removed_edges),
        cross_label_removed_edge_count=int(sum(node_labels[a]!=node_labels[b] for a,b in removed_edges)),
        cycle_rank_after=int(_rank(graph_to_networkx(cleaned))),input_point_count=len(points),output_point_count=len(used))
    return cleaned,report


def open_redundant_cycles(graph, support_mask, spacing=(1, 1, 1), *, origin=(0, 0, 0)):
    points = np.asarray(graph.points, float).reshape(-1, 3)
    step = np.asarray(spacing, float).reshape(3)
    origin = np.asarray(origin, float).reshape(3)
    if not np.all(np.isfinite(step)) or np.any(step <= 0):
        raise ValueError('Cycle-opening spacing must be positive and finite')
    if not np.all(np.isfinite(points)) or not np.all(np.isfinite(origin)):
        raise ValueError('Cycle-opening geometry must be finite')
    source = graph_to_networkx(graph)
    key = lambda n: tuple(points[n])
    net = nx.Graph()
    net.add_nodes_from(sorted(source, key=key))
    net.add_edges_from(sorted((tuple(sorted(e, key=key)) for e in source.edges()),
                             key=lambda e: (key(e[0]), key(e[1]))))
    rank = lambda g: g.number_of_edges()-g.number_of_nodes()+nx.number_connected_components(g)
    report = dict(schema='pingu.lumen_cycle_opening.v2', min_area_fraction=.9, status='unchanged',
        cycle_rank_before=rank(net), cycle_rank_after=rank(net), removed_edge_count=0,
        decisions=[], component_connectivity_preserved=True, points_unchanged=True)
    if report['cycle_rank_before'] == 0:
        return graph, report
    if support_mask is None:
        report.update(status='skipped', reason='support_mask_unavailable')
        return graph, report
    mask = np.asarray(support_mask, bool)
    if mask.ndim != 3:
        raise ValueError('Cycle opening requires a 3-D support mask')
    voxels = np.rint((points-origin)/step).astype(int)
    lo = np.maximum(0, voxels.min(axis=0)-2)
    hi = np.minimum(mask.shape, voxels.max(axis=0)+3)
    if np.any(hi <= lo):
        report.update(status='skipped', reason='graph_outside_support_mask')
        return graph, report
    local = np.pad(mask[tuple(slice(a,b) for a,b in zip(lo,hi))], 1)
    radii = distance_transform_edt(local, sampling=step)
    local_origin = origin+(lo-1)*step
    half_diagonal = .5*float(np.linalg.norm(step))

    def clearance(point):
        index = np.rint((point-local_origin)/step).astype(int)
        if np.any(index < 0) or np.any(index >= local.shape) or not local[tuple(index)]:
            return -1.
        return float(radii[tuple(index)]-half_diagonal-
                     np.linalg.norm(point-(local_origin+index*step)))

    def canonical(cycle):
        first = min(range(len(cycle)),key=lambda i:key(cycle[i]))
        cycle = cycle[first:]+cycle[:first]
        other = cycle[:1]+cycle[:0:-1]
        return min((cycle,other),key=lambda row:tuple(map(key,row)))

    cycles = [canonical(c) for c in nx.cycle_basis(net)]
    cycles.sort(key=lambda c:(float(np.linalg.norm(np.diff(points[c+[c[0]]],axis=0),axis=1).sum()),
                             tuple(map(key,c))))
    for cycle in cycles:
        edges = list(zip(cycle,cycle[1:]+cycle[:1]))
        if not all(net.has_edge(a,b) for a,b in edges):
            continue
        curve = points[cycle]
        record = dict(points_mm=curve.tolist(), decision='retained', reason='area_fraction_below_threshold')
        report['decisions'].append(record)
        check_cancelled()
        record.update(fan_area(curve, mask, step, origin))
        if record['inside_area_fraction'] + 1e-12 < report['min_area_fraction']:
            continue
        a,b = min(edges,key=lambda e:(clearance(.5*(points[e[0]]+points[e[1]])),
                                     tuple(sorted((key(e[0]),key(e[1]))))))
        net.remove_edge(a,b)
        record.update(decision='opened', reason='area_fraction_at_or_above_threshold',
                      removed_edge_points_mm=points[[a,b]].tolist())
        report['removed_edge_count'] += 1
    report['cycle_rank_after'] = rank(net)
    if not report['removed_edge_count']:
        return graph, report
    if (nx.number_connected_components(net) != nx.number_connected_components(source)
            or set(net) != set(source)):
        raise RuntimeError('Cycle opening changed physical components or graph nodes')
    report['status'] = 'applied'
    return GraphData(points=points.copy(), edges=np.asarray(sorted(tuple(sorted(e)) for e in net.edges()),
                                                       int).reshape(-1,2)), report


def _polygon_area(polygon, spacing):
    edges = (polygon[1:] - polygon[0]) * spacing
    return 0.5 * np.linalg.norm(np.cross(edges[:-1], edges[1:]).sum(axis=0))


def _split_polygon(polygon, axis, plane):
    lower, upper = [], []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        x, y = a[axis] - plane, b[axis] - plane
        if x <= 0:
            lower.append(a)
        if x >= 0:
            upper.append(a)
        if (x < 0 < y) or (y < 0 < x):
            crossing = a + (x / (x - y)) * (b - a)
            crossing[axis] = plane
            lower.append(crossing)
            upper.append(crossing)
    return np.asarray(lower), np.asarray(upper)


def fan_area(curve, mask, spacing, origin):
    points = (np.asarray(curve) - origin) / spacing
    center = points.mean(axis=0)
    total = inside = 0.
    shape = np.asarray(mask.shape)
    for a, b in zip(points, np.roll(points, -1, axis=0)):
        triangle = np.asarray([center, a, b])
        total += _polygon_area(triangle, spacing)
        pending = [triangle]
        while pending:
            check_cancelled()
            polygon = pending.pop()
            low, high = polygon.min(axis=0), polygon.max(axis=0)
            face = (high - low < 1e-12) & (abs(low + .5 - np.rint(low + .5)) < 1e-12)
            first = np.floor(low + .5).astype(int)
            last = np.ceil(high - .5).astype(int)
            first[face] = np.rint(low[face] + .5).astype(int) - 1
            last[face] = first[face] + 1
            last = np.maximum(first, last)
            lo, hi = np.maximum(first, 0), np.minimum(last + 1, shape)
            if np.any(lo >= hi):
                continue
            block = mask[tuple(slice(l, h) for l, h in zip(lo, hi))]
            if not block.any():
                continue
            spans = np.where(face, 0, last - first)
            if not spans.any() or (np.all(first >= 0) and np.all(last < shape) and block.all()):
                inside += _polygon_area(polygon, spacing)
                continue
            axis = int(spans.argmax())
            plane = (first[axis] + last[axis] - 1) // 2 + .5
            for part in _split_polygon(polygon, axis, plane):
                if len(part) >= 3:
                    pending.append(part)
    fraction = float(np.clip(inside / total, 0, 1)) if total > 1e-12 else 0.
    return dict(area_mm2=float(total), outside_area_mm2=float(total * (1 - fraction)),
                inside_area_fraction=fraction)


def resolve_loop_path_exclusions(label_map, excluded_names):
    names = {name.upper() for name in excluded_names}
    names.update(side + family for family in names & {"PCA", "MCA", "ACA"} for side in ("L", "R"))
    return {int(value) for name, value in label_map.items() if str(name).upper() in names and int(value) > 0}


def _edge(u, v):
    return (u, v) if u < v else (v, u)


def _cyclic_edges(graph):
    return {_edge(u, v) for u, v in graph.edges} - {_edge(u, v) for u, v in nx.bridges(graph)}


def remove_lowest_flow_loop_paths(graph, segmentation_labels, spacing=(1, 1, 1), *,
                                  flow=None, native_labels=None, temporal_mask=None,
                                  flow_spacing=None, excluded_labels=(),
                                  flow_threshold=DEFAULT_LOOP_PATH_FLOW_THRESHOLD,
                                  preserve_label_contacts=False):
    network = graph_to_networkx(graph)
    initial_rank = _rank(network)
    excluded = frozenset(int(value) for value in excluded_labels)
    report = {
        "schema": "pingu.loop_path_cleanup.v1",
        "status": "unchanged",
        "stage": "after_flow_c_before_terminal_pruning",
        "excluded_labels": sorted(excluded),
        "flow_threshold": flow_threshold,
        "preserve_label_contacts": preserve_label_contacts,
        "cycle_rank_before": initial_rank,
        "cycle_rank_after": initial_rank,
        "removed_paths": [],
        "retained_reasons": {},
    }
    if not initial_rank:
        return graph, report
    if segmentation_labels is None or flow is None:
        report.update(status="skipped", reason="labels_or_flow_unavailable")
        return graph, report

    points = np.asarray(graph.points, float)
    labels = _sample_graph_labels(points, segmentation_labels, spacing)
    unknown = {_edge(u, v) for u, v in network.edges if labels[u] <= 0 or labels[v] <= 0}
    ports = {node for edge in unknown for node in edge}
    required = ports | {node for node, degree in network.degree if degree != 2}
    components = list(nx.connected_components(network))
    component = {node: index for index, part in enumerate(components) for node in part}
    excluded_edges = {_edge(u, v) for u, v in network.edges if labels[u] in excluded or labels[v] in excluded}

    def node_label(node):
        return component[node], int(labels[node])

    def contact(u, v):
        a, b = sorted((int(labels[u]), int(labels[v])))
        return (component[u], a, b) if a > 0 and a != b else None

    coverage = Counter(node_label(n) for n in network if labels[n] > 0)
    contacts = Counter()
    if preserve_label_contacts:
        contacts.update(item for u, v in network.edges if (item := contact(u, v)) is not None)
    expected_labels, expected_contacts = set(coverage), set(contacts)
    sample_spacing = spacing if flow_spacing is None else flow_spacing
    scores = {}

    cyclic = _cyclic_edges(network)
    while cyclic:
        check_cancelled()
        options, rejected = [], Counter()
        for chain in _chains(network, ports):
            edges = [_edge(u, v) for u, v in zip(chain, chain[1:])]
            if not all(edge in cyclic for edge in edges):
                continue
            if excluded.intersection(labels[chain]):
                rejected["excluded_label"] += 1
                continue
            if any(edge in unknown for edge in edges):
                rejected["unknown_label"] += 1
                continue
            inner = set(chain[1:-1])
            ends = {chain[0], chain[-1]}
            if required.intersection(inner) or any(
                    network.degree(n) <= sum(n in edge for edge in edges) for n in ends):
                rejected["attachment_protection"] += 1
                continue
            lost_labels = Counter(node_label(n) for n in inner)
            if any(coverage[item] <= count for item, count in lost_labels.items()):
                rejected["last_source_label"] += 1
                continue
            lost_contacts = Counter()
            if preserve_label_contacts:
                lost_contacts.update(item for u, v in edges if (item := contact(u, v)) is not None)
                if any(contacts[item] <= count for item, count in lost_contacts.items()):
                    rejected["last_label_contact"] += 1
                    continue
            nodes = min(tuple(chain), tuple(reversed(chain)))
            if nodes not in scores:
                scores[nodes] = weighted_flow_direction(points[list(nodes)], flow, native_labels,
                                                        temporal_mask, sample_spacing)["flow_confidence"]
            score = scores[nodes]
            if score is None or not np.isfinite(score):
                rejected["flow_signal_unavailable"] += 1
                continue
            if flow_threshold is not None and score >= flow_threshold:
                rejected["at_or_above_flow_threshold"] += 1
                continue
            options.append((float(score), nodes, edges, inner, lost_labels, lost_contacts))
        if not options:
            report["retained_reasons"] = dict(rejected)
            break
        score, nodes, edges, inner, lost_labels, lost_contacts = min(options, key=lambda row: row[:2])
        network.remove_edges_from(edges)
        network.remove_nodes_from(inner)
        coverage.subtract(lost_labels)
        contacts.subtract(lost_contacts)
        report["removed_paths"].append({
            "decision": "removed",
            "reason": "lowest_flow_c_on_loop",
            "points_mm": points[list(nodes)].tolist(),
            "source_labels": sorted({int(labels[n]) for n in nodes}),
            "flow_confidence": score,
            "edge_count": len(edges),
        })
        cyclic = _cyclic_edges(network)

    if not report["removed_paths"]:
        return graph, report

    kept = set(network)
    remaining_edges = {_edge(u, v) for u, v in network.edges}
    if (not required <= kept or not (unknown | excluded_edges) <= remaining_edges
            or {frozenset(part) for part in nx.connected_components(network)}
            != {frozenset(part & kept) for part in components}
            or {node_label(n) for n in kept if labels[n] > 0} != expected_labels
            or (preserve_label_contacts and
                {c for u, v in network.edges if (c := contact(u, v)) is not None} != expected_contacts)):
        raise RuntimeError("Loop path cleanup violated a topology or label guard")
    used = np.asarray(sorted(kept), dtype=int)
    original_edges = np.asarray(graph.edges, dtype=int)
    keep = [_edge(u, v) in remaining_edges for u, v in original_edges]
    cleaned = GraphData(points=points[used].copy(), edges=np.searchsorted(used, original_edges[keep]))
    report.update(status="applied", cycle_rank_after=_rank(network))
    return cleaned, report
