from pingu.core.plane_state import ensure_plane_identity, unit_plane_direction as _normalize
import json
import os
import re
from pathlib import Path

import h5py
import numpy as np

from pingu.core.models import PlaneData
from pingu.io.case_output import case_directory_name, case_directory_owner, case_output_id, case_venc_mode


PLANE_POSITION_SCHEMA = "pingu.plane_positions.v2"
PLANE_IMPORT_MODES = ("world", "local", "path_relative")


def make_manual_plane(ws, center, *, coordinate_system="local", normal=(1.0, 0.0, 0.0)):
    center = np.asarray(center, dtype=float).reshape(3)
    if coordinate_system == "world":
        center = center - np.asarray(ws.origin, dtype=float)
    elif coordinate_system != "local":
        raise ValueError("Plane coordinates must be local or world millimetres.")
    if not np.all(np.isfinite(center)):
        raise ValueError("Plane center must have finite coordinates.")
    if ws.flow_raw is not None:
        upper = np.asarray(ws.flow_raw.shape[:3]) * np.asarray(ws.resolution)
        tolerance = 1e-9 if coordinate_system == "world" else 0.0
        if np.any(center < -tolerance) or np.any(center > upper + tolerance):
            raise ValueError("Plane center is outside the loaded physical field of view.")
        center = np.clip(center, 0, upper)
    normal = np.asarray(normal, dtype=float).reshape(3)
    if not np.all(np.isfinite(normal)) or not np.any(normal):
        raise ValueError("Plane normal must be finite and nonzero.")
    normal = normal / np.max(np.abs(normal))
    return PlaneData(center=center, normal=normal / np.linalg.norm(normal), label=0, path_index=-1,
                     placement={"manual_geometry": True, "geometry_source": "coordinates"})


def _path_cumdist(path):
    pts = np.asarray(path, dtype=float).reshape(-1, 3)
    if len(pts) <= 1:
        return np.zeros(len(pts), dtype=float)
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])


def _json_safe(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


def _generic_label_name(label_value):
    return f"Label {int(label_value)}"


def _is_generic_label_name(name, label_value):
    text = str(name or "").strip()
    if not text:
        return True
    label_value = int(label_value)
    return text in {
        _generic_label_name(label_value),
        f"label_{label_value}",
        f"label {label_value}",
    }


def _configured_label_name(ws, label_value):
    label_value = int(label_value)
    for attr_name in ("label_params", "skeleton_params"):
        params = getattr(ws, attr_name, None)
        label_map = getattr(params, "label_map", {}) if params is not None else {}
        for name, value in dict(label_map or {}).items():
            try:
                if int(value) == label_value:
                    return str(name)
            except Exception:
                continue
    return ""


def _segmentation_label_name(ws, label_value):
    seg = getattr(ws, "segmentation", None)
    if seg is None:
        return ""
    label_names = getattr(seg, "label_names", {}) or {}
    return str(label_names.get(str(int(label_value)), "") or "")


def _plane_name_prefix(ws, label):
    if label > 0:
        name = _segmentation_label_name(ws, label).strip()
        if not _is_generic_label_name(name, label):
            return name
        configured = _configured_label_name(ws, label).strip()
        if configured:
            return configured
    return "Plane"


def _plane_naming_label(ws, plane):
    label = int(getattr(plane, "segmentation_label", 0) or 0)
    placement = getattr(plane, "placement", {}) or {}
    if label > 0 or plane.path_index < 0 or placement.get("manual_geometry"):
        return label
    labels = getattr(ws, "segmask_labels_3d", None)
    if labels is None:
        return 0
    voxel = np.rint(np.asarray(plane.center) / np.asarray(ws.resolution))
    if not np.all((voxel >= 0) & (voxel < labels.shape)):
        return 0
    return int(labels[tuple(voxel.astype(int))])


def _next_plane_name(prefix, reserved):
    pattern = re.compile(rf"{re.escape(prefix)}\s*([0-9]+)", re.IGNORECASE)
    previous = (int(match[1]) for name in reserved if (match := pattern.fullmatch(name)))
    return f"{prefix} {max(previous, default=0) + 1}"


def plane_names(ws):
    stored = [(getattr(plane, "name", ""), getattr(plane, "default_name", ""))
              for plane in ws.planes]
    reserved = {name for pair in stored for name in pair if name}
    names = []
    for plane, (name, default) in zip(ws.planes, stored):
        if not default:
            default = _next_plane_name(_plane_name_prefix(ws, _plane_naming_label(ws, plane)), reserved)
            reserved.add(default)
        names.append((name or default, default))
    return names


def named_plane_metrics(ws, metrics):
    from pingu.quality.completeness import export_metric
    names = plane_names(ws)
    rows = []
    for i, metric in enumerate(metrics):
        if not metric:
            rows.append({})
            continue
        name, default = names[metric.get("plane_index", i)]
        rows.append(dict(export_metric(metric, ws.time_count()), name=name, default_name=default))
    return rows


def assign_plane_names(ws):
    for plane, (_, default) in zip(ws.planes, plane_names(ws)):
        plane.default_name = default


def set_contour_plane_name(ws, plane, label):
    prefix = _plane_name_prefix(ws, label)
    if plane.default_name.rpartition(" ")[0] != prefix:
        reserved = {name for other in ws.planes if other is not plane
                    for name in (other.name, other.default_name) if name}
        plane.default_name = _next_plane_name(prefix, reserved)


def _majority_vote_labels_3d(labels):
    seg = np.asarray(labels, dtype=np.int16)
    if seg.ndim == 3:
        return seg
    if seg.ndim != 4:
        return None
    values = [int(x) for x in np.unique(seg)]
    counts = np.stack([(seg == int(value)).sum(axis=3) for value in values], axis=-1)
    winners = np.argmax(counts, axis=-1)
    out = np.zeros(seg.shape[:3], dtype=np.int16)
    for idx, value in enumerate(values):
        out[winners == idx] = int(value)
    return out


def _segmentation_labels_3d(ws):
    labels_3d = getattr(ws, "segmask_labels_3d", None)
    if labels_3d is not None:
        return np.asarray(labels_3d, dtype=np.int16)
    labels = getattr(ws, "segmask_labels", None)
    if labels is None:
        labels = getattr(ws, "segmask_raw", None)
    if labels is None:
        return None
    return _majority_vote_labels_3d(labels)


def _group_labels_for_plane(ws, plane):
    group_name = str(getattr(plane, "group_name", "") or "")
    groups = getattr(ws, "multilabel_groups", {}) or {}
    group_state = groups.get(group_name, {}) if group_name else {}
    labels = []
    if isinstance(group_state, dict):
        for value in list(group_state.get("labels", []) or []):
            try:
                labels.append(int(value))
            except Exception:
                continue
    return labels


def _sample_label_neighborhood(label_volume, ijk, allowed_labels, radius):
    shape = np.asarray(label_volume.shape, dtype=int)
    ijk = np.clip(np.asarray(ijk, dtype=int).reshape(3), 0, shape - 1)
    lo = np.maximum(ijk - int(radius), 0)
    hi = np.minimum(ijk + int(radius) + 1, shape)
    patch = np.asarray(
        label_volume[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]],
        dtype=np.int16,
    ).reshape(-1)
    patch = patch[patch > 0]
    if patch.size == 0:
        return 0
    if allowed_labels:
        patch = patch[np.isin(patch, np.asarray(list(allowed_labels), dtype=np.int16))]
    if patch.size == 0:
        return 0
    values, counts = np.unique(patch, return_counts=True)
    return int(values[np.argmax(counts)])


