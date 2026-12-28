import itertools

from scipy.spatial import cKDTree
import networkx as nx
import numpy as np
import pyvista as pv

from pingu.core.models import GraphData, validate_graph_connectivity
from pingu.runtime.tasks import check_cancelled


def _sample_graph_labels(points, segmentation_labels, spacing, origin=(0, 0, 0)):
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    labels = np.asarray(segmentation_labels)
    if labels.ndim != 3:
        raise ValueError("Graph label attribution requires a 3-D label volume")
    voxels = np.rint((points - np.asarray(origin)) / np.asarray(spacing)).astype(int)
    inside = np.all((voxels >= 0) & (voxels < np.asarray(labels.shape)), axis=1)
    result = np.zeros(len(points), dtype=np.int64)
    result[inside] = labels[tuple(voxels[inside].T)]
    return result


def _edge_is_in_label(points, label, segmentation_labels, spacing, origin=(0, 0, 0)):
    points = np.asarray(points, dtype=float)
    count = max(3, int(np.ceil(np.max(np.abs((points[1] - points[0]) / spacing)) * 4)) + 1)
    samples = points[0] + np.linspace(0., 1., count)[:, None] * (points[1] - points[0])
    values = _sample_graph_labels(samples, segmentation_labels, spacing, origin)
    return bool(np.all((values <= 0) | (values == label)))


def build_graph_from_points(points, spacing, connectivity=26, *, segmentation_labels=None, origin=(0, 0, 0),
                            separated_label_values=(), blocked_label_pairs=(), face_only_label_pairs=(),
                            triangle_records=None, review_stages=None):
    connectivity = validate_graph_connectivity(connectivity)
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    if len(points) == 0:
        graph = GraphData()
        if review_stages is not None:
            review_stages["Voxel graph"] = graph
        return graph
    scaled = points / spacing
    tree = cKDTree(scaled)
    pairs = tree.query_pairs(r=(1. if connectivity == 6 else np.sqrt(3)) * (1.0 + 1e-11), output_type="ndarray")
    if connectivity == 6 and len(pairs):
        delta = np.abs(scaled[pairs[:, 0]] - scaled[pairs[:, 1]])
        pairs = pairs[(np.count_nonzero(delta > 1e-7, axis=1) == 1)
                      & np.isclose(np.max(delta, axis=1), 1., rtol=0, atol=1e-7)]
    edges = np.asarray(pairs, dtype=int).reshape(-1, 2) if len(pairs) > 0 else np.empty((0, 2), dtype=int)
    separated = {int(value) for value in separated_label_values if int(value) > 0}
    blocked = {frozenset(map(int, pair)) for pair in blocked_label_pairs}
    face_only = {frozenset(map(int, pair)) for pair in face_only_label_pairs}
    if segmentation_labels is not None and (len(separated) > 1 or blocked or face_only) and len(edges):
        keep = []
        for left, right in edges:
            ends = points[[left, right]]
            count = max(3, int(np.ceil(np.max(np.abs((ends[1] - ends[0]) / spacing)) * 4)) + 1)
            samples = ends[0] + np.linspace(0., 1., count)[:, None] * (ends[1] - ends[0])
            sampled = _sample_graph_labels(samples, segmentation_labels, spacing, origin)
            values = set(sampled)
            endpoint_labels = frozenset((sampled[0], sampled[-1]))
            crosses_face = np.count_nonzero(np.abs(scaled[right] - scaled[left]) > 1e-7) == 1
            keep.append(len(values & separated) < 2 and not any(pair <= values for pair in blocked)
                        and (endpoint_labels not in face_only or crosses_face))
        edges = edges[np.asarray(keep, dtype=bool)]
    graph = GraphData(points=points, edges=edges)
    if review_stages is not None:
        review_stages["Voxel graph"] = graph
    kwargs = {"records": triangle_records} if triangle_records is not None else {}
    graph = remove_triangle_cycles(graph, segmentation_labels=segmentation_labels, spacing=spacing, origin=origin, **kwargs)
    return graph


