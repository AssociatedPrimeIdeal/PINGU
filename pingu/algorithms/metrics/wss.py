import os
import tempfile
import numpy as np
import pyvista as pv
from scipy.ndimage import distance_transform_edt, gaussian_filter
from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance
from vtkmodules.vtkCommonCore import vtkDoubleArray
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from pingu.runtime.tasks import report_progress, task_scope
from .support import _PlaneProcessToken, _mark_plane_process_progress, _wait_plane_processes

from .support import _ensure_mask4d
from .sampling import _build_mask_phase_lookup
from pingu.runtime.resources import bounded_workers, metric_processes


def extract_vectors(polydata):
    return np.stack((polydata["u"], polydata["v"], polydata["w"]), axis=-1)


def get_orthogonal_vectors(vectors, point_normals):
    c = np.sum(vectors * point_normals, axis=1)
    return c[:, None] * point_normals, vectors - c[:, None] * point_normals


def get_vector_magnitude(vectors):
    return np.sqrt(np.sum(vectors * vectors, axis=1))


def align_tangential_samples(reference_vectors, target_vectors):
    reference = np.asarray(reference_vectors, dtype=float)
    target = np.asarray(target_vectors, dtype=float)
    ref_mag = get_vector_magnitude(reference)
    tgt_mag = get_vector_magnitude(target)
    denom = np.maximum(ref_mag * tgt_mag, 1e-12)
    direction = np.sum(reference * target, axis=1) / denom
    return np.clip(direction, -1.0, 1.0) * tgt_mag


def resolve_wss_inward_distance(spacing, inward_distance=None):
    spacing_mm = np.asarray(spacing, dtype=float).reshape(3)
    if not np.all(np.isfinite(spacing_mm)) or np.any(spacing_mm <= 0):
        raise ValueError("WSS spacing must be finite and positive (mm)")
    if inward_distance is None:
        inward_distance = float(np.min(spacing_mm))
    distance = float(inward_distance)
    if not np.isfinite(distance) or distance <= 0:
        raise ValueError("WSS inward distance must be finite and positive (mm)")
    return distance


def calculate_gradient(pc0_tangent_mag, pc1_tangent_mag, pc2_tangent_mag, inward_distance, use_parabolic=True):
    distance = np.asarray(inward_distance, dtype=float)
    if not np.all(np.isfinite(distance) & (distance > 0)):
        raise ValueError("WSS inward distance must be finite and positive (mm)")
    v0, v1, v2 = (np.asarray(v, dtype=float) for v in
                  (pc0_tangent_mag, pc1_tangent_mag, pc2_tangent_mag))
    if distance.ndim == 1 and v0.ndim == 2:
        distance = distance[:, None]
    if use_parabolic:
        return (-3.0 * v0 + 4.0 * v1 - v2) / (2.0 * distance)
    return (v1 - v0) / distance


class _WssWallSupport:

    def __init__(self, wall, spacing):
        self.spacing = np.asarray(spacing, dtype=float)
        self.wall = wall.copy(deep=True)
        self.implicit = vtkImplicitPolyDataDistance()
        self.implicit.SetInput(self.wall)

    def contains(self, points):
        values = vtkDoubleArray()
        self.implicit.FunctionValue(
            numpy_to_vtk(np.ascontiguousarray(points, dtype=float), deep=False), values)
        signed = vtk_to_numpy(values)
        return np.isfinite(signed) & (signed <= 0.0)


def _prepare_wss_wall(mask, spacing, origin, smoothing_iteration, voxel_centered=False):
    mask = np.asarray(mask, dtype=bool)
    if not np.any(mask):
        return None, None
    occupied = np.where(mask)
    sigma_vox = 0.5 * np.min(spacing) / np.asarray(spacing)
    halo = np.ceil(4.0 * sigma_vox).astype(int) + 2
    lower = np.maximum([int(axis.min()) for axis in occupied] - halo, 0)
    upper = np.minimum(np.array([int(axis.max()) + 1 for axis in occupied]) + halo, mask.shape)
    region = tuple(slice(int(lo), int(hi)) for lo, hi in zip(lower, upper))
    mask = mask[region]
    origin = np.asarray(origin) + lower * np.asarray(spacing)
    padded = np.pad(mask, 1, constant_values=False)
    phi = (distance_transform_edt(padded, sampling=spacing)
           - distance_transform_edt(~padded, sampling=spacing))
    if int(smoothing_iteration) > 0:
        phi = gaussian_filter(phi, 0.5 * np.min(spacing) / spacing, mode="nearest")
    grid = pv.ImageData(dimensions=padded.shape, spacing=spacing,
                        origin=origin - (1.0 if voxel_centered else 0.5) * spacing)
    grid.point_data["wss_lumen"] = phi.ravel(order="F")
    wall = grid.contour([0.0], scalars="wss_lumen")
    wall.clear_data()
    if int(smoothing_iteration) > 0:
        wall = wall.smooth_taubin(n_iter=int(smoothing_iteration), pass_band=0.1)
    return wall, _WssWallSupport(wall, spacing)