def _plane_source_label_value(ws, plane, label_volume=None):
    explicit = int(getattr(plane, "segmentation_label", 0) or 0)
    if explicit > 0:
        return explicit
    group_labels = tuple(_group_labels_for_plane(ws, plane))
    if label_volume is None:
        label_volume = _segmentation_labels_3d(ws)
    if label_volume is not None:
        resolution = np.asarray(getattr(ws, "resolution", [1.0, 1.0, 1.0]), dtype=float).reshape(3)
        center = np.asarray(getattr(plane, "center", [0.0, 0.0, 0.0]), dtype=float).reshape(3)
        for radius in (0, 1, 2):
            ijk = np.rint(center / (resolution + 1e-12)).astype(int)
            label_value = _sample_label_neighborhood(label_volume, ijk, group_labels, radius)
            if label_value > 0:
                return int(label_value)
    if len(group_labels) == 1:
        return int(group_labels[0])
    plane_label = int(getattr(plane, "label", 0) or 0)
    if _configured_label_name(ws, plane_label):
        return plane_label
    return 0


def _plane_label_name(ws, plane, label_volume=None):
    label_value = _plane_source_label_value(ws, plane, label_volume=label_volume)
    if label_value <= 0:
        return ""
    configured_name = _configured_label_name(ws, label_value)
    if configured_name:
        return configured_name
    seg_name = _segmentation_label_name(ws, label_value)
    if seg_name and not _is_generic_label_name(seg_name, label_value):
        return seg_name
    if seg_name:
        return seg_name
    return f"label_{label_value}"


