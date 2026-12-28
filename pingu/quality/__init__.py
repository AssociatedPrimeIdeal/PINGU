import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone

import numpy as np
from scipy.ndimage import label as ndi_label

from pingu.quality.checks import build_exclusion_checks
from pingu.quality.checks import build_cycle_check
from pingu.quality.checks import build_plane_placement_checks
from pingu.core.plane_state import current_plane_metrics, workspace_signature, stale_metric_families
from pingu.quality.locations import annotate_checks, iter_issues
from pingu.quality.completeness import build_completeness, valid_samples, pwv_available


QUALITY_REPORT_SCHEMA = "pingu.quality.v3"


def _json_value(value):
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.ndarray):
        return _json_value(value.tolist())
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _check(check_id, stage, status, title, summary, *, value=None, action=""):
    return {
        "id": str(check_id),
        "stage": str(stage),
        "status": str(status),
        "title": str(title),
        "summary": str(summary),
        "value": _json_value(value),
        "action": str(action or ""),
        "required": status == "fail",
    }


def _sample_flow(flow, max_spatial_samples=250000):
    arr = np.asarray(flow)
    spatial_count = int(np.prod(arr.shape[:3]))
    stride = max(1, int(np.ceil((spatial_count / max(1, int(max_spatial_samples))) ** (1.0 / 3.0))))
    return arr[::stride, ::stride, ::stride, ...], stride


def _graph_topology(points, edges):
    point_count = int(len(points))
    adjacency = [set() for _ in range(point_count)]
    valid_edges = 0
    for edge in np.asarray(edges, dtype=int).reshape(-1, 2) if len(edges) else []:
        a, b = int(edge[0]), int(edge[1])
        if a == b or not (0 <= a < point_count and 0 <= b < point_count):
            continue
        adjacency[a].add(b)
        adjacency[b].add(a)
        valid_edges += 1
    seen = set()
    components = 0
    for node in range(point_count):
        if node in seen:
            continue
        components += 1
        stack = [node]
        seen.add(node)
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
    degrees = np.asarray([len(neighbors) for neighbors in adjacency], dtype=int)
    cycle_rank = max(0, int(valid_edges - point_count + components)) if point_count else 0
    return {
        "nodes": point_count,
        "edges": int(valid_edges),
        "components": int(components),
        "endpoints": int(np.count_nonzero(degrees == 1)),
        "branch_nodes": int(np.count_nonzero(degrees >= 3)),
        "isolated_nodes": int(np.count_nonzero(degrees == 0)),
        "cycle_rank": int(cycle_rank),
    }


def _path_tangent(path, point_index):
    points = np.asarray(path, dtype=float).reshape(-1, 3)
    lo = max(0, int(point_index) - 1)
    hi = min(len(points) - 1, int(point_index) + 1)
    tangent = points[hi] - points[lo]
    norm = float(np.linalg.norm(tangent))
    return tangent / norm if norm > 1e-12 else np.zeros(3, dtype=float)


def _plane_geometry_stats(workspace):
    paths = workspace.centerline_paths_smooth if len(workspace.centerline_paths_smooth) > 0 else workspace.centerline_paths
    angles = []
    offsets = []
    invalid = []
    for plane_index, plane in enumerate(workspace.planes):
        center = np.asarray(plane.center, dtype=float).reshape(3)
        normal = np.asarray(plane.normal, dtype=float).reshape(3)
        normal_norm = float(np.linalg.norm(normal))
        if not np.all(np.isfinite(center)) or not np.all(np.isfinite(normal)) or normal_norm <= 1e-12:
            invalid.append(int(plane_index))
            continue
        path_index = int(getattr(plane, "path_index", -1))
        if not (0 <= path_index < len(paths)):
            continue
        path = np.asarray(paths[path_index], dtype=float).reshape(-1, 3)
        if len(path) < 2:
            continue
        distances = np.linalg.norm(path - center.reshape(1, 3), axis=1)
        nearest_index = int(np.argmin(distances))
        tangent = _path_tangent(path, nearest_index)
        if np.linalg.norm(tangent) <= 1e-12:
            continue
        cosine = float(np.clip(abs(np.dot(normal / normal_norm, tangent)), 0.0, 1.0))
        angles.append(float(np.degrees(np.arccos(cosine))))
        offsets.append(float(distances[nearest_index]))
    return {
        "invalid_plane_indices": invalid,
        "evaluated_generated_planes": int(len(angles)),
        "max_normal_angle_deg": float(max(angles)) if angles else None,
        "median_normal_angle_deg": float(np.median(angles)) if angles else None,
        "max_centerline_offset_mm": float(max(offsets)) if offsets else None,
        "median_centerline_offset_mm": float(np.median(offsets)) if offsets else None,
    }


def _finite_summary(values):
    numbers = []
    for value in values:
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if np.isfinite(number):
            numbers.append(number)
    if not numbers:
        return {"mean": None, "std": None, "min": None, "max": None, "count": 0}
    arr = np.asarray(numbers, dtype=float)
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "count": int(arr.size),
    }


