from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from scipy import ndimage as ndi
from scipy.ndimage import find_objects
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
from skimage.morphology import skeletonize
import networkx as nx
import numpy as np

from pingu.algorithms.centerline.preprocess import (
    SKELETON_CC_CONNECTIVITY,
    _component_bbox,
    _component_counts,
    _component_keep_mask,
    _contact_samples,
    _label_components,
    preprocess_mask_for_skeleton,
    skeleton_morphology_enabled,
)
from pingu.runtime.resources import available_cpu_threads, bounded_workers
from pingu.runtime.tasks import check_cancelled, current_cancellation_token, task_scope


def generate_skeleton_from_mask3d(mask3d, resolution):
    return _skeletonize_mask(mask3d, resolution)


def _skeletonize_mask(mask, resolution, params=None, voxel_offset=(0, 0, 0)):
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 3:
        raise ValueError(f"Skeleton extraction expects a 3D mask, got {mask.shape}")
    region = _component_bbox(mask)
    if region is None:
        return np.empty((0, 3), dtype=float), np.zeros(mask.shape, dtype=bool)
    local = np.ascontiguousarray(mask[region])
    keep = None
    if params is not None and params.remove_small_cc:
        labels, counts = _component_counts(local, connectivity=SKELETON_CC_CONNECTIVITY)
        count = len(counts) - 1
        keep = _component_keep_mask(
            counts, resolution, mode=params.cc_filter_mode,
            min_volume_mm3=params.min_cc_volume_mm3, rel_min_ratio=params.cc_rel_min_ratio,
        )
    else:
        labels, count = _label_components(local, connectivity=SKELETON_CC_CONNECTIVITY)
    offset = np.asarray(voxel_offset) + [part.start for part in region]
    points, skeleton = _skeleton_from_components(labels, count, resolution, keep, offset)
    if local.shape == mask.shape:
        return points, skeleton
    restored = np.zeros(mask.shape, dtype=bool)
    restored[region] = skeleton
    return points, restored


def _skeleton_from_components(component_labels, component_count, resolution, keep, voxel_offset):
    skel = np.zeros(component_labels.shape, dtype=bool)
    point_chunks = []
    for component_id, bbox in enumerate(find_objects(component_labels), start=1):
        if component_id > int(component_count) or bbox is None:
            continue
        if keep is not None and not keep[component_id]:
            continue
        local = component_labels[bbox] == int(component_id)
        if not np.any(local):
            continue
        local_skel = skeletonize(local).astype(bool)
        if np.any(local_skel):
            skel[bbox] |= local_skel
            point_chunks.append(np.argwhere(local_skel) + [sl.start for sl in bbox])
    indices = np.vstack(point_chunks) if point_chunks else np.empty((0, 3), dtype=int)
    if len(indices):
        indices = indices[np.lexsort(indices.T[::-1])]
    pts = (indices + voxel_offset).astype(float) * np.asarray(resolution, dtype=float).reshape(1, 3)
    return pts, skel


def _merge_nearby_skeleton_points(point_sets, radius_mm):
    chunks = [np.asarray(points, dtype=float).reshape(-1, 3) for points in point_sets if len(points)]
    if not chunks:
        return np.empty((0, 3), dtype=float)
    points = np.vstack(chunks)
    radius = max(0.0, float(radius_mm))
    if radius <= 0.0 or len(points) < 2:
        return points

    parent = np.arange(len(points), dtype=np.int64)

    def find(index):
        index = int(index)
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = int(parent[index])
        return index

    for left, right in sorted(cKDTree(points).query_pairs(radius)):
        left_root = find(left)
        right_root = find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    roots = np.asarray([find(index) for index in range(len(points))], dtype=np.int64)
    unique_roots, inverse = np.unique(roots, return_inverse=True)
    return np.vstack([
        points[inverse == group_id].mean(axis=0)
        for group_id in range(len(unique_roots))
    ])