def _plane_record(ws, plane_index, label_volume=None, path_info=None, *, names):
    origin = np.asarray(ws.origin, dtype=float).reshape(3)
    plane = ws.planes[int(plane_index)]
    center_local = np.asarray(plane.center, dtype=float).reshape(3)
    record = {
        **ensure_plane_identity(plane),
        "plane_index": int(plane_index),
        "schema_version": 2,
        "name": names[0], "default_name": names[1],
        "center": center_local.tolist(),
        "center_world": (center_local + origin).tolist(),
        "normal": _normalize(plane.normal).tolist(),
        "label": int(plane.label),
        "segmentation_label": int(getattr(plane, "segmentation_label", 0) or 0),
        "label_name": _plane_label_name(ws, plane, label_volume=label_volume),
        "path_index": int(plane.path_index),
        "distance": float(plane.distance),
        "group_name": str(getattr(plane, "group_name", "") or ""),
        "roi_polygon_uv_mm": _json_safe(getattr(plane, "roi_polygon_uv_mm", []) or []),
        "roi_edit_operations": _json_safe(getattr(plane, "roi_edit_operations", {}) or {}),
        "placement": _json_safe(getattr(plane, "placement", {}) or {}),
        "placement_mode": "manual" if int(plane.path_index) < 0 else "path",
    }
    if plane.metrics:
        from pingu.quality.completeness import export_metric
        reserved = set(record)
        metric = export_metric(plane.metrics, ws.time_count())
        record.update({key: value for key, value in _json_safe(metric).items() if key not in reserved})
    if path_info is None:
        path_info = list(getattr(ws, "path_info", []) or [])
    if 0 <= int(plane.path_index) < len(path_info):
        record["path_info"] = _json_safe(path_info[int(plane.path_index)])
    return record


def build_plane_records(ws):
    label_volume = _segmentation_labels_3d(ws)
    path_info = list(getattr(ws, "path_info", []) or [])
    return [
        _plane_record(ws, idx, label_volume=label_volume, path_info=path_info, names=names)
        for idx, names in enumerate(plane_names(ws))
    ]


def _workspace_paths(ws):
    paths = ws.centerline_paths_smooth if len(ws.centerline_paths_smooth) > 0 else ws.centerline_paths
    return [np.asarray(path, dtype=float).reshape(-1, 3) for path in paths]


def _path_group_indices(ws, group_name, path_count):
    group_name = str(group_name or "")
    if not group_name:
        return list(range(int(path_count)))
    indices = []
    for path_idx, info in enumerate(list(getattr(ws, "path_info", []) or [])):
        if path_idx >= int(path_count):
            break
        if str(info.get("group_name", "") or "") == group_name:
            indices.append(int(path_idx))
    state = dict((getattr(ws, "multilabel_groups", {}) or {}).get(group_name, {}) or {})
    offset = int(state.get("path_index_offset", 0) or 0)
    group_paths = list(state.get("centerline_paths_smooth", []) or state.get("centerline_paths", []) or [])
    indices.extend(offset + idx for idx in range(len(group_paths)))
    return sorted({idx for idx in indices if 0 <= idx < int(path_count)})


def _plane_path_position(ws, plane):
    paths = _workspace_paths(ws)
    path_index = int(getattr(plane, "path_index", -1))
    if not (0 <= path_index < len(paths)) or len(paths[path_index]) == 0:
        return {}
    cum = _path_cumdist(paths[path_index])
    path_length = float(cum[-1]) if len(cum) else 0.0
    distance = float(getattr(plane, "distance", 0.0) or 0.0)
    fraction = float(np.clip(distance / path_length, 0.0, 1.0)) if path_length > 1e-12 else 0.0
    group_indices = _path_group_indices(ws, getattr(plane, "group_name", ""), len(paths))
    try:
        group_path_index = int(group_indices.index(path_index))
    except ValueError:
        group_path_index = -1
    return {
        "path_length_mm": path_length,
        "path_fraction": fraction,
        "group_path_index": group_path_index,
    }