def _inside_wss_lumen(points, support_grid):
    if isinstance(support_grid, _WssWallSupport):
        return support_grid.contains(points)
    probe = pv.PolyData(points).sample(support_grid)
    return (np.asarray(probe["vtkValidPointMask"], dtype=bool)
            & (np.asarray(probe["wss_lumen"], dtype=float) > 0.5))


def _prepare_wss_probes(surf, distance, parabolic_fitting, support_grid, *, native_spacing=None):
    surf.compute_normals(point_normals=True, cell_normals=True, inplace=True,
                         consistent_normals=True, auto_orient_normals=(surf.n_open_edges == 0),
                         flip_normals=True)
    normals = np.asarray(surf.point_normals, dtype=float).copy()
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    flipped = np.zeros(surf.n_points, dtype=bool)
    if support_grid is not None:
        support_step = float(np.min(getattr(support_grid, "spacing", [distance])))
        local_step = 0.25 * min(distance, support_step)
        forward = _inside_wss_lumen(surf.points + local_step * normals, support_grid)
        backward = _inside_wss_lumen(surf.points - local_step * normals, support_grid)
        flipped = ~forward & backward
        normals[flipped] *= -1.0
    surf.point_data["Normals"] = normals
    valid = np.all(np.isfinite(normals), axis=1) & (np.linalg.norm(normals, axis=1) > 0.5)
    distances = np.full(surf.n_points, distance, dtype=float)
    if support_grid is None:
        return normals, flipped, valid, distances
    fractions = (0.25, 0.5, 1.0, 1.5, 2.0) if parabolic_fitting else (0.25, 0.5, 1.0)
    scales = (1.0,)
    if native_spacing is not None:
        pitch = np.linalg.norm(normals * native_spacing, axis=1)
        distances = np.clip(pitch, distance, 1.5 * distance)
        scales = (1.0, 0.75, 0.5)
    accepted = np.zeros(surf.n_points, dtype=bool)
    trial_distances = distances.copy()
    for scale in scales:
        remaining = np.flatnonzero(valid & ~accepted)
        if not len(remaining):
            break
        offsets = normals[remaining] * (scale * trial_distances[remaining, None])
        inside = np.ones(len(remaining), dtype=bool)
        for fraction in fractions:
            selected = np.flatnonzero(inside)
            inside[selected] = _inside_wss_lumen(
                surf.points[remaining[selected]] + fraction * offsets[selected], support_grid)
            if not inside.any():
                break
        hits = remaining[inside]
        if native_spacing is not None and scale < 1.0 and len(hits):
            check_offset = (1.2 * pitch[hits, None]) * normals[hits]
            hits = hits[_inside_wss_lumen(surf.points[hits] + check_offset, support_grid)]
        distances[hits] = scale * trial_distances[hits]
        accepted[hits] = True
    return normals, flipped, accepted, distances


