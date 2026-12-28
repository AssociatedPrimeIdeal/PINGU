from pathlib import Path
import base64
import gzip
import json

from scipy.ndimage import map_coordinates
import numpy as np

from pingu.rendering.datasets import display_support_surface
from pingu.runtime.resources import memory_budget_bytes
from pingu.runtime.tasks import check_cancelled


def smooth_report_surface(volume, labelled, spacing, extrema, face_budget, boundary_count):
    if not extrema or face_budget < 4:
        return []
    anchors = np.concatenate(list(extrema.values()))
    lo, hi = anchors.min(axis=0), anchors.max(axis=0) + 1
    box = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
    values = volume[box]
    available = memory_budget_bytes()
    estimated = 12 * int(np.prod(np.asarray(values.shape) + 2)) + 512 * boundary_count
    if available is not None and estimated > available:
        return []
    mask = np.isfinite(values) & (values > 0)
    spacing = np.asarray(spacing, dtype=float)
    mesh = display_support_surface(mask, spacing, (lo - .5) * spacing, smooth_iter=0)
    if mesh is None or not mesh.n_cells:
        return []
    check_cancelled()
    if labelled:
        p = mesh.points / spacing - lo
        near = np.rint(p).astype(int)
        axis = np.argmax(np.abs(p - near), axis=1)
        rows = np.arange(len(p))
        left = near.copy()
        left[rows, axis] = np.floor(p[rows, axis]).astype(int)
        right = left.copy()
        right[rows, axis] += 1
        def labels_at(indices):
            valid = np.all((indices >= 0) & (indices < values.shape), axis=1)
            result = np.zeros(len(indices), dtype=np.int32)
            selected = values[tuple(indices[valid].T)]
            usable = np.isfinite(selected) & (selected > 0) & (selected == np.rint(selected)) & (selected <= np.iinfo(np.int32).max)
            result[valid] = np.where(usable, selected, 0)
            return result
        mesh.point_data['review_label'] = np.maximum(labels_at(left), labels_at(right))

    smoothed = mesh.smooth_taubin(n_iter=20, pass_band=.1, normalize_coordinates=True)
    delta = np.asarray(smoothed.points, dtype=float) - mesh.points
    length = np.linalg.norm(delta, axis=1)
    factor = np.minimum(1., .55 * spacing.min() / np.maximum(length, 1e-12))
    smoothed.points = mesh.points + delta * factor[:, None]
    if smoothed.n_cells > face_budget:
        smoothed = smoothed.decimate_pro(1 - face_budget / smoothed.n_cells, preserve_topology=True, splitting=False)
    if smoothed.n_cells > face_budget or not smoothed.n_cells:
        return []
    check_cancelled()
    triangles = smoothed.faces.reshape(-1, 4)[:, 1:]
    row = {'vertices_mm': np.round(smoothed.points, 4).tolist(), 'triangles': triangles.tolist(),
           'representation': 'smoothed_display_surface'}
    if labelled:
        ids = np.asarray(smoothed.point_data['review_label'])[triangles]
        row['face_labels'] = np.where(ids[:, 1] == ids[:, 2], ids[:, 1], ids[:, 0]).astype(int).tolist()
    return [row]


def _pcmra_slice(workspace, phase, coords):
    mag = workspace.mag_raw
    flow = getattr(workspace, "flow_raw", None)
    if mag is None or flow is None:
        return None
    mag, flow = np.asarray(mag), np.asarray(flow)
    if flow.ndim != 5 or mag.ndim not in (3, 4) or mag.shape[:3] != flow.shape[:3] or phase >= flow.shape[3]:
        return None
    bounds = tuple(range(1, coords.ndim))
    lower = np.maximum(np.floor(coords.min(axis=bounds)).astype(int), 0)
    upper = np.minimum(np.ceil(coords.max(axis=bounds)).astype(int) + 1, flow.shape[:3])
    if np.any(upper <= lower):
        return np.zeros(coords.shape[1:], dtype=np.float32)
    region = tuple(slice(start, end) for start, end in zip(lower, upper))
    magnitude = mag if mag.ndim == 3 else mag[..., min(phase, mag.shape[3] - 1)]
    speed = np.linalg.norm(np.asarray(flow[region + (phase,)], dtype=np.float32), axis=-1)
    patch = np.asarray(magnitude[region], dtype=np.float32) * speed
    patch = np.nan_to_num(patch, nan=0., posinf=0., neginf=0.)
    return map_coordinates(patch, coords - lower[:, None, None], order=1, output=np.float32, prefilter=False)