def _make_plane_payload(ws, source_path="", plane_indices=None):
    origin = np.asarray(ws.origin, dtype=float).reshape(3)
    if plane_indices is None:
        indices = list(range(len(ws.planes)))
    else:
        indices = sorted({int(idx) for idx in plane_indices if 0 <= int(idx) < len(ws.planes)})
    shape_source = getattr(ws, "flow_raw", None)
    if shape_source is None:
        shape_source = getattr(ws, "mag_raw", None)
    shape_xyz = [] if shape_source is None else [int(x) for x in np.asarray(shape_source).shape[:3]]
    payload = {
        "schema": PLANE_POSITION_SCHEMA,
        "content": "plane_geometry",
        "coordinate_system": "pingu_canonical_world_mm",
        "source": source_path,
        "origin": origin.tolist(),
        "resolution": np.asarray(ws.resolution, dtype=float).reshape(3).tolist(),
        "source_geometry": {
            "origin_mm": origin.tolist(),
            "spacing_mm": np.asarray(ws.resolution, dtype=float).reshape(3).tolist(),
            "shape_xyz": shape_xyz,
            "spatial_order": [str(x) for x in list(getattr(ws, "spatial_order", []))[:3]],
            "source_format": str(getattr(getattr(ws, "input_state", None), "source_format", "") or ""),
            "source_group": getattr(getattr(ws, "input_state", None), "source_group", None),
        },
        "exported_plane_indices": indices,
        "planes": [],
    }
    names = plane_names(ws)
    for i in indices:
        plane = ws.planes[int(i)]
        center_local = np.asarray(plane.center, dtype=float).reshape(3)
        normal = np.asarray(plane.normal, dtype=float).reshape(3)
        if not np.all(np.isfinite(center_local)) or not np.all(np.isfinite(normal)) or np.linalg.norm(normal) <= 1e-12:
            raise ValueError(f"Plane {i} needs a finite position and a nonzero normal")
        item = {
            **ensure_plane_identity(plane),
            "plane_index": int(i),
            "name": names[i][0], "default_name": names[i][1],
            "center": center_local.tolist(),
            "center_local_mm": center_local.tolist(),
            "center_world": (center_local + origin).tolist(),
            "center_world_mm": (center_local + origin).tolist(),
            "normal": _normalize(plane.normal).tolist(),
            "normal_world": _normalize(plane.normal).tolist(),
            "label": int(plane.label),
            "segmentation_label": int(getattr(plane, "segmentation_label", 0) or 0),
            "path_index": int(plane.path_index),
            "distance": float(plane.distance),
            "distance_mm": float(plane.distance),
            "group_name": str(getattr(plane, "group_name", "") or ""),
            "placement": _json_safe(getattr(plane, "placement", {}) or {}),
            "placement_mode": "manual" if int(plane.path_index) < 0 else "path",
        }
        item.update(_plane_path_position(ws, plane))
        payload["planes"].append(item)
    return payload


def save_plane_positions(ws, out_path, source_path="", plane_indices=None, *, source_case=None):
    payload = _make_plane_payload(ws, source_path=source_path, plane_indices=plane_indices)
    if source_case is not None:
        payload["source_case_id"] = case_output_id(source_case, "cli")
        payload["source_venc_mode"] = case_venc_mode(source_case)
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    from pingu.io.case_output import atomic_json_write
    atomic_json_write(out_path, payload)
    return out_path


def save_planes_json(ws, out_path, source_path="", payload=None):
    if payload is None:
        payload = build_plane_records(ws)
    from pingu.io.case_output import atomic_json_write
    atomic_json_write(out_path, payload)
    return out_path


def _write_h5_string(group, name, value):
    return group.create_dataset(name, data=np.asarray(str(value), dtype=h5py.string_dtype(encoding="utf-8")))


def _write_h5_json(group, name, value):
    ds = _write_h5_string(group, name, json.dumps(value, ensure_ascii=False))
    ds.attrs["encoding"] = "json"
    return ds


def _write_h5_sequence(group, name, value):
    items = list(value)
    if not items:
        return _write_h5_json(group, name, items)
    if all(isinstance(item, dict) for item in items):
        sub = group.create_group(name)
        sub.attrs["container"] = "list[dict]"
        for idx, item in enumerate(items):
            child = sub.create_group(f"item_{idx:04d}")
            for key, child_value in sorted(item.items(), key=lambda kv: str(kv[0])):
                _write_h5_value(child, str(key), child_value)
        return sub
    if any(v is None for v in items) and all(v is None or isinstance(v, (int, float, np.number)) for v in items):
        return group.create_dataset(name, data=np.asarray(items, dtype=float))
    try:
        arr = np.asarray(items)
    except Exception:
        return _write_h5_json(group, name, items)
    if arr.dtype.kind in {"i", "u", "f", "b"}:
        return group.create_dataset(name, data=arr)
    if arr.dtype.kind in {"U", "S"}:
        return group.create_dataset(name, data=np.asarray(items, dtype=h5py.string_dtype(encoding="utf-8")))
    return _write_h5_json(group, name, items)


def _write_h5_value(group, name, value):
    if isinstance(value, dict):
        sub = group.create_group(name)
        sub.attrs["container"] = "dict"
        for key, child_value in sorted(value.items(), key=lambda kv: str(kv[0])):
            _write_h5_value(sub, str(key), child_value)
        return sub
    if isinstance(value, np.ndarray):
        arr = np.asarray(value)
        if arr.dtype.kind in {"U", "S"}:
            return group.create_dataset(name, data=np.asarray(arr, dtype=h5py.string_dtype(encoding="utf-8")))
        if arr.dtype.kind in {"i", "u", "f", "b"}:
            return group.create_dataset(name, data=arr)
        return _write_h5_json(group, name, arr.tolist())
    if isinstance(value, (list, tuple)):
        return _write_h5_sequence(group, name, value)
    if value is None:
        return _write_h5_json(group, name, None)
    if isinstance(value, (str, bytes, np.str_)):
        return _write_h5_string(group, name, value.decode("utf-8") if isinstance(value, bytes) else value)
    if isinstance(value, (bool, np.bool_)):
        return group.create_dataset(name, data=np.asarray(bool(value), dtype=np.bool_))
    if isinstance(value, (int, np.integer)):
        return group.create_dataset(name, data=np.asarray(int(value), dtype=np.int64))
    if isinstance(value, (float, np.floating)):
        return group.create_dataset(name, data=np.asarray(float(value), dtype=np.float64))
    return _write_h5_json(group, name, value)