def remove_triangle_cycles(graph, *, segmentation_labels=None, spacing=(1, 1, 1), origin=(0, 0, 0), records=None):
    if len(graph.edges) == 0:
        return graph
    G = graph_to_networkx(graph)
    triangles = []
    membership = np.zeros(len(graph.points), dtype=int)
    for left in G:
        for middle in G[left]:
            if middle <= left:
                continue
            for right in G[left].keys() & G[middle].keys():
                if right > middle:
                    triangle = (left, middle, right)
                    triangles.append(triangle)
                    membership[list(triangle)] += 1

    junctions = []
    for triangle in sorted(triangles):
        if np.any(membership[list(triangle)] != 1):
            continue
        external = set().union(*(G[node] for node in triangle)) - set(triangle)
        if len(external) >= 3:
            junctions.append(triangle)
    if not junctions:
        return graph

    representative = np.arange(len(graph.points))
    for triangle in junctions:
        representative[list(triangle)] = triangle[0]
    edges = np.asarray(list(G.edges()), dtype=int).reshape(-1, 2)
    mapped = np.sort(representative[edges], axis=1)
    external_edges = mapped[mapped[:, 0] != mapped[:, 1]]
    unique_edges, counts = np.unique(external_edges, axis=0, return_counts=True)
    unsafe = set(unique_edges[counts > 1].ravel())
    junctions = [triangle for triangle in junctions if triangle[0] not in unsafe]
    if not junctions:
        return graph

    points = np.asarray(graph.points, dtype=float).copy()
    keep = np.ones(len(points), dtype=bool)
    representative = np.arange(len(points))
    for triangle in junctions:
        if records is not None:
            ring = list(triangle) + [triangle[0]]
            records.append({"decision": "contracted", "reason": "isolated triangle to centroid",
                            "points_mm": points[ring].tolist()})
        points[triangle[0]] = np.mean(points[list(triangle)], axis=0)
        representative[list(triangle)] = triangle[0]
        keep[list(triangle[1:])] = False
    compact_index = np.cumsum(keep) - 1
    new_edges = np.sort(compact_index[representative[edges]], axis=1)
    new_edges = new_edges[new_edges[:, 0] != new_edges[:, 1]]
    return GraphData(points=points[keep], edges=np.unique(new_edges, axis=0))


def remove_terminal_rings(graph):
    from collections import defaultdict
    from pingu.algorithms.centerline.branches import graph_edge_chains

    network = graph_to_networkx(graph)
    by_anchor = defaultdict(list)
    for chain in graph_edge_chains(graph):
        if len(chain) > 3 and chain[0] == chain[-1] and network.degree(chain[0]) > 2:
            by_anchor[chain[0]].append(chain)
    rings = [(chain, network.degree(anchor) - 2 * len(chains))
             for anchor, chains in by_anchor.items()
             if network.degree(anchor) > 2 * len(chains)
             for chain in chains]
    if not rings:
        return graph, []
    keep = np.ones(len(graph.points), dtype=bool)
    records = []
    for chain, external_count in rings:
        keep[chain[1:-1]] = False
        records.append(dict(points_mm=graph.points[chain].tolist(), input_node_indices=list(map(int, chain)),
                            decision="removed", reason="single_attachment_terminal_ring", external_edges=external_count))
    keep_edges = keep[graph.edges].all(axis=1)
    remap = np.cumsum(keep) - 1
    return GraphData(points=graph.points[keep], edges=remap[graph.edges[keep_edges]]), records