def plane_review_slices(ws, plane, frames, size=104):
    normal = np.asarray(plane.normal, dtype=float)
    if not np.isfinite(normal).all() or np.linalg.norm(normal) < 1e-12:
        return []
    normal = normal / np.linalg.norm(normal)
    u = np.cross(np.eye(3)[np.argmin(np.abs(normal))], normal)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    center = np.asarray(plane.center, dtype=float)
    pixels = (np.arange(size) + .5) / size - .5
    directions = pixels[None, :, None] * u - pixels[:, None, None] * v
    result = []
    radius = 0.
    for frame in frames:
        if isinstance(frame, dict) and frame.get("ids"):
            voxels = np.column_stack(np.unravel_index(frame["ids"], frame["shape"], order="F"))
            spacing = np.asarray(frame["spacing"])
            relative = (voxels + frame["offset"]) * spacing - center
            radius = max(radius, float(np.max(np.abs(relative @ np.stack((u, v), axis=1)))) + spacing.max())
    fov = max(24., 3.1 * radius)
    local = center + directions * fov
    coords = np.moveaxis(local / np.asarray(ws.resolution), -1, 0)
    previous_grid = None
    for t, frame in enumerate(frames):
        check_cancelled()
        if not isinstance(frame, dict) or not frame.get("ids"):
            result.append(None)
            continue
        grid_key = (tuple(frame["shape"]), tuple(frame["spacing"]), tuple(np.atleast_1d(frame["offset"])))
        if grid_key != previous_grid:
            shape = np.asarray(frame["shape"])
            ijk = np.floor(local / frame["spacing"] - frame["offset"] + .5).astype(int)
            inside = np.all((ijk >= 0) & (ijk < shape), axis=-1)
            ids = ijk[..., 0] + shape[0] * (ijk[..., 1] + shape[1] * ijk[..., 2])
            previous_grid = grid_key
        roi = (inside & np.isin(ids, frame["ids"])).astype(np.uint8)
        roi[(roi == 1) & np.isin(ids, frame["excluded"])] = 2
        cells = roi.reshape(-1, 4)
        packed = cells[:, 0] | (cells[:, 1] << 2) | (cells[:, 2] << 4) | (cells[:, 3] << 6)
        row = {"size": size, "fov_mm": fov, "mask": base64.b64encode(packed).decode(), "source": "Cut plane"}
        gray = _pcmra_slice(ws, t, coords) if ws.pcmra_array is None else None
        source = ws.pcmra_array if ws.pcmra_array is not None else ws.mag_raw
        title = "PC-MRA" if gray is not None or ws.pcmra_array is not None else "Magnitude"
        if gray is None and source is not None and (source.ndim == 3 or (
                source.ndim == 4 and (source.shape[3] == 1 or t < source.shape[3]))):
            volume = source if source.ndim == 3 else source[..., min(t, source.shape[3] - 1)]
            gray = map_coordinates(volume, coords, order=1, output=np.float32, prefilter=False)
        if gray is not None:
            gray = np.nan_to_num(gray, nan=0., posinf=0., neginf=0.)
            high = max(float(np.percentile(gray, 99)), 1e-9)
            image = np.rint(255 * np.sqrt(np.clip(gray / high, 0., 1.))).astype(np.uint8)
            row.update(gray=base64.b64encode(image).decode(), source=title, windowed=True)
        result.append(row)
    return result


_CASE_DATA = b'<script id="caseData" type="application/octet-stream">'
_END_SCRIPT = b"</script>"
_TOLERANCE_MM = .05


def _case_paths(report):
    with report.open("rb") as handle:
        pending = b""
        while _CASE_DATA not in pending:
            chunk = handle.read(65536)
            if not chunk:
                raise ValueError(f"Missing case data in {report}")
            pending = pending[-len(_CASE_DATA):] + chunk
        pending = pending.split(_CASE_DATA, 1)[1]
        pieces = []
        while _END_SCRIPT not in pending:
            pieces.append(pending[:-len(_END_SCRIPT)])
            chunk = handle.read(65536)
            if not chunk:
                raise ValueError(f"Truncated case data in {report}")
            pending = pending[-len(_END_SCRIPT):] + chunk
        pieces.append(pending.split(_END_SCRIPT, 1)[0])
    data = json.loads(gzip.decompress(base64.b64decode(b"".join(pieces))))
    return {int(row["id"]): row["points"]
            for key in ("paths", "extractedPaths") for row in data.get(key, [])}


def read_plane_paths(report):
    try:
        report = Path(report)
        planes = json.loads(report.with_name("planes.json").read_text(encoding="utf-8"))
        paths = _case_paths(report) if planes else {}
        grouped = {}
        for plane in planes:
            label = plane.get("label_name") or plane.get("segmentation_label") or plane["name"]
            index = int(plane["path_index"])
            points = np.asarray(paths[index], dtype=float)
            if points.ndim != 2 or points.shape[1] != 3 or len(points) < 2 or not np.isfinite(points).all():
                return None
            grouped.setdefault(str(label), {})[index] = points
        return {label: list(occupied.values()) for label, occupied in grouped.items()}
    except (OSError, ValueError, KeyError, TypeError, EOFError):
        return None


def _covers(reference, observed, squared_tolerance):
    first, second = reference[:-1], reference[1:]
    segment = second - first
    norm = np.einsum("ij,ij->i", segment, segment)
    delta = observed[:, None] - first
    dot = np.einsum("ijk,jk->ij", delta, segment)
    fraction = np.divide(dot, norm, out=np.zeros_like(dot), where=norm > 0).clip(0, 1)
    error = delta - fraction[..., None] * segment
    return bool(np.all(np.min(np.einsum("ijk,ijk->ij", error, error), axis=1) <= squared_tolerance))


def _same_path(before, after):
    if np.array_equal(before, after) or np.array_equal(before, after[::-1]):
        return True
    tolerance = _TOLERANCE_MM
    for ends in (after[[0, -1]], after[[-1, 0]]):
        if np.max(np.linalg.norm(before[[0, -1]] - ends, axis=1)) <= tolerance:
            squared = tolerance * tolerance
            return _covers(before, after, squared) and _covers(after, before, squared)
    return False


def compare_plane_paths(before, after):
    if before is None or after is None:
        return {"changed": None, "labels": []}
    changed = []
    for label in sorted(before.keys() | after.keys()):
        old, new = before.get(label, []), after.get(label, [])
        matches = [[_same_path(a, b) for b in new] for a in old]
        if any(not any(row) for row in matches) or any(
            not any(row[j] for row in matches) for j in range(len(new))
        ):
            changed.append(label)
    return {"changed": bool(changed), "labels": changed}


def add_plane_path_comparison(result, before):
    report = result.get("summary", {}).get("analysis_report_file")
    if before is not None and report:
        result["plane_path_change"] = compare_plane_paths(before, read_plane_paths(report))