def save_planes_h5(ws, out_path, source_path="", payload=None):
    if payload is None:
        payload = build_plane_records(ws)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with h5py.File(out_path, "w") as h5:
        h5.attrs["schema"] = "pingu.planes.v1"
        h5.attrs["schema_version"] = 2
        h5.attrs["source"] = str(source_path or "")
        h5.attrs["source_format"] = str(getattr(getattr(ws, "input_state", None), "source_format", "") or "")
        h5.attrs["origin"] = np.asarray(ws.origin, dtype=float).reshape(3)
        h5.attrs["resolution"] = np.asarray(ws.resolution, dtype=float).reshape(3)
        h5.attrs["rr_ms"] = float(getattr(ws, "rr", 0.0) or 0.0)
        h5.attrs["plane_count"] = int(len(payload))
        for record in payload:
            plane_index = int(record.get("plane_index", 0))
            group = h5.create_group(f"plane_{plane_index:04d}")
            group.attrs["plane_index"] = plane_index
            _write_h5_json(group, "payload_json", record)
            for key, value in sorted(record.items(), key=lambda kv: str(kv[0])):
                _write_h5_value(group, str(key), value)
    return out_path



def build_pwv_payload(results, source_path="", source_format="", source_group=None):
    return {
        "results": _json_safe(list(results or [])),
        "source": str(source_path or ""),
        "source_format": str(source_format or ""),
        "source_group": None if source_group is None else str(source_group),
    }


def save_pwv_h5(results, out_path, source_path="", source_format="", source_group=None):
    payload = build_pwv_payload(results, source_path=source_path, source_format=source_format, source_group=source_group)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with h5py.File(out_path, "w") as h5:
        h5.attrs["schema"] = "pingu.pwv.v1"
        h5.attrs["source"] = str(source_path or "")
        h5.attrs["source_format"] = str(source_format or "")
        if source_group is not None:
            h5.attrs["source_group"] = str(source_group)
        results_list = list(payload.get("results", []) or [])
        h5.attrs["group_count"] = int(len(results_list))
        _write_h5_json(h5, "payload_json", payload)
        for idx, record in enumerate(results_list):
            name = str(record.get("name", f"group_{idx:04d}") or f"group_{idx:04d}")
            group = h5.create_group(f"group_{idx:04d}")
            group.attrs["group_index"] = int(idx)
            group.attrs["name"] = name
            _write_h5_json(group, "payload_json", record)
            for key, value in sorted(record.items(), key=lambda kv: str(kv[0])):
                _write_h5_value(group, str(key), value)
    return out_path

def load_plane_position_payload(path):
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    if isinstance(payload, dict) and "planes" in payload:
        if not isinstance(payload["planes"], list):
            raise ValueError(f"Invalid plane position file: {path}")
        return payload
    if isinstance(payload, list):
        return {
            "schema": "pingu.plane_positions.legacy",
            "coordinate_system": "legacy_unspecified",
            "planes": payload,
        }
    raise ValueError(f"Invalid plane position file: {path}")


def load_plane_positions(path):
    return load_plane_position_payload(path)["planes"]


def _nearest_path_info(center_world, paths_world, candidate_indices=None):
    best_dist = np.inf
    best_path_idx = -1
    best_point_idx = -1
    best_distance = 0.0
    if candidate_indices is None:
        candidate_indices = range(len(paths_world))
    for path_idx in candidate_indices:
        path = paths_world[int(path_idx)]
        pts = np.asarray(path, dtype=float).reshape(-1, 3)
        if len(pts) == 0:
            continue
        d = np.linalg.norm(pts - center_world.reshape(1, 3), axis=1)
        point_idx = int(np.argmin(d))
        dist = float(d[point_idx])
        if dist < best_dist:
            cum = _path_cumdist(pts)
            best_dist = dist
            best_path_idx = int(path_idx)
            best_point_idx = point_idx
            best_distance = float(cum[point_idx]) if len(cum) > point_idx else 0.0
    return best_path_idx, best_point_idx, best_dist, best_distance


def _path_tangent(path_world, point_idx):
    pts = np.asarray(path_world, dtype=float).reshape(-1, 3)
    if len(pts) == 0:
        return np.array([1.0, 0.0, 0.0], dtype=float)
    i0 = max(0, int(point_idx) - 1)
    i1 = min(len(pts) - 1, int(point_idx) + 1)
    if i1 == i0:
        i1 = min(len(pts) - 1, i0 + 1)
    tangent = pts[i1] - pts[i0]
    return _normalize(tangent)