def generate_three_pass_special_skeleton(
    label_mask_3d,
    group_label_values,
    special_label_values,
    params,
    resolution,
    *, exact_union=False, support_mask=None,
):
    labels = np.asarray(label_mask_3d)
    if labels.ndim != 3:
        raise ValueError(f"label_mask_3d must be 3D, got {labels.shape}")
    if support_mask is not None:
        labels = np.where(support_mask, labels, 0)
    group_values = sorted({int(value) for value in (group_label_values or []) if int(value) != 0})
    special_values = [
        int(value) for value in special_label_values
        if int(value) != 0 and int(value) in group_values
    ]
    special_values = list(dict.fromkeys(special_values))
    base_values = [value for value in group_values if value not in special_values]
    if len(special_values) < 2 or not base_values:
        mask = np.isin(labels, group_values)
        processed = preprocess_mask_for_skeleton(mask, params, resolution=resolution,
            post_morphology=None if support_mask is None else lambda m: m & support_mask)
        return generate_skeleton_from_mask3d(processed, resolution)

    pass_points = []
    merged_mask = np.zeros(labels.shape, dtype=bool)
    morphology_enabled = skeleton_morphology_enabled(params)
    if morphology_enabled:
        special_regions = np.isin(labels, special_values)
        merged = merged_mask
        voxel_offset = (0, 0, 0)
    else:
        region = _component_bbox(np.isin(labels, group_values))
        if region is None:
            return np.empty((0, 3), dtype=float), merged_mask
        labels = labels[region]
        merged = merged_mask[region]
        voxel_offset = tuple(part.start for part in region)
    base_mask = np.isin(labels, base_values)

    def thin_pass(special_value):
        union_mask = base_mask | (labels == special_value)
        if morphology_enabled:
            excluded = special_regions & (labels != special_value)
            processed = preprocess_mask_for_skeleton(
                union_mask, params, resolution=resolution,
                post_morphology=lambda mask: mask & ~excluded if support_mask is None else mask & ~excluded & support_mask)
            points, skeleton_mask = generate_skeleton_from_mask3d(processed, resolution)
        else:
            points, skeleton_mask = _skeletonize_mask(union_mask, resolution, params, voxel_offset)
        return points, skeleton_mask

    def merge(results):
        for points, skeleton_mask in results:
            check_cancelled()
            if len(points):
                pass_points.append(np.asarray(points, dtype=float))
            np.logical_or(merged, skeleton_mask, out=merged)

    workers = bounded_workers(min(len(special_values), 3, available_cpu_threads()), labels.size * 12)
    if workers > 1 and labels.size >= 32768:
        token = current_cancellation_token()

        def worker(special_value):
            with task_scope(token):
                check_cancelled()
                return thin_pass(special_value)

        with ThreadPoolExecutor(max_workers=workers) as executor:
            merge(executor.map(worker, special_values))
    else:
        merge(map(thin_pass, special_values))
    radius = getattr(params, "special_merge_radius_mm", 1.5)
    merged_points = (np.unique(np.vstack(pass_points), axis=0) if exact_union and pass_points
                     else _merge_nearby_skeleton_points(pass_points, radius))
    return merged_points, merged_mask


_TRUNK = ("BA", "LVA", "RVA")
_SIDES = ("LPCA", "RPCA")


def medial_coordinate(name, lr):
    return -float(lr) if name == "LPCA" else float(lr)


def _mask_route(mask, seeds, spacing, connectivity):
    cost = np.where(mask, 1.0, np.inf)
    finder = MCP_Geometric(cost, fully_connected=connectivity == 26, sampling=tuple(spacing))
    distance, _ = finder.find_costs([tuple(point) for point in seeds])
    return finder, distance


def _ba_distances(skeleton, labels, ba, spacing, connectivity):
    points = skeleton[labels[tuple(skeleton.T)] == ba]
    if not len(points):
        return {}
    radius = np.sqrt(3) if connectivity == 26 else 1.0
    pairs = cKDTree(points).query_pairs(radius + 1e-7, output_type="ndarray")
    graph = nx.Graph()
    graph.add_nodes_from(range(len(points)))
    graph.add_weighted_edges_from((i, j, float(np.linalg.norm((points[i] - points[j]) * spacing)))
                                  for i, j in pairs)
    roots = np.flatnonzero(points[:, 2] == points[:, 2].min()).tolist()
    lengths = nx.multi_source_dijkstra_path_length(graph, roots)
    return {tuple(points[i]): distance for i, distance in lengths.items()}