def cal_wss_from_surf(surf, velocity, viscosity=4.0, inward_distance=0.6,
                      parabolic_fitting=True, no_slip_condition=True, support_grid=None,
                      *, _prepared_probes=None):
    distance = float(inward_distance)
    if not np.isfinite(distance) or distance <= 0:
        raise ValueError("WSS inward distance must be finite and positive (mm)")
    viscosity = float(viscosity)
    if not np.isfinite(viscosity) or viscosity < 0:
        raise ValueError("WSS viscosity must be finite and nonnegative (mPa s)")
    if not all(key in velocity.point_data for key in ("u", "v", "w")):
        velocity = velocity.cell_data_to_point_data(pass_cell_data=False)
    if _prepared_probes is None:
        _prepared_probes = _prepare_wss_probes(surf, distance, parabolic_fitting, support_grid)
    normals, flipped, valid_geometry, distances = _prepared_probes
    offset = distances[:, None] * normals
    pc0 = pv.PolyData(surf.points)
    if not no_slip_condition:
        pc0 = pc0.sample(velocity)
    pc1 = pv.PolyData(pc0.points + offset).sample(velocity)
    pc2 = (pv.PolyData(pc0.points + 2.0 * offset).sample(velocity)
           if parabolic_fitting else pc1)

    if no_slip_condition:
        tang0 = np.zeros((len(pc0.points), 3), dtype=float)
    else:
        _, tang0 = get_orthogonal_vectors(extract_vectors(pc0), normals)

    _, tang1 = get_orthogonal_vectors(extract_vectors(pc1), normals)
    _, tang2 = get_orthogonal_vectors(extract_vectors(pc2), normals)
    required = [pc1] + ([pc2] if parabolic_fitting else [])
    if not no_slip_condition:
        required.append(pc0)
    valid = valid_geometry.copy()
    for probe in required:
        valid &= np.asarray(probe["vtkValidPointMask"], dtype=bool)
        valid &= np.all(np.isfinite(extract_vectors(probe)), axis=1)
    vectors = calculate_gradient(tang0, tang1, tang2, distances,
                                 use_parabolic=parabolic_fitting) * viscosity
    vectors[~valid] = np.nan
    surf["wss_vectors"] = vectors
    surf["wss"] = get_vector_magnitude(vectors)
    surf["wss_valid"] = valid.astype(np.uint8)
    surf["wss_normal_flipped"] = flipped.astype(np.uint8)
    surf["wss_sample_distance_mm"] = np.where(valid, distances, np.nan)
    return surf


def _compute_wss_serial(mask4d, flow, spacing, origin=(0, 0, 0),
                        smoothing_iteration=200, viscosity=4.0,
                        inward_distance=None, parabolic_fitting=True,
                        no_slip_condition=True, _progress_path=None, flow_spacing=None):
    mask4d = _ensure_mask4d(mask4d)
    flow = np.asarray(flow)
    if flow.ndim != 5 or flow.shape[-1] != 3:
        raise ValueError(f"flow must be XYZTV, got {flow.shape}")
    if flow.shape[3] != mask4d.shape[3] or (flow_spacing is None and flow.shape[:3] != mask4d.shape[:3]):
        raise ValueError(f"flow shape {flow.shape[:4]} does not match mask {mask4d.shape}")

    spacing = np.asarray(spacing, dtype=float).reshape(3)
    field_spacing = spacing if flow_spacing is None else np.asarray(flow_spacing, dtype=float).reshape(3)
    if not np.all(np.isfinite(field_spacing)) or np.any(field_spacing <= 0):
        raise ValueError("flow_spacing must contain positive finite millimetres")
    auto_distance = inward_distance is None
    inward_distance = resolve_wss_inward_distance(field_spacing, inward_distance)
    field_offset = 0.5 if flow_spacing is None else 0.0
    origin = np.asarray(origin, dtype=float).reshape(3)
    wss_volume = np.zeros(flow.shape[:4], dtype=np.float32)
    mask_phase_lookup = _build_mask_phase_lookup(mask4d)
    surface_cache = {}
    probe_cache = {}
    surfs = []
    for showt in range(int(mask4d.shape[-1])):
        report_progress({"stage": "wss", "current": showt, "total": mask4d.shape[3],
                         "message": f"Computing WSS phase {showt + 1}/{mask4d.shape[3]}"})
        rep_t = int(mask_phase_lookup[showt])
        if rep_t not in surface_cache:
            wall, support = _prepare_wss_wall(
                mask4d[..., rep_t] > 0, spacing, origin, smoothing_iteration,
                voxel_centered=flow_spacing is not None)
            surface_cache[rep_t] = wall
            if wall is not None:
                probe_cache[rep_t] = _prepare_wss_probes(
                    wall, inward_distance, parabolic_fitting, support,
                    native_spacing=field_spacing if auto_distance else None)
        base_surface = surface_cache[rep_t]
        if base_surface is None:
            surfs.append(None)
            _mark_plane_process_progress(_progress_path)
            continue
        points = np.asarray(base_surface.points)
        halo_mm = np.max(probe_cache[rep_t][3], initial=inward_distance) * (2 if parabolic_fitting else 1)
        lower = np.maximum(np.floor((points.min(axis=0)-origin-halo_mm)/field_spacing-field_offset).astype(int)-2, 0)
        upper = np.minimum(np.ceil((points.max(axis=0)-origin+halo_mm)/field_spacing-field_offset).astype(int)+3, flow.shape[:3])
        region = tuple(slice(int(lo), int(hi)) for lo, hi in zip(lower, upper))
        flow_t = np.asarray(flow[region+(showt, slice(None))], dtype=float)
        velocity = pv.ImageData(dimensions=flow_t.shape[:3], spacing=field_spacing,
                                origin=origin + (lower + field_offset) * field_spacing)
        for component, name in enumerate(("u", "v", "w")):
            velocity.point_data[name] = (flow_t[..., component] / 100.0).ravel(order="F")
        surf = base_surface.copy(deep=True)
        surf = cal_wss_from_surf(surf, velocity, viscosity=viscosity,
                                 inward_distance=inward_distance,
                                  parabolic_fitting=parabolic_fitting,
                                  no_slip_condition=no_slip_condition,
                                 _prepared_probes=probe_cache[rep_t])
        surfs.append(surf)
        if surf.n_points > 0 and "wss" in surf.point_data:
            pts = np.asarray(surf.points, dtype=float)
            vals = np.asarray(surf.point_data["wss"], dtype=np.float32)
            vox = np.rint((pts - origin) / field_spacing - field_offset).astype(int)
            in_grid = np.all((vox >= 0) & (vox < np.asarray(flow.shape[:3])), axis=1)
            flat = np.ravel_multi_index(vox[in_grid].T, flow.shape[:3])
            vals = vals[in_grid]
            tgt = wss_volume[..., showt].reshape(-1)
            valid = np.isfinite(vals)
            tgt[flat[~valid]] = np.nan
            np.fmax.at(tgt, flat[valid], vals[valid])
        _mark_plane_process_progress(_progress_path)

    return {
        "wss_surfaces": surfs,
        "wss_volume": wss_volume,
    }