def _point_at_path_fraction(path, fraction):
    pts = np.asarray(path, dtype=float).reshape(-1, 3)
    if len(pts) == 0:
        raise ValueError("cannot map a plane to an empty centerline path")
    if len(pts) == 1:
        return pts[0].copy(), 0, 0.0
    cum = _path_cumdist(pts)
    target = float(np.clip(fraction, 0.0, 1.0)) * float(cum[-1])
    hi = int(np.searchsorted(cum, target, side="right"))
    hi = min(max(1, hi), len(pts) - 1)
    lo = hi - 1
    denom = float(cum[hi] - cum[lo])
    alpha = 0.0 if denom <= 1e-12 else float((target - cum[lo]) / denom)
    return pts[lo] * (1.0 - alpha) + pts[hi] * alpha, lo, target


def _coerce_plane_payload(plane_items):
    if isinstance(plane_items, dict):
        items = plane_items.get("planes", [])
        if not isinstance(items, list):
            raise ValueError("plane payload 'planes' must be a list")
        return plane_items, items
    return {}, list(plane_items or [])


def _item_center_world(item, payload, target_origin, mode):
    if mode == "local":
        value = item.get("center_local_mm", item.get("center"))
        if value is None:
            raise ValueError("plane has no local center")
        return np.asarray(value, dtype=float).reshape(3) + target_origin
    value = item.get("center_world_mm", item.get("center_world"))
    if value is not None:
        return np.asarray(value, dtype=float).reshape(3)
    value = item.get("center_local_mm", item.get("center"))
    if value is None:
        raise ValueError("plane has no center")
    source_geometry = dict(payload.get("source_geometry", {}) or {})
    source_origin = source_geometry.get("origin_mm", payload.get("origin"))
    if source_origin is None:
        return np.asarray(value, dtype=float).reshape(3)
    return np.asarray(value, dtype=float).reshape(3) + np.asarray(source_origin, dtype=float).reshape(3)


def _relative_target_path(item, ws, path_count):
    group_name = str(item.get("group_name", "") or "")
    candidates = _path_group_indices(ws, group_name, path_count)
    group_rank_value = item.get("group_path_index", -1)
    group_rank = -1 if group_rank_value is None else int(group_rank_value)
    if 0 <= group_rank < len(candidates):
        return int(candidates[group_rank]), "group_path_index"
    source_path_value = item.get("path_index", -1)
    source_path_index = -1 if source_path_value is None else int(source_path_value)
    if source_path_index in candidates:
        return source_path_index, "path_index"
    if candidates:
        return int(candidates[0]), "group_first_path"
    if 0 <= source_path_index < int(path_count):
        return source_path_index, "path_index_without_group"
    return -1, "unmatched"