def remove_short_terminal_branches(graph, min_edge_points=10, *, min_edge_count=None, records=None):
    if min_edge_count is not None:
        min_edge_points = min_edge_count
    try:
        threshold = int(min_edge_points)
    except (TypeError, ValueError):
        threshold = 10
    threshold = max(0, threshold)
    if threshold <= 1 or len(getattr(graph, "edges", [])) == 0:
        return graph

    network = graph_to_networkx(graph)
    removed_edges = set()

    while True:
        degree = dict(network.degree())
        endpoints = sorted(node for node, count in degree.items() if count == 1)
        visited_edges = set()
        short_edges = set()

        for start in endpoints:
            neighbor = next(iter(network[start]))
            first_edge = tuple(sorted((start, neighbor)))
            if first_edge in visited_edges:
                continue
            path_edges = [first_edge]
            path_nodes = [start, neighbor]
            previous, current = start, neighbor
            visited_edges.add(first_edge)

            while degree[current] == 2:
                next_nodes = sorted(node for node in network[current] if node != previous)
                if not next_nodes:
                    break
                nxt = next_nodes[0]
                edge = tuple(sorted((current, nxt)))
                if edge in visited_edges:
                    break
                path_edges.append(edge)
                path_nodes.append(nxt)
                visited_edges.add(edge)
                previous, current = current, nxt

            if len(path_edges) < threshold:
                short_edges.update(path_edges)
                if records is not None:
                    records.append({"decision": "removed", "reason": f"{len(path_edges)} edges, minimum {threshold}",
                                    "points_mm": np.asarray(graph.points)[path_nodes].tolist()})

        if not short_edges:
            break
        network.remove_edges_from(short_edges)
        removed_edges.update(short_edges)

    if not removed_edges:
        return graph
    retained_edges = [
        (int(edge[0]), int(edge[1]))
        for edge in np.asarray(graph.edges, dtype=int).reshape(-1, 2)
        if tuple(sorted((int(edge[0]), int(edge[1])))) not in removed_edges
    ]
    if not retained_edges:
        return GraphData()
    used_nodes = sorted({node for edge in retained_edges for node in edge})
    node_map = {old: new for new, old in enumerate(used_nodes)}
    new_edges = np.asarray(
        [[node_map[int(left)], node_map[int(right)]] for left, right in retained_edges],
        dtype=int,
    ).reshape(-1, 2)
    new_points = np.asarray(graph.points, dtype=float)[np.asarray(used_nodes, dtype=int)]
    return GraphData(points=new_points, edges=new_edges)


def graph_to_networkx(graph):
    G = nx.Graph()
    for i in range(len(graph.points)):
        G.add_node(i)
    for e in np.asarray(graph.edges, dtype=int):
        if len(e) == 2:
            G.add_edge(int(e[0]), int(e[1]))
    return G


def graph_to_polydata(points, edges):
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    poly = pv.PolyData(points)
    if len(edges) == 0:
        return poly
    cells = np.empty((len(edges), 3), dtype=np.int64)
    cells[:, 0] = 2
    cells[:, 1] = edges[:, 0]
    cells[:, 2] = edges[:, 1]
    poly.lines = cells.ravel()
    return poly


def _face_parameters(a, b):
    delta = b - a
    crossings = []
    for start, change in zip(a, delta):
        if abs(change) > 1e-14:
            lo, hi = sorted((start, start + change))
            faces = np.arange(np.floor(lo + .5) + .5, hi, 1.)
            crossings.extend((faces - start) / change)
    return crossings


def _in_voxel_solid(mask, point):
    nearest = np.floor(point + .5).astype(int)
    shape = mask.shape
    if all(0 <= i < s for i, s in zip(nearest, shape)) and mask[tuple(nearest)]:
        return True
    limits = [range(int(np.ceil(x - .5 - 1e-10)), int(np.floor(x + .5 + 1e-10)) + 1)
              for x in point]
    return any(all(0 <= i < s for i, s in zip(cell, shape)) and mask[cell]
               for cell in itertools.product(*limits))


def _mask_runs(a, b, mask, spacing, origin):
    cuts = [0., 1., *_face_parameters((a - origin) / spacing, (b - origin) / spacing)]
    bounds = np.unique(np.clip(cuts, 0., 1.))
    runs = []
    for lo, hi in zip(bounds, bounds[1:]):
        if hi <= lo:
            continue
        center = a + (lo + hi) * .5 * (b - a)
        inside = _in_voxel_solid(mask, (center - origin) / spacing)
        if runs and runs[-1][2] == inside:
            runs[-1] = (runs[-1][0], hi, inside)
        else:
            runs.append((lo, hi, inside))
    return runs