def _peak_flow_rate(metric):
    values = metric.get("flowrate_signed_mL_s")
    if values is None:
        values = metric.get("flowrate_mL_s", [])
    try:
        arr = np.asarray(values, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return None
    finite = arr[np.isfinite(arr)]
    return float(np.max(np.abs(finite))) if finite.size else None


def _metric_statistics(metrics):
    payloads = [dict(metric) for metric in metrics if isinstance(metric, dict)]
    return {
        "plane_count": int(len(payloads)),
        "net_flow_mL_beat": _finite_summary(metric.get("netflow_mL_beat") for metric in payloads),
        "signed_net_flow_mL_beat": _finite_summary(
            metric.get("net_netflow_signed_mL_beat") for metric in payloads
        ),
        "peak_flow_mL_s": _finite_summary(_peak_flow_rate(metric) for metric in payloads),
        "mean_velocity_cm_s": _finite_summary(metric.get("meanv_cm_s") for metric in payloads),
        "peak_velocity_cm_s": _finite_summary(metric.get("peakv_cm_s") for metric in payloads),
    }


def _path_owner_labels(workspace, metrics_by_path, path_ids):
    candidates = defaultdict(list)
    layout_owners = {}
    for path_index, metrics in metrics_by_path.items():
        for metric in metrics:
            try:
                label_value = int(metric.get("segmentation_label", 0) or 0)
            except (TypeError, ValueError):
                continue
            if label_value > 0:
                candidates[int(path_index)].append(label_value)

    for plane in list(getattr(workspace, "planes", []) or []):
        try:
            path_index = int(getattr(plane, "path_index", -1))
            label_value = int(getattr(plane, "segmentation_label", 0) or 0)
        except (TypeError, ValueError):
            continue
        if path_index >= 0 and label_value > 0:
            candidates[path_index].append(label_value)

    plane_qc = dict(getattr(getattr(workspace, "derived", None), "plane_qc", {}) or {})
    layout = plane_qc.get("plane_layout", {})
    layout_paths = plane_qc.get("paths")
    if not isinstance(layout_paths, list) and isinstance(layout, dict):
        layout_paths = layout.get("paths")
    for item in layout_paths or []:
        if not isinstance(item, dict):
            continue
        try:
            path_index = int(item.get("path_index", -1))
            label_value = int(item.get("owner_label", 0) or 0)
        except (TypeError, ValueError):
            continue
        if path_index >= 0 and label_value > 0:
            layout_owners[path_index] = label_value

    path_info = list(getattr(workspace, "path_info", []) or [])
    group_labels = {}
    for group_name, state in dict(getattr(workspace, "multilabel_groups", {}) or {}).items():
        if not isinstance(state, dict):
            continue
        values = []
        for value in list(state.get("labels", []) or []):
            try:
                values.append(int(value))
            except (TypeError, ValueError):
                continue
        group_labels[str(group_name)] = values
    owners = {}
    for path_index in path_ids:
        if int(path_index) in layout_owners:
            owners[int(path_index)] = int(layout_owners[int(path_index)])
            continue
        votes = candidates.get(int(path_index), [])
        if votes:
            counts = Counter(votes)
            owners[int(path_index)] = int(sorted(counts, key=lambda value: (-counts[value], value))[0])
            continue
        group_name = ""
        if 0 <= int(path_index) < len(path_info):
            group_name = str(path_info[int(path_index)].get("group_name", "") or "")
        labels = group_labels.get(group_name, [])
        owners[int(path_index)] = int(labels[0]) if len(labels) == 1 else 0
    return owners


def _label_names(workspace):
    reverse = {}
    for params_name in ("label_params", "skeleton_params"):
        params = getattr(workspace, params_name, None)
        for name, value in dict(getattr(params, "label_map", {}) or {}).items():
            try:
                reverse[int(value)] = str(name)
            except (TypeError, ValueError):
                continue
    custom = dict(getattr(getattr(workspace, "segmentation", None), "label_names", {}) or {})
    for value, name in custom.items():
        try:
            label_value = int(value)
        except (TypeError, ValueError):
            continue
        text = str(name or "").strip()
        if text and text.casefold() != f"label {label_value}".casefold():
            reverse[label_value] = text
    return reverse


def _flow_hierarchy_report(workspace):
    metrics = current_plane_metrics(workspace)
    metrics = [m for m in metrics if "sample_valid_t" not in m or all(valid_samples(m, workspace.time_count()))]
    path_info = list(getattr(workspace, "path_info", []) or [])
    planes = list(getattr(workspace, "planes", []) or [])
    path_ids = set(range(len(path_info)))
    metrics_by_path = defaultdict(list)
    for metric_index, metric in enumerate(metrics):
        try:
            path_index = int(metric.get("path_index", -1))
        except (TypeError, ValueError):
            continue
        if path_index < 0:
            continue
        metric.setdefault("plane_index", int(metric_index))
        metrics_by_path[path_index].append(metric)
        path_ids.add(path_index)
    for plane in planes:
        try:
            path_index = int(getattr(plane, "path_index", -1))
        except (TypeError, ValueError):
            continue
        if path_index >= 0:
            path_ids.add(path_index)

    if not path_ids:
        return {
            "schema": "pingu.flow_hierarchy.v1",
            "status": "not_run",
            "summary": "No paths are available.",
            "sort_rule": "siblings sorted by descending mean absolute net flow, then path index",
            "statistics": "mean and population standard deviation across planes",
            "labels": [],
            "junctions": [],
            "roots": [],
        }

    path_ids = sorted(path_ids)
    owner_label = _path_owner_labels(workspace, metrics_by_path, path_ids)
    reverse_labels = _label_names(workspace)
    graph_topology = {int(record["path_index"]): record for record in
                      dict(getattr(workspace, "graph_hierarchy", {}) or {}).get("paths", [])}
    group_for_path = {}
    for path_index in path_ids:
        info = path_info[path_index] if 0 <= path_index < len(path_info) else {}
        group_for_path[path_index] = str(info.get("group_name", "") or "")

    def label_name(path_index):
        label_value = int(owner_label.get(int(path_index), 0) or 0)
        if label_value > 0:
            return reverse_labels.get(label_value, f"Label {label_value}")
        group_name = group_for_path.get(int(path_index), "")
        return group_name if group_name else "Unlabeled"

    path_stats = {path_index: _metric_statistics(metrics_by_path.get(path_index, [])) for path_index in path_ids}

    def sort_flow(path_index):
        value = path_stats[path_index]["net_flow_mL_beat"].get("mean")
        return abs(float(value)) if value is not None and np.isfinite(float(value)) else -1.0

    plane_rows = defaultdict(list)
    for metric_index, metric in enumerate(metrics):
        try:
            path_index = int(metric.get("path_index", -1))
        except (TypeError, ValueError):
            continue
        if path_index < 0:
            continue
        plane_index = int(metric.get("plane_index", metric_index))
        distance = metric.get("distance")
        if distance is None and 0 <= plane_index < len(planes):
            distance = getattr(planes[plane_index], "distance", None)
        plane_rows[path_index].append({
            "plane_index": plane_index,
            "distance_mm": _json_value(distance),
            "net_flow_mL_beat": _json_value(metric.get("netflow_mL_beat")),
            "signed_net_flow_mL_beat": _json_value(metric.get("net_netflow_signed_mL_beat")),
            "peak_flow_mL_s": _json_value(_peak_flow_rate(metric)),
            "mean_velocity_cm_s": _json_value(metric.get("meanv_cm_s")),
            "peak_velocity_cm_s": _json_value(metric.get("peakv_cm_s")),
            "area_mean_mm2": _json_value(_finite_summary(metric.get("area_mm2", []))["mean"]),
        })
    for rows in plane_rows.values():
        rows.sort(key=lambda row: (
            float(row["distance_mm"]) if row.get("distance_mm") is not None else np.inf,
            int(row["plane_index"]),
        ))
        for sequence, row in enumerate(rows, start=1):
            row["sequence"] = int(sequence)

    plane_qc = dict(getattr(getattr(workspace, "derived", None), "plane_qc", {}) or {})
    qc_forks = {
        int(item.get("fork_id", index)): dict(item)
        for index, item in enumerate(list(plane_qc.get("forks", []) or []))
        if isinstance(item, dict)
    }
    source_forks = list(getattr(workspace, "forks", []) or [])
    fork_count = max(len(source_forks), max(qc_forks.keys(), default=-1) + 1)

    incoming_to_outgoing = defaultdict(set)
    raw_junctions = []
    for fork_id in range(fork_count):
        source = dict(source_forks[fork_id]) if fork_id < len(source_forks) else {}
        qc_item = qc_forks.get(fork_id, {})
        incoming = [int(value) for value in qc_item.get("left", source.get("left", [])) if int(value) in path_ids]
        outgoing = [int(value) for value in qc_item.get("right", source.get("right", [])) if int(value) in path_ids]
        for parent in incoming:
            incoming_to_outgoing[parent].update(outgoing)
        ic_value = qc_item.get("ic", dict(plane_qc.get("fork_ic", {}) or {}).get(str(fork_id)))
        raw_junctions.append({
            "fork_id": int(fork_id),
            "incoming_path_indices": incoming,
            "outgoing_path_indices": outgoing,
            "internal_consistency": _json_value(ic_value),
            "status": str(qc_item.get("status", "not_available" if ic_value is None else "ok")),
        })

    parent_candidates = defaultdict(list)
    for parent, children in incoming_to_outgoing.items():
        for child in children:
            child_key = (int(owner_label.get(child, 0)), label_name(child))
            parent_key = (int(owner_label.get(parent, 0)), label_name(parent))
            if child != parent and child_key == parent_key:
                parent_candidates[child].append(parent)
    parent_of = {}
    for child, candidates in parent_candidates.items():
        parent_of[child] = sorted(set(candidates), key=lambda value: (-sort_flow(value), value))[0]
    if graph_topology:
        parent_of = {path_index: record["display_parent_path_index"] for path_index, record in graph_topology.items()
                     if path_index in path_ids and record.get("display_parent_path_index") in path_ids}

    for start in path_ids:
        chain = set()
        current = start
        while current in parent_of:
            if current in chain:
                parent_of.pop(current, None)
                break
            chain.add(current)
            current = parent_of[current]

    children_of = defaultdict(list)
    for child, parent in parent_of.items():
        children_of[parent].append(child)
    for parent in children_of:
        children_of[parent].sort(key=lambda value: (-sort_flow(value), value))

    roots_by_label = defaultdict(list)
    for path_index in path_ids:
        if path_index not in parent_of:
            roots_by_label[(int(owner_label.get(path_index, 0)), label_name(path_index))].append(path_index)
    for roots in roots_by_label.values():
        roots.sort(key=lambda value: (-sort_flow(value), value))

    display_names = {}
    levels = {}

    def assign_names(path_index, name, level):
        if path_index in display_names:
            return
        display_names[path_index] = str(name)
        levels[path_index] = int(level)
        if path_index in graph_topology:
            record = graph_topology[path_index]
            levels[path_index] = record.get("group_level")
            grade = record.get("group_level") if record.get("group_level") is not None else "?"
            display_names[path_index] = f"{'/'.join(record.get('label_names', [])) or label_name(path_index)} · G{grade} · Path {path_index}"
        for sibling_index, child in enumerate(children_of.get(path_index, []), start=1):
            suffix = (
                str(sibling_index)
                if int(level) == 0 and "-R" not in str(name)
                else f"-{sibling_index}"
            )
            assign_names(child, f"{name}{suffix}", int(level) + 1)

    label_keys = sorted({(int(owner_label.get(i, 0)), label_name(i)) for i in path_ids},
                        key=lambda item: (item[0] <= 0, item[0], item[1].casefold()))
    for _label_value, name in label_keys:
        roots = roots_by_label[(_label_value, name)]
        for root_index, path_index in enumerate(roots, start=1):
            root_name = name if root_index == 1 else f"{name}-R{root_index}"
            assign_names(path_index, root_name, 0)
    for path_index in path_ids:
        if path_index not in display_names:
            assign_names(path_index, f"{label_name(path_index)}-R", 0)

    junctions = []
    junctions_by_path = defaultdict(list)
    for raw in raw_junctions:
        incoming = sorted(raw["incoming_path_indices"], key=lambda value: (-sort_flow(value), value))
        outgoing = sorted(raw["outgoing_path_indices"], key=lambda value: (-sort_flow(value), value))
        left_text = " + ".join(display_names.get(value, f"Path {value}") for value in incoming) or "?"
        right_text = " + ".join(display_names.get(value, f"Path {value}") for value in outgoing) or "?"
        item = dict(raw)
        item["incoming_path_indices"] = incoming
        item["outgoing_path_indices"] = outgoing
        item["incoming_names"] = [display_names.get(value, f"Path {value}") for value in incoming]
        item["outgoing_names"] = [display_names.get(value, f"Path {value}") for value in outgoing]
        item["equation"] = f"{left_text} = {right_text}"
        junctions.append(item)
        for path_index in set(incoming + outgoing):
            junctions_by_path[path_index].append(item)

    path_ic = dict(plane_qc.get("path_ic", {}) or {})

    def build_node(path_index):
        node = {
            "name": display_names[path_index],
            "label_id": int(owner_label.get(path_index, 0) or 0),
            "label_name": label_name(path_index),
            "group_name": group_for_path.get(path_index, ""),
            "subgroup_id": graph_topology.get(path_index, {}).get("subgroup_id"),
            "subgroup_index": graph_topology.get(path_index, {}).get("subgroup_index"),
            "path_index": int(path_index),
            "branch_level": levels.get(path_index, 0),
            "graph_topology": dict(graph_topology.get(path_index, {})),
            "parent_path_index": int(parent_of[path_index]) if path_index in parent_of else None,
            "statistics": path_stats[path_index],
            "internal_consistency": _json_value(path_ic.get(str(path_index))),
            "junctions": [dict(item) for item in junctions_by_path.get(path_index, [])],
            "planes": [dict(row) for row in plane_rows.get(path_index, [])],
            "children": [],
        }
        node["children"] = [build_node(child) for child in children_of.get(path_index, [])]
        return node

    roots = []
    label_summaries = []
    for label_value, name in label_keys:
        label_paths = [path_index for path_index in path_ids if label_name(path_index) == name and int(owner_label.get(path_index, 0)) == int(label_value)]
        label_metrics = [metric for path_index in label_paths for metric in metrics_by_path.get(path_index, [])]
        ic_values = []
        for path_index in label_paths:
            value = path_ic.get(str(path_index))
            if value is not None:
                try:
                    if np.isfinite(float(value)):
                        ic_values.append(float(value))
                except (TypeError, ValueError):
                    pass
        label_summaries.append({
            "label_id": int(label_value),
            "label_name": name,
            "path_count": int(len(label_paths)),
            "root_count": int(len(roots_by_label[(label_value, name)])),
            "statistics": _metric_statistics(label_metrics),
            "minimum_path_internal_consistency": float(min(ic_values)) if ic_values else None,
        })
        roots.extend(build_node(path_index) for path_index in roots_by_label[(label_value, name)])

    status = "available" if metrics else "topology_only"
    return {
        "schema": "pingu.flow_hierarchy.v1",
        "status": status,
        "summary": f"{len(path_ids)} paths, {len(metrics)} planes, {len(junctions)} flow junctions",
        "sort_rule": "siblings sorted by descending mean absolute net flow, then path index",
        "statistics": "mean and population standard deviation across planes",
        "units": {
            "net_flow": "mL/beat",
            "peak_flow": "mL/s",
            "velocity": "cm/s",
            "distance": "mm",
            "consistency": "0-1",
        },
        "labels": label_summaries,
        "subgroups": [{**subgroup, "root_path_indices": [root["path_index"] for root in roots
                       if root.get("subgroup_id") == subgroup["subgroup_id"]]}
                      for group in dict(getattr(workspace, "graph_hierarchy", {}) or {}).get("groups", [])
                      for subgroup in group.get("subgroups", [])],
        "junctions": junctions,
        "roots": roots,
    }


def build_quality_report(workspace, source_path="", run_context=None, *, dependency_signature=None):
    ws = workspace
    checks = []
    exclusion_checks, exclusions = build_exclusion_checks(ws, _check)
    checks.extend(exclusion_checks)
    flow_hierarchy = _flow_hierarchy_report(ws)
    flow = getattr(ws, "flow_raw", None)
    resolution = np.asarray(getattr(ws, "resolution", [np.nan] * 3), dtype=float).reshape(-1)[:3]
    geometry_ok = resolution.size == 3 and np.all(np.isfinite(resolution)) and np.all(resolution > 0.0)
    checks.append(_check(
        "input.geometry",
        "Input & QC",
        "recorded" if geometry_ok else "unavailable",
        "Physical geometry",
        f"spacing={resolution.tolist()} mm" if geometry_ok else "Resolution is missing, non-finite, or non-positive.",
        value={"resolution_mm": resolution.tolist(), "origin_mm": np.asarray(getattr(ws, "origin", [0, 0, 0]), dtype=float).reshape(-1)[:3].tolist()},
    ))

    if np.ndim(flow) != 5 or np.shape(flow)[-1] != 3 or min(np.shape(flow)) <= 0:
        checks.append(_check(
            "input.flow",
            "Input & QC",
            "unavailable",
            "Velocity data",
            "No three-component velocity field is loaded.",
        ))
    else:
        sampled_flow, stride = _sample_flow(flow)
        finite_fraction = float(np.count_nonzero(np.isfinite(sampled_flow)) / max(1, sampled_flow.size))
        checks.append(_check(
            "input.flow",
            "Input & QC",
            "recorded",
            "Velocity data",
            f"shape={list(np.asarray(flow).shape)}, finite={finite_fraction:.3%}",
            value={"shape": list(np.asarray(flow).shape), "finite_fraction": finite_fraction, "sample_stride": int(stride)},
        ))

        venc = np.asarray(getattr(ws, "venc", []), dtype=float).reshape(-1)
        if venc.size >= 3 and np.all(np.isfinite(venc[:3])) and np.all(venc[:3] > 0.0):
            sample = np.asarray(sampled_flow, dtype=float)
            mask = getattr(ws, "segmask_3d", None)
            if mask is not None and np.shape(mask) == np.shape(flow)[:3]:
                sampled_mask = np.asarray(mask, dtype=bool)[::stride, ::stride, ::stride]
                sample = sample[sampled_mask]
            ratios = np.abs(sample) / venc[:3].reshape((1,) * (sample.ndim - 1) + (3,))
            finite_ratios = ratios[np.isfinite(ratios)]
            saturation_fraction = float(np.mean(finite_ratios >= 0.95)) if finite_ratios.size else 0.0
            checks.append(_check(
                "input.venc_saturation",
                "Input & QC",
                "recorded",
                "VENC saturation screening",
                f"{saturation_fraction:.3%} of sampled component values reach at least 95% of VENC.",
                value={"fraction": saturation_fraction, "venc_cm_s": venc[:3].tolist(), "sample_stride": int(stride)},
            ))
        else:
            checks.append(_check(
                "input.venc_saturation",
                "Input & QC",
                "unavailable",
                "VENC saturation screening",
                "VENC metadata is unavailable.",
            ))

    correction = dict((getattr(getattr(ws, "input_state", None), "metadata", {}) or {}).get("background_phase_correction", {}) or {})
    correction_enabled = bool(getattr(getattr(getattr(ws, "loader_params", None), "background_phase_correction", None), "enabled", False))
    correction_applied = bool(correction.get("applied", correction_enabled and bool(correction)))
    dual = [correction[k] for k in ("dual_venc_low", "dual_venc_high") if isinstance(correction.get(k), dict)]
    if dual and "applied" not in correction:
        correction_applied = len(dual) == 2 and all(c.get("applied") for c in dual)
    checks.append(_check(
        "input.background_phase",
        "Input & QC",
        "recorded" if correction_applied else "unavailable",
        "Background phase provenance",
        "Applied correction metadata is recorded." if correction_applied else "No complete applied correction is recorded.",
        value=correction,
    ))

    fine_segmentation = getattr(ws, "segmentation_analysis_labels_3d", None)
    segmentation = fine_segmentation if fine_segmentation is not None else getattr(ws, "segmask_labels_3d", None)
    if segmentation is None:
        segmentation = getattr(ws, "segmask_3d", None)
    if segmentation is None and ws.segmask_raw is not None:
        segmentation = np.max(ws.segmask_raw, axis=3) if ws.segmask_raw.ndim == 4 else ws.segmask_raw
    if segmentation is None:
        checks.append(_check(
            "segmentation.availability",
            "Segmentation",
            "unavailable",
            "Segmentation",
            "No active segmentation is available.",
        ))
    else:
        seg = np.asarray(segmentation)
        binary = seg > 0
        retained_components = int(ndi_label(binary)[1])
        label_values = [int(x) for x in np.unique(seg) if int(x) > 0]
        volume_mm3 = float(np.count_nonzero(binary) * np.prod(np.ones(3) if fine_segmentation is not None else resolution)) if geometry_ok else None
        checks.append(_check(
            "segmentation.availability",
            "Segmentation",
            "recorded",
            "Segmentation content",
            f"labels={len(label_values)}, components={retained_components}, volume={volume_mm3:.1f} mm^3" if volume_mm3 is not None else f"labels={len(label_values)}, components={retained_components}",
            value={"labels": label_values, "component_count": retained_components, "volume_mm3": volume_mm3},
        ))

        seg4d = getattr(ws, "segmentation_analysis_labels", None)
        if seg4d is None:
            seg4d = getattr(ws, "segmask_labels", None)
        if seg4d is None:
            seg4d = getattr(ws, "segmask_binary", None)
        if seg4d is not None and np.asarray(seg4d).ndim == 4 and np.asarray(seg4d).shape[3] > 1:
            volumes = np.count_nonzero(np.asarray(seg4d) > 0, axis=(0, 1, 2)).astype(float)
            mean_volume = float(np.mean(volumes))
            volume_cv = float(np.std(volumes) / mean_volume) if mean_volume > 0.0 else np.inf
            checks.append(_check(
                "segmentation.temporal_stability",
                "Segmentation",
                "recorded",
                "Temporal segmentation stability",
                f"foreground-volume CV={volume_cv:.2%}",
                value={"volume_cv": volume_cv, "voxel_counts": volumes.tolist()},
            ))

    graph = getattr(ws, "graph", None)
    graph_points = np.asarray(getattr(graph, "points", []), dtype=float).reshape(-1, 3)
    graph_edges = np.asarray(getattr(graph, "edges", []), dtype=int).reshape(-1, 2)
    if len(graph_points) == 0:
        checks.append(_check(
            "centerline.topology",
            "Centerline & Planes",
            "unavailable",
            "Centerline topology",
            "No centerline graph is available.",
        ))
    else:
        topology = _graph_topology(graph_points, graph_edges)
        checks.append(_check(
            "centerline.topology",
            "Centerline & Planes",
            "recorded",
            "Centerline topology",
            f"components={topology['components']}, endpoints={topology['endpoints']}, branches={topology['branch_nodes']}, cycles={topology['cycle_rank']}",
            value=topology,
        ))

    checks.append(build_cycle_check(ws, _check))
    for group, state in ws.multilabel_groups.items():
        cleanup = state.get("cycle_cleanup") or {}
        for record in cleanup.get("rejected_paths", []):
            reason = record.get("reason")
            if reason not in {"preserve_component", "preserve_positive_label_coverage"}:
                continue
            score, cutoff = record.get("flow_C", record.get("direction_confidence")), record.get("flow_threshold")
            if score is None or cutoff is None or not np.isfinite(score) or not score < cutoff:
                continue
            points = record.get("points_mm", [])
            audit_id = record.get("audit_id")
            if not audit_id:
                continue
            guard = "connectivity" if reason == "preserve_component" else "label coverage"
            checks.append(_check(f"centerline.flow_guard:{group}:{audit_id}", "Centerline & Planes", "recorded",
                f"Retained segment · {group} · {audit_id}",
                f"Flow-C retained the segment to preserve {guard}. C = {score:.3f}, threshold {cutoff:g}.",
                value={"C": score, "group": group, "segment_id": audit_id, "reason": reason,
                       "label_ids": record.get("source_labels", []),
                       "center_local_mm": points[len(points) // 2] if len(points) else None}))
    checks.extend(build_plane_placement_checks(ws, _check))

    hierarchy = dict(getattr(ws, "graph_hierarchy", {}) or {})
    hierarchy_paths = list(hierarchy.get("paths", []))
    if hierarchy_paths:
        unresolved = [record["path_index"] for record in hierarchy_paths if record.get("group_level") is None]
        conflicts = [dict(group_name=group["group_name"], node=junction["node"])
                     for group in hierarchy.get("groups", []) for junction in group.get("junctions", [])
                     if junction.get("kind") == "direction_conflict"]
        checks.append(_check("centerline.hierarchy", "Centerline & Planes", "recorded",
            "Group flow topology", f"{len(hierarchy_paths) - len(unresolved)}/{len(hierarchy_paths)} paths ranked; {len(conflicts)} direction conflicts",
            value={"unresolved_path_indices": unresolved, "direction_conflicts": conflicts,
                   "details_ref": "graph_hierarchy"}))

    if not list(getattr(ws, "planes", []) or []):
        checks.append(_check(
            "planes.geometry",
            "Centerline & Planes",
            "unavailable",
            "Plane geometry",
            "No analysis planes are available.",
        ))
    else:
        plane_stats = _plane_geometry_stats(ws)
        max_angle = plane_stats["max_normal_angle_deg"]
        max_offset = plane_stats["max_centerline_offset_mm"]
        checks.append(_check(
            "planes.geometry",
            "Centerline & Planes",
            "recorded" if not plane_stats["invalid_plane_indices"] else "unavailable",
            "Plane geometry",
            f"planes={len(ws.planes)}, max normal angle={max_angle if max_angle is not None else 'n/a'} deg, max path offset={max_offset if max_offset is not None else 'n/a'} mm",
            value=plane_stats,
        ))

    metrics = current_plane_metrics(ws)
    if not metrics:
        checks.append(_check(
            "hemodynamics.plane_metrics",
            "Hemodynamics",
            "unavailable",
            "Plane metrics",
            "Plane metrics have not been calculated.",
        ))
    else:
        empty_planes = []
        area_cvs = []
        for i, metric in enumerate(metrics):
            plane_index = metric.get("plane_index", i)
            areas = np.asarray(metric.get("area_mm2", []), dtype=float)
            finite_areas = areas[np.isfinite(areas)]
            if finite_areas.size == 0 or float(np.max(finite_areas)) <= 0.0:
                empty_planes.append(int(plane_index))
            elif float(np.mean(finite_areas)) > 0.0:
                area_cvs.append(float(np.std(finite_areas) / np.mean(finite_areas)))
        plane_qc = dict(getattr(getattr(ws, "derived", None), "plane_qc", {}) or {})
        layout_qc = dict(plane_qc.get("plane_layout", {}) or {})
        dropped_plane_items = [
            item for item in list(layout_qc.get("planes", []) or [])
            if isinstance(item, dict) and not bool(item.get("valid", True))
        ]
        no_valid_paths = [
            item for item in list(layout_qc.get("paths", []) or [])
            if isinstance(item, dict) and str(item.get("path_status", "")) == "no_valid_planes"
        ]
        checks.append(_check(
            "hemodynamics.plane_metrics",
            "Hemodynamics",
            "recorded",
            "Plane sampling",
            f"metrics={len(metrics)}, empty planes={len(empty_planes)}, dropped planes={len(dropped_plane_items)}, "
            f"paths without valid planes={len(no_valid_paths)}, max area CV={max(area_cvs) if area_cvs else 0.0:.2%}",
            value={
                "metric_count": len(metrics),
                "empty_plane_indices": empty_planes,
                "dropped_plane_count": len(dropped_plane_items),
                "no_valid_path_count": len(no_valid_paths),
                "max_area_cv": max(area_cvs) if area_cvs else 0.0,
            },
        ))

        inferred_roi = []
        for index, metric in enumerate(metrics):
            phases = [t for t, mode in enumerate(metric.get('roi_resolution_t', []))
                      if mode in {'interpolated', 'single_source_hold'}]
            if phases:
                inferred_roi.append({'plane_index': metric.get('plane_index', index), 'phases': phases,
                    'source_frames': metric.get('roi_source_frames_t', []),
                    'resolution': metric.get('roi_resolution_t', [])})
        if inferred_roi:
            checks.append(_check('hemodynamics.temporal_roi', 'Hemodynamics', "recorded",
                'Inferred temporal contours',
                f'{len(inferred_roi)} planes use interpolated or single-source ROI geometry; fields are sampled at the current phase.',
                value={'planes': inferred_roi}))
        ic_values = []
        for collection in (
            dict(plane_qc.get("path_ic", {}) or {}).values(),
            dict(plane_qc.get("segmentation_label_ic", {}) or {}).values(),
            dict(plane_qc.get("fork_ic", {}) or {}).values(),
        ):
            ic_values.extend(
                float(value) for value in collection
                if value is not None and np.isfinite(float(value))
            )
        if ic_values:
            min_ic = float(min(ic_values))
            checks.append(_check(
                "hemodynamics.flow_consistency",
                "Hemodynamics",
                "recorded",
                "Flow internal consistency",
                f"minimum path/fork consistency={min_ic:.3f}",
                value={"minimum_ic": min_ic, "path_ic": plane_qc.get("path_ic", {}),
                       "segmentation_label_ic": plane_qc.get("segmentation_label_ic", {}),
                       "fork_ic": plane_qc.get("fork_ic", {})},
            ))

    pwv_results = list(getattr(getattr(ws, "derived", None), "pwv_results", []) or [])
    requested = (run_context or {}).get("requested_metrics") or ()
    requested_pwv = requested.get("pwv") if isinstance(requested, dict) else "pwv" in requested
    if pwv_results or requested_pwv:
        if not pwv_results:
            checks.append(_check(
                "hemodynamics.pwv",
                "Hemodynamics",
                "unavailable",
                "PWV fit",
                "PWV is enabled but no fit result is available.",
            ))
        else:
            stale_pwv = any(item.get("validity") == "stale" for item in pwv_results)
            ok_results = [item for item in pwv_results if pwv_available(item)]
            r2_values = [float(item["fit_r2"]) for item in ok_results if item.get("fit_r2") is not None]
            min_r2 = min(r2_values) if r2_values else None
            checks.append(_check(
                "hemodynamics.pwv",
                "Hemodynamics",
                "recorded",
                "PWV fit",
                f"successful groups={len(ok_results)}/{len(pwv_results)}, minimum R2={min_r2 if min_r2 is not None else 'n/a'}",
                value={"successful_groups": len(ok_results), "group_count": len(pwv_results), "minimum_fit_r2": min_r2,
                       "quality_flags": {str(item.get("name")): item.get("quality_flags", []) for item in pwv_results}},
            ))
            if stale_pwv:
                checks[-1]["validity"] = "stale"

    stale_families = stale_metric_families(ws)
    if stale_families:
        check = _check("hemodynamics.derived_validity", "Hemodynamics", "unavailable", "Derived measurement validity",
            "Needs recalculation: "+", ".join(stale_families), value=stale_families)
        check["validity"] = "stale"
        checks.append(check)
    for step, failure in getattr(ws.pipeline, "errors", {}).items():
        failure = dict(failure)
        check = _check("execution."+str(step), "Execution", "fail", "Processing failed: "+str(step),
            failure.get("message", "Processing failed; output is unavailable."), value=failure,
            action="Correct the execution error and rerun the affected step.")
        check["failure_kind"] = "execution"
        checks.append(check)
    signature = dependency_signature or workspace_signature(ws)
    annotate_checks(ws, checks, signature)
    reviews = ws.input_state.metadata.get("quality_reviews", {})
    for record in iter_issues({"checks": checks}):
        if record["issue_id"] in reviews:
            record["review"] = dict(reviews[record["issue_id"]])
    completeness = build_completeness(ws, run_context or {})
    overall_status = {"complete": "ready", "missing": "incomplete", "failed": "not_ready"}[completeness["status"]]
    status_counts = {status: sum(item["status"] == status for item in checks)
                     for status in ("recorded", "unavailable", "fail")}

    return {
        "schema": QUALITY_REPORT_SCHEMA,
        "dependency_signature": signature,
        "analysis_revision": int(ws.analysis_revision),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source_path or getattr(getattr(ws, "paths", None), "flow_path", "") or ""),
        "source_format": str(getattr(getattr(ws, "input_state", None), "source_format", "") or ""),
        "source_group": getattr(getattr(ws, "input_state", None), "source_group", None),
        "overall_status": overall_status,
        "completeness": _json_value(completeness),
        "status_counts": status_counts,
        "checks": checks,
        "flow_hierarchy": flow_hierarchy,
        "graph_hierarchy": dict(getattr(ws, "graph_hierarchy", {}) or {}),
        "exclusions": _json_value(exclusions),
        "run_context": _json_value(dict(run_context or {})),
        "interpretation": "Completeness describes requested results only. It does not establish clinical validity.",
    }


def save_quality_report(workspace, out_path, source_path="", run_context=None, report=None):
    payload = report if report is not None else build_quality_report(workspace, source_path=source_path, run_context=run_context)
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    from pingu.io.case_output import atomic_json_write
    atomic_json_write(out_path, _json_value(payload))
    return out_path