def project_planes_to_workspace(plane_items, ws, mapping_mode="world", return_report=False):
    mode = str(mapping_mode or "world").strip().lower()
    if mode not in PLANE_IMPORT_MODES:
        raise ValueError(f"unsupported plane import mode: {mapping_mode}; expected one of {', '.join(PLANE_IMPORT_MODES)}")
    payload, items = _coerce_plane_payload(plane_items)
    origin = np.asarray(ws.origin, dtype=float).reshape(3)
    paths_local = _workspace_paths(ws)
    paths_world = [np.asarray(path, dtype=float).reshape(-1, 3) + origin.reshape(1, 3) for path in paths_local]
    if mode == "path_relative" and not paths_world:
        raise ValueError("relative-centerline plane import requires generated centerline paths in the target case")
    planes = []
    report = {
        "schema": str(payload.get("schema", "pingu.plane_positions.legacy")),
        "mapping_mode": mode,
        "source_coordinate_system": str(payload.get("coordinate_system", "legacy_unspecified")),
        "imported_count": 0,
        "skipped_count": 0,
        "ignored_contour_count": 0,
        "content": "plane_geometry",
        "warnings": [],
        "planes": [],
    }
    for source_order, item in enumerate(items):
        if not isinstance(item, dict):
            report["skipped_count"] += 1
            report["warnings"].append(f"plane item {source_order} is not an object")
            continue
        try:
            raw_normal = np.asarray(item.get("normal_world", item.get("normal", [1.0, 0.0, 0.0])), dtype=float).reshape(3)
            if not np.all(np.isfinite(raw_normal)) or np.linalg.norm(raw_normal) <= 1e-12:
                raise ValueError("plane normal must be finite and nonzero")
            imported_normal = _normalize(raw_normal)
            manual_placement = str(item.get("placement_mode", "")).strip().lower() == "manual"
            path_value = item.get("path_index", -1)
            path_index = -1 if path_value is None else int(path_value)
            distance = float(item.get("distance_mm", item.get("distance", 0.0)) or 0.0)
            mapping_source = mode
            projection_error = None
            if mode == "path_relative" and not manual_placement:
                path_index, mapping_source = _relative_target_path(item, ws, len(paths_world))
                if path_index < 0:
                    raise ValueError("no matching target centerline path")
                source_length = float(item.get("path_length_mm", 0.0) or 0.0)
                if "path_fraction" in item:
                    fraction = float(item.get("path_fraction", 0.0) or 0.0)
                elif source_length > 1e-12:
                    fraction = distance / source_length
                else:
                    fraction = 0.0
                    report["warnings"].append(
                        f"plane {item.get('plane_index', source_order)} has no path fraction; mapped to target path start"
                    )
                center_world, segment_idx, distance = _point_at_path_fraction(paths_world[path_index], fraction)
                normal = _path_tangent(paths_world[path_index], segment_idx)
                if float(np.dot(normal, imported_normal)) < 0.0:
                    normal = -normal
            else:
                center_world = _item_center_world(item, payload, origin, mode)
                normal = imported_normal
                if paths_world and not manual_placement:
                    candidates = _path_group_indices(ws, item.get("group_name", ""), len(paths_world))
                    nearest_path_idx, nearest_point_idx, projection_error, nearest_distance = _nearest_path_info(
                        center_world,
                        paths_world,
                        candidate_indices=candidates or None,
                    )
                    if nearest_path_idx >= 0:
                        path_index = int(nearest_path_idx)
                        distance = float(nearest_distance)
                        if "normal_world" not in item and "normal" not in item:
                            normal = _path_tangent(paths_world[path_index], nearest_point_idx)
                elif not manual_placement:
                    path_index = -1
                    report["warnings"].append(
                        f"plane {item.get('plane_index', source_order)} imported without a target centerline"
                    )
            if not np.all(np.isfinite(center_world)):
                raise ValueError("plane position must be finite")
        except (TypeError, ValueError) as exc:
            report["skipped_count"] += 1
            report["warnings"].append(f"plane {item.get('plane_index', source_order)} skipped: {exc}")
            continue
        group_name = str(item.get("group_name", "") or "")
        planes.append(
            PlaneData(
                plane_id=item.get("plane_id", ""),
                name=str(item.get("name") or "") if item.get("name") != item.get("default_name") else "",
                default_name=str(item.get("default_name") or ""),
                geometry_revision=0,
                roi_revision=0,
                center=center_world - origin,
                normal=_normalize(normal),
                label=path_index + 1 if not manual_placement else 0,
                segmentation_label=int(item.get("segmentation_label", 0) or 0),
                path_index=int(path_index),
                distance=float(distance),
                group_name=group_name,
                roi_polygon_uv_mm=[],
                roi_edit_operations={},
                placement={**_json_safe(item.get("placement", {}) or {}), "geometry_source": "imported", "manual_geometry": True},
            )
        )
        if planes[-1].placement.get("contour_source") in {"manual", "automatic_lumen"}:
            planes[-1].placement.pop("contour_source")
        if item.get("roi_polygon_uv_mm") or item.get("roi_edit_operations"):
            report["ignored_contour_count"] += 1
        report["planes"].append(
            {
                "source_plane_index": int(item.get("plane_index", source_order)),
                "target_plane_index": int(len(planes) - 1),
                "target_path_index": int(path_index),
                "group_name": group_name,
                "mapping_source": mapping_source,
                "projection_error_mm": None if projection_error is None or not np.isfinite(projection_error) else float(projection_error),
            }
        )
    report["imported_count"] = int(len(planes))
    if return_report:
        return planes, report
    return planes


def _plane_recovery_grid(ws):
    volume = ws.flow_raw if ws.flow_raw is not None else ws.mag_raw
    return {"origin": np.asarray(ws.origin).tolist(), "spacing": np.asarray(ws.resolution).tolist(),
            "shape": list(volume.shape[:4]) if volume is not None else []}


def save_case_plane_recovery(path, ws, records):
    from pingu.io.case_output import atomic_json_write

    fields = ("plane_id", "geometry_revision", "roi_revision", "name", "default_name",
              "center", "center_world", "normal", "label", "segmentation_label", "path_index",
              "distance", "group_name", "roi_polygon_uv_mm", "roi_edit_operations", "placement")
    paths = ws.centerline_paths_smooth or ws.centerline_paths
    atomic_json_write(path, {"schema": "pingu.plane_recovery.v1", "case_id": ws.paths.output_case_id,
                             "grid": _plane_recovery_grid(ws), "paths": [np.asarray(points).tolist() for points in paths],
                             "path_info": _json_safe(ws.path_info),
                             "planes": [{key: record[key] for key in fields} for record in records]})