def _outside_connectors(outside_edges, supported):
    if not outside_edges:
        return set()
    outside = nx.Graph()
    outside.add_edges_from(outside_edges)
    forest = nx.Graph()
    blocks = []
    for i, edges in enumerate(nx.biconnected_component_edges(outside)):
        block = ('block', i)
        blocks.append((block, edges))
        forest.add_edges_from((block, n) for edge in edges for n in edge)
    leaves = [n for n, degree in forest.degree() if degree <= 1 and n not in supported]
    while leaves:
        n = leaves.pop()
        if n not in forest:
            continue
        neighbors = list(forest[n])
        forest.remove_node(n)
        for other in neighbors:
            if forest.degree(other) <= 1 and other not in supported:
                leaves.append(other)
    return {tuple(sorted(edge)) for block, edges in blocks if block in forest for edge in edges}


def clip_graph_to_working_mask(graph, working, working_spacing, *, origin=(0, 0, 0)):
    report = dict(schema="pingu.graph_mask_clip.v2", mask_source="skeleton_working_mask",
                  input_edges=len(graph.edges), output_edges=len(graph.edges), changed_edges=0,
                  outside_mm=0., retained_outside_mm=0., records=[], removed_isolated=0,
                  boundary_nodes=[], status="unchanged")
    if working is None:
        report["status"] = "no_mask"
        return graph, report
    mask = np.asarray(working, dtype=bool)
    spacing = np.asarray(working_spacing, dtype=float)
    origin = np.asarray(origin, dtype=float)
    if mask.ndim != 3 or spacing.shape != (3,) or not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Clipping requires a 3D working mask and three positive finite spacings")
    vertices = np.asarray(graph.points, dtype=float)
    points = list(vertices)
    supported = set()
    outside_edges = []
    edge_runs = []
    for edge_index, (i, j) in enumerate(graph.edges):
        if edge_index % 256 == 0:
            check_cancelled()
        a, b = vertices[i], vertices[j]
        segments = []
        left = int(i)
        for lo, hi, inside in _mask_runs(a, b, mask, spacing, origin):
            if hi == 1.:
                right = int(j)
            else:
                right = len(points)
                points.append(a + hi * (b - a))
            segments.append((left, right, inside))
            if inside:
                supported.update((left, right))
            else:
                outside_edges.append((left, right))
            left = right
        edge_runs.append(segments)
    protected = _outside_connectors(outside_edges, supported)
    kept_edges = []
    for index, segments in enumerate(edge_runs):
        start = end = None
        changed = False
        for left, right, inside in segments:
            keep = inside or tuple(sorted((left, right))) in protected
            if not inside:
                a, b = points[left], points[right]
                length = float(np.linalg.norm(b - a))
                report["records"].append(dict(input_edge=index, points_mm=[a.tolist(), b.tolist()],
                    outside_mm=length, decision="retained" if keep else "removed",
                    reason="outside_connects_supported_runs" if keep else "outside_mask"))
                report["retained_outside_mm" if keep else "outside_mm"] += length
            if keep:
                if start is None:
                    start = left
                end = right
            else:
                changed = True
                if start is not None:
                    kept_edges.append((start, end))
                    start = None
        if start is not None:
            kept_edges.append((start, end))
        report["changed_edges"] += int(changed)
    original_used = set(np.asarray(graph.edges).ravel().tolist())
    isolated = [i for i, point in enumerate(vertices) if i not in original_used
                and _in_voxel_solid(mask, (point - origin) / spacing)]
    report["removed_isolated"] = len(vertices) - len(original_used) - len(isolated)
    if not report["changed_edges"] and not report["removed_isolated"]:
        return graph, report
    edges = np.asarray(kept_edges, dtype=int).reshape(-1, 2)
    used = np.union1d(edges.ravel(), np.asarray(isolated, dtype=int))
    clipped = GraphData(points=np.asarray(points, dtype=float).reshape(-1, 3)[used],
                        edges=np.searchsorted(used, edges))
    report.update(output_edges=len(edges), status="applied",
                  boundary_nodes=np.flatnonzero(used >= len(vertices)).tolist())
    return clipped, report


def clip_graph_to_masks(graph, native, native_spacing, working, working_spacing, *, origin=(0, 0, 0)):
    return clip_graph_to_working_mask(graph, working, working_spacing, origin=origin)