def _wss_phase_group(phases, mask, flow, spacing, origin, parameters, progress_path):
    with task_scope(_PlaneProcessToken(progress_path)):
        result = _compute_wss_serial(
            np.take(mask, phases, axis=3), np.take(flow, phases, axis=3),
            spacing, origin=origin, _progress_path=progress_path, **parameters)
    return phases, result


def compute_wss_metrics(mask4d, flow, spacing, origin=(0, 0, 0),
                        smoothing_iteration=200, viscosity=4.0,
                        inward_distance=None, parabolic_fitting=True,
                        no_slip_condition=True, max_workers=None, flow_spacing=None):
    mask = _ensure_mask4d(mask4d)
    field = np.asarray(flow)
    parameters = dict(smoothing_iteration=smoothing_iteration, viscosity=viscosity,
                      inward_distance=inward_distance, parabolic_fitting=parabolic_fitting,
                      no_slip_condition=no_slip_condition, flow_spacing=flow_spacing)
    if field.ndim != 5 or field.shape[-1] != 3 or field.shape[3] != mask.shape[3] or (flow_spacing is None and field.shape[:3] != mask.shape[:3]):
        return _compute_wss_serial(mask, field, spacing, origin=origin, **parameters)
    lookup = _build_mask_phase_lookup(mask)
    groups = {}
    for phase, representative in enumerate(lookup):
        groups.setdefault(int(representative), []).append(phase)
    if max_workers is None:
        max_workers = min(8, os.cpu_count() or 1) if mask.size >= 2_000_000 else 1
    workers = max(1, min(int(max_workers), len(groups)))
    worker_bytes = field[..., 0, :].nbytes*4 + mask[..., 0].nbytes*8 + 128*1024**2
    workers = bounded_workers(workers, worker_bytes)
    if workers == 1:
        return _compute_wss_serial(mask, field, spacing, origin=origin, **parameters)
    from joblib import delayed
    from joblib.externals.loky.process_executor import TerminatedWorkerError
    count = mask.shape[3]
    with tempfile.TemporaryDirectory(prefix="pingu_wss_") as directory:
        progress_path = os.path.join(directory, "progress.log")
        open(progress_path, "ab").close()
        def calculate():
            with metric_processes(workers, worker_bytes) as parallel:
                return parallel(
                    delayed(_wss_phase_group)(phases, mask, field, spacing, origin, parameters, progress_path)
                    for phases in groups.values())
        try:
            results = _wait_plane_processes(calculate, progress_path, count, report_progress, stage="wss")
        except TerminatedWorkerError:
            report_progress({"stage": "wss", "current": 0, "total": count,
                             "message": "A WSS worker exited. Retrying serially…"})
            return _compute_wss_serial(mask, field, spacing, origin=origin, **parameters)
    surfaces = [None] * count
    volume = np.zeros(field.shape[:4], dtype=np.float32)
    for phases, result in results:
        for offset, phase in enumerate(phases):
            surfaces[phase] = result["wss_surfaces"][offset]
            volume[..., phase] = result["wss_volume"][..., offset]
    return {"wss_surfaces": surfaces, "wss_volume": volume}