def restore_case_plane_records(payload, ws, *, keep_path_indices=False):
    if payload.get("grid") is not None and payload["grid"] != _plane_recovery_grid(ws):
        raise ValueError("Saved planes use a different acquisition grid.")
    records = payload["planes"]
    origin = np.asarray(ws.origin, dtype=float)
    paths = _workspace_paths(ws)
    projected, report = project_planes_to_workspace(records, ws, mapping_mode="local", return_report=True)
    if report["skipped_count"]:
        raise ValueError("Saved results contain invalid plane geometry.")
    ids = set()
    for plane, record in zip(projected, records):
        if "center_world" in record and not np.allclose(np.asarray(record["center_world"]) - plane.center,
                                                       origin, atol=1e-5, rtol=0):
            raise ValueError("Saved plane coordinates use a different image origin.")
        index = int(record.get("path_index", -1))
        if index < 0 or keep_path_indices:
            if index >= len(paths):
                raise ValueError("Saved centerline is unavailable for a linked plane.")
            plane.path_index = index
            plane.distance = float(record.get("distance", 0.))
        elif plane.path_index < 0:
            raise ValueError("Generate the target centerlines before restoring linked planes.")
        else:
            info = ws.path_info[plane.path_index] if plane.path_index < len(ws.path_info) else {}
            plane.group_name = str(info.get("group_name") or plane.group_name)
        plane.placement = {key: value for key, value in (record.get("placement") or {}).items()
                           if key not in {"_draft", "_roi_draft"}}
        plane.roi_polygon_uv_mm = record.get("roi_polygon_uv_mm", [])
        plane.roi_edit_operations = record.get("roi_edit_operations", {})
        plane.geometry_revision = int(record.get("geometry_revision", 0))
        plane.roi_revision = int(record.get("roi_revision", 0))
        if plane.plane_id in ids:
            raise ValueError("Saved results contain duplicate plane IDs.")
        ids.add(plane.plane_id)
    return projected


def _plane_file(directory):
    for name in ("plane_positions.json", "planes.json"):
        path = directory / name
        if path.is_file():
            return path
    return None


def _reference_rank(path, case, identities):
    owner = case_directory_owner(path.parent)
    if owner and owner not in identities:
        return 0
    payload = load_plane_position_payload(path)
    recorded = payload.get("source_case_id")
    if recorded and recorded not in identities:
        return 0
    mode = case_venc_mode(case)
    if "source_venc_mode" in payload and payload["source_venc_mode"] != mode:
        return 0
    geometry = payload.get("source_geometry") or {}
    group = str(getattr(case, "source_group", "") or "").strip("/")
    if "source_group" in geometry and str(geometry["source_group"] or "").strip("/") != group:
        return 0
    source = payload.get("source")
    dicom = (getattr(case, "metadata", {}) or {}).get("dicom_source_directory")
    if source and not (dicom and (recorded or owner)):
        expected = os.path.normcase(os.path.realpath(case.input_path))
        if os.path.normcase(os.path.realpath(source)) != expected:
            return 0
    if recorded or owner:
        return 3

    if group and "source_group" not in geometry:
        return 0
    stem, suffix = _plane_directory_parts(path.parent.name)
    if mode and "source_venc_mode" not in payload and not stem.endswith("__" + mode):
        return 0
    if source:
        return 2
    if suffix and not any(identity.startswith(suffix) for identity in identities):
        return 0
    return 1


def _plane_directory_parts(name):
    name = name.casefold()
    stem, _, suffix = name.rpartition("__")
    if len(suffix) in (8, 16, 32, 64) and re.fullmatch("[0-9a-f]+", suffix):
        return stem, suffix
    return name, ""


def resolve_reuse_plane_file(reuse_spec, case_name, *, case=None, ambiguous=False, multiple=False):
    if not reuse_spec:
        return ""
    root = Path(reuse_spec)
    if not root.is_dir():
        return os.fspath(reuse_spec)
    if case is None:
        return str(_plane_file(root / case_name) or _plane_file(root) or root)

    identities = {case_output_id(case, entry) for entry in ("cli", "gui")}
    legacy = getattr(case, "output_name", "") or Path(case.input_path).stem
    names = {name.casefold() for name in (case_name, case_directory_name(case), legacy)}
    paths = []
    for directory in root.iterdir():
        name = directory.name.casefold()
        if name not in names and _plane_directory_parts(name)[0] not in names:
            continue
        candidate = _plane_file(directory)
        if candidate:
            paths.append(candidate)
    if not paths:
        direct = _plane_file(root)
        if not direct:
            return str(root)
        paths.append(direct)
        ambiguous = ambiguous or multiple

    ranked = [(_reference_rank(path, case, identities), path) for path in paths]
    best = max(rank for rank, _ in ranked)
    matches = [path for rank, path in ranked if rank == best]
    if best == 0 or len(matches) != 1 or (best == 1 and (ambiguous or len(paths) > 1)):
        raise ValueError(
            f"No unambiguous plane reference for {case.input_path} in {root}. "
            "Select a single JSON file for intentional cross-case transfer."
        )
    return str(matches[0])