def _samples(points, step):
    midpoints, displacements = [], []
    for a,b in zip(points, points[1:]):
        delta = b-a
        length = np.linalg.norm(delta)
        if length <= 1e-12:
            continue
        count = int(np.ceil(length/step))
        midpoints.append(a + ((np.arange(count)+.5)/count)[:, None]*delta)
        displacements.append(np.broadcast_to(delta/count, (count,3)))
    if not midpoints:
        return np.empty((0,3)), np.empty((0,3))
    return np.vstack(midpoints), np.vstack(displacements)


def _sample_labels(labels, mask, indices, count):
    coords = tuple(indices.T)
    values = labels[coords] if labels is not None else np.ones((len(indices),1), bool)
    if values.ndim == 1:
        values = values[:, None]
    if mask is not None:
        valid = mask[coords]
        if valid.ndim == 1:
            valid = valid[:, None]
        values = np.where(valid, values, 0)
    return np.broadcast_to(values, (len(indices), count))


def weighted_flow_direction(points, flow, labels, mask, spacing, origin=(0, 0, 0), *,
                            include_phase_score=False):
    spacing = np.broadcast_to(np.asarray(spacing, float), (3,))
    if np.any(~np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Velocity spacing must be finite and positive")
    min_spacing = float(spacing.min())
    result = dict(flow_sign=1, flow_confidence=None, flow_alignment=None, flow_signal_available=False,
                  flow_direction_status="flow_unavailable", sampling="native_centerline_nearest",
                  weighting="none", min_spacing_mm=min_spacing, numerator=0., denominator=0.,
                  valid_segment_phase_pairs=0, midpoint_count=0, possible_segment_phase_pairs=0)
    if include_phase_score:
        result.update(phase_projection_numerator=0., phase_flow_confidence=None)
    if flow is None:
        return result
    field = np.asarray(flow)
    if field.ndim == 4:
        field = field[..., None, :]
    if field.ndim != 5 or field.shape[-1] != 3:
        raise ValueError("Expected native vector field with shape X,Y,Z,T,3")
    nt = field.shape[3]
    phase_projection = np.zeros(nt, dtype=float) if include_phase_score else None
    for array in (labels, mask):
        if array is not None and (array.shape[:3] != field.shape[:3] or array.ndim not in (3, 4)
                                  or (array.ndim == 4 and array.shape[3] not in (1, nt))):
            raise ValueError("Flow-C labels and masks must share the native velocity grid")
    midpoints, displacements = _samples(np.asarray(points, float), .5 * min_spacing)
    result.update(midpoint_count=len(midpoints), possible_segment_phase_pairs=len(midpoints) * nt)
    shape = np.asarray(field.shape[:3])
    origin = np.asarray(origin, float)
    for start in range(0, len(midpoints), 1024):
        check_cancelled()
        voxels = np.rint((midpoints[start:start + 1024] - origin) / spacing).astype(int)
        inside = np.all((voxels >= 0) & (voxels < shape), axis=1)
        voxels = voxels[inside]
        steps = displacements[start:start + 1024][inside]
        if not len(voxels):
            continue
        vectors = np.asarray(field[tuple(voxels.T)], float)
        valid = (_sample_labels(labels, mask, voxels, nt) > 0) & np.all(np.isfinite(vectors), axis=-1)
        vectors = np.where(valid[..., None], vectors, 0.)
        projected = np.einsum("ntd,nd->nt", vectors, steps)
        speed_length = np.linalg.norm(vectors, axis=-1) * np.linalg.norm(steps, axis=1)[:, None]
        result["numerator"] += float(projected.sum())
        if phase_projection is not None:
            phase_projection += projected.sum(axis=0)
        result["denominator"] += float(speed_length.sum())
        result["valid_segment_phase_pairs"] += int(valid.sum())
    if result["denominator"] > 1e-12:
        alignment = float(np.clip(result["numerator"] / result["denominator"], -1., 1.))
        result.update(flow_sign=-1 if alignment < 0 else 1, flow_alignment=alignment,
                      flow_confidence=abs(alignment), flow_signal_available=True,
                      flow_direction_status="reliable" if abs(alignment) >= .05 else "flow_direction_unreliable")
        if phase_projection is not None:
            numerator = float(np.abs(phase_projection).sum())
            result.update(phase_projection_numerator=numerator,
                          phase_flow_confidence=float(np.clip(numerator / result["denominator"], 0., 1.)))
    return result