def _stitch_separate_pca(paths, name, labels, ba, value, base_distances, ba_routes, pca_points,
                         spacing, connectivity, offset):
    contacts = defaultdict(list)
    for left, right, _ in _contact_samples(labels, [(ba, value)], 6):
        ba_first = labels[tuple(left.T)] == ba
        ba_voxels = np.where(ba_first[:, None], left, right)
        pca_voxels = np.where(ba_first[:, None], right, left)
        for p, q in zip(ba_voxels, pca_voxels):
            contacts[tuple(q)].append(tuple(p))
    if not contacts or not len(pca_points) or not base_distances:
        return []

    pca_mask = labels == value
    pca_finder, pca_distance = _mask_route(pca_mask, pca_points, spacing, connectivity)
    ba_finder, ba_distance = ba_routes
    neighborhood = ndi.generate_binary_structure(3, 3 if connectivity == 26 else 1)
    components, _ = ndi.label(pca_mask, neighborhood)
    contact_mask = np.zeros(labels.shape, dtype=bool)
    contact_mask[tuple(np.asarray(list(contacts)).T)] = True
    patches, _ = ndi.label(contact_mask, neighborhood)
    sites = defaultdict(list)
    for q, neighbors in contacts.items():
        check_cancelled()
        if np.isfinite(pca_distance[q]):
            for p in neighbors:
                if np.isfinite(ba_distance[p]):
                    sites[(int(components[q]), int(patches[q]))].append((p, q))

    per_component = defaultdict(list)
    for (component, patch), options in sites.items():
        p, q = min(options, key=lambda pair: (
            round(float(ba_distance[pair[0]] + pca_distance[pair[1]]), 4), pair,
        ))
        ba_path = np.asarray(ba_finder.traceback(p))
        pca_path = np.asarray(pca_finder.traceback(q))
        distance = float(base_distances[tuple(ba_path[0])] + ba_distance[p])
        midpoint = ((np.asarray(p) + q) / 2 + offset) * spacing
        per_component[component].append((midpoint, distance, patch, ba_path, pca_path))

    joins = []
    for component, options in sorted(per_component.items()):
        point, distance, patch, ba_path, pca_path = min(options, key=lambda item: (
            round(medial_coordinate(name, item[0][0]), 5), item[1], item[2],
        ))
        paths.extend((ba_path, pca_path))
        joins.append(dict(side=name, component=component, interface_patch=patch,
                          entry_mm=point.tolist(), ba_distance_mm=distance))
    return joins


def split_posterior_skeleton(points, labels, support, spacing, group_labels, label_map, connectivity,
                             *, independent_labels=()):
    wanted = set(group_labels)
    values = {name: label_map[name] for name in (*_TRUNK, *_SIDES)
              if name in label_map and label_map[name] in wanted}
    sides = [name for name in _SIDES if name in values]
    if not sides:
        return None
    spacing = np.asarray(spacing, dtype=float)
    posterior = support & np.isin(labels, list(values.values()))
    populated = np.argwhere(posterior)
    if not len(populated) or not np.isin(labels[tuple(populated.T)], [values[name] for name in sides]).any():
        return None
    lower = np.maximum(0, populated.min(axis=0) - 1)
    upper = np.minimum(labels.shape, populated.max(axis=0) + 2)
    box = tuple(slice(a, b) for a, b in zip(lower, upper))
    local = np.where(posterior[box], labels[box], 0)

    trunk_mask = np.isin(local, [values[name] for name in _TRUNK if name in values])
    trunk = np.argwhere(generate_skeleton_from_mask3d(trunk_mask, spacing)[1])
    parts = [trunk]
    ba = values.get("BA")
    connected = [name for name in sides if values[name] not in independent_labels]
    lengths = _ba_distances(trunk, local, ba, spacing, connectivity) if ba is not None and connected else {}
    ba_routes = _mask_route(local == ba, lengths, spacing, connectivity) if lengths else None
    joins = []
    for name in sides:
        check_cancelled()
        value = values[name]
        pca = np.argwhere(generate_skeleton_from_mask3d(local == value, spacing)[1])
        parts.append(pca)
        if lengths and name in connected:
            joins.extend(_stitch_separate_pca(parts, name, local, ba, value, lengths, ba_routes, pca,
                                             spacing, connectivity, lower))

    old_voxels = np.rint(np.asarray(points).reshape(-1, 3) / spacing).astype(int)
    within = np.all((old_voxels >= 0) & (old_voxels < labels.shape), axis=1)
    old_voxels = old_voxels[within]
    kept = old_voxels[~np.isin(labels[tuple(old_voxels.T)], list(values.values()))]
    combined = np.unique(np.vstack([kept, *(part + lower for part in parts if len(part))]), axis=0)
    mask = np.zeros_like(support, dtype=bool)
    mask[tuple(combined.T)] = True

    blocked = [[values[s], values[v]] for s in sides for v in ("LVA", "RVA") if v in values]
    if len(sides) == 2:
        blocked.append([values[sides[0]], values[sides[1]]])
    for value in sorted(set(independent_labels) & {values[name] for name in sides}):
        blocked.extend([value, other] for other in sorted(wanted - {value}))
    blocked = [list(pair) for pair in sorted({tuple(sorted(pair)) for pair in blocked})]
    interfaces = [[ba, values[side]] for side in connected] if ba is not None else []
    return combined * spacing, mask, dict(blocked_label_pairs=blocked, face_only_label_pairs=interfaces, joins=joins)
