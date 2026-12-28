from functools import lru_cache

from scipy.ndimage import map_coordinates
from vtkmodules.vtkFiltersCore import vtkAppendPolyData
import numpy as np
import pyvista as pv


def sampled_pathline(workspace, index, launch, mesh, phase):
    """Clip each cached trajectory at a native phase or a fractional video time."""
    if mesh is None or "PathlinePhase" not in mesh.point_data:
        return mesh
    p = workspace.streamline_params
    count = max(1, workspace.time_count())
    return pathline_display(mesh, ((phase - launch) % count) / count,
        style=p.pathline_display_style, trail_duration_ms=p.pathline_trail_duration_ms,
        rr_ms=workspace.rr, minimum_cm_s=p.pathline_display_min_speed_cm_s,
        color=pathline_fixed_color(workspace, index),
        direction_color=p.pathline_color_mode == "direction",
        lifetime_color=p.pathline_color_mode == "lifetime",
        seed_fraction=p.pathline_visible_seed_fraction, trail_length_mm=p.pathline_trail_length_mm,
        head_style=p.pathline_head_style, arrow_length_mm=p.pathline_arrow_length_mm)


def pathline_fixed_color(workspace, plane_index):
    if int(plane_index) in workspace.pathline_colors or workspace.streamline_params.pathline_color_mode not in {'velocity', 'age', 'lifetime', 'direction'}:
        return workspace.pathline_color_for_plane(plane_index)
    return None


@lru_cache(maxsize=1)
def _particle_sphere():
    return pv.Sphere(radius=.59, theta_resolution=8, phi_resolution=7)


def pathline_surface(mesh, scalar=None):
    """Expand only the current display frame. Keep the trajectory cache as polylines."""
    if 'PathlineTaper' not in mesh.point_data:
        return mesh
    values = np.asarray(mesh['PathlineTaper'])
    colors = 'PathlineRGBA' if 'PathlineRGBA' in mesh.point_data else scalar
    parts = []
    if mesh.n_lines:
        lines = pv.PolyData()
        lines.points = np.asarray(mesh.points, dtype=np.float32)
        lines.SetLines(mesh.GetLines())
        lines['RadiusMM'] = (.048 + .31 * values**1.4).astype(np.float32)
        if colors:
            lines.point_data[colors] = np.asarray(mesh.point_data[colors])
        tube = lines.tube(scalars='RadiusMM', absolute=True, n_sides=7, capping=True)
        if tube.n_cells:
            # Give both parts the same normal array name before appending.
            tube.GetPointData().GetNormals().SetName('Normals')
            parts.append(tube)
    if mesh.n_verts:
        ids = np.asarray(pv.wrap(mesh.GetVerts().GetConnectivityArray()))
        heads = pv.PolyData(np.ascontiguousarray(mesh.points[ids], dtype=np.float32))
        if colors:
            heads.point_data[colors] = np.asarray(mesh.point_data[colors])[ids]
            heads.set_active_scalars(colors)
        parts.append(heads.glyph(scale=False, orient=False, geom=_particle_sphere()))
    if not parts:
        return mesh
    if len(parts) == 1:
        surface = parts[0]
    else:
        append = vtkAppendPolyData()
        for part in parts:
            append.AddInputData(part)
        append.Update()
        surface = pv.wrap(append.GetOutput())
    if colors:
        surface.set_active_scalars(colors)
    return surface


def pathline_render_kwargs(mesh, *, point_size=3., line_width=1.):
    result = dict(render_points_as_spheres=True, point_size=max(1., float(point_size)),
                  render_lines_as_tubes=True, line_width=max(.25, float(line_width)), lighting=False)
    if 'PathlineTaper' in mesh.point_data:
        result = dict(lighting=True, ambient=.56, diffuse=.55, specular=.5, specular_power=18)
    if 'PathlineRGBA' in mesh.point_data:
        result.update(scalars='PathlineRGBA', rgba=True, clim=(0, 255), show_scalar_bar=False)
    return result


def pathline_color_style(workspace, plane_index):
    params = workspace.streamline_params
    mode = params.pathline_color_mode
    result = {"color": workspace.pathline_color_for_plane(plane_index),
              "scalars": None, "show_scalar_bar": False}
    if int(plane_index) in workspace.pathline_colors or mode not in {"velocity", "age", "lifetime"}:
        return result
    if mode == "lifetime":
        clim, scalar, title = (0., max(float(workspace.rr), 1.)), "TrackedLifetime_ms", "Tracked duration (ms)"
    elif mode == "age":
        clim, scalar, title = (0., max(float(workspace.rr), 1e-6)), "ParticleAge_ms", "Particle age (ms)"
    else:
        from pingu.algorithms.flow.streamlines import automatic_streamline_clim
        mask = workspace.segmask_binary if params.pathline_seed_region == "segmentation" else None
        key = (id(workspace.flow_raw), id(mask), params.pathline_seed_region)
        cache = getattr(workspace, "_pathline_velocity_limits", {})
        if key not in cache:
            cache = {key: automatic_streamline_clim(workspace.flow_raw, mask)}
            workspace._pathline_velocity_limits = cache
        clim = workspace.render_settings.get("streamline_clim") or cache[key]
        scalar, title = "Velocity", "Velocity (m/s)"
    cmaps = workspace.render_settings.get('pathline_cmaps', {})
    plane = workspace.planes[plane_index] if 0 <= plane_index < len(workspace.planes) else None
    result.update(scalars=scalar, cmap=cmaps.get(getattr(plane, 'plane_id', ''), 'turbo'), clim=clim, show_scalar_bar=True,
                  scalar_bar_title=title, scalar_bar_cfg=dict(workspace.render_settings.get("streamline_bar_cfg", {})))
    return result


def _point_subset(mesh, indices):
    if not len(indices):
        return pv.PolyData()
    result = pv.PolyData(np.asarray(mesh.points)[indices])
    for name, values in mesh.point_data.items():
        result.point_data[name] = np.asarray(values)[indices]
    for name, values in mesh.field_data.items():
        result.field_data[name] = np.asarray(values)
    result._flow_display_source = mesh
    return result


def clip_flow_lines(mesh, minimum_cm_s=0., *, phase_min=None, phase_max=None, max_trail_length_mm=None):
    minimum = float(minimum_cm_s)
    if not np.isfinite(minimum) or minimum < 0:
        raise ValueError("Minimum display speed must be finite and nonnegative")
    if mesh is None or mesh.n_points == 0:
        return mesh
    tests = []
    if minimum > 0 and "Velocity" in mesh.point_data:
        tests.append((np.asarray(mesh["Velocity"], float), 1., minimum / 100.))
    if "PathlinePhase" in mesh.point_data:
        values = np.asarray(mesh["PathlinePhase"], float)
        if phase_min is not None:
            tests.append((values, 1., float(phase_min)))
        if phase_max is not None:
            tests.append((values, -1., -float(phase_max)))
    if max_trail_length_mm is not None and float(max_trail_length_mm) > 0:
        distance = np.zeros(mesh.n_points, float)
        packed = np.asarray(mesh.lines, np.int64)
        mesh_points = np.asarray(mesh.points)
        cursor = 0
        while cursor < len(packed):
            count = int(packed[cursor]); ids = packed[cursor+1:cursor+count+1]
            cursor += count+1
            if count >= 2:
                steps = np.linalg.norm(np.diff(mesh_points[ids], axis=0), axis=1)
                distance[ids] = np.r_[np.cumsum(steps[::-1])[::-1], 0.]
        tests.append((distance, -1., -float(max_trail_length_mm)))
    if not tests:
        return mesh
    point_keep = np.ones(mesh.n_points, bool)
    for values, sign, boundary in tests:
        point_keep &= np.isfinite(values) & (values * sign >= boundary - 1e-12)
    if np.all(point_keep):
        return mesh
    points = np.asarray(mesh.points, float)
    if not mesh.n_lines:
        return _point_subset(mesh, np.flatnonzero(point_keep))
    cells = mesh.GetLines()
    offsets = np.asarray(pv.convert_array(cells.GetOffsetsArray()))
    connectivity = np.asarray(pv.convert_array(cells.GetConnectivityArray()))
    lengths = np.diff(offsets)
    line_offsets = offsets[:-1][lengths >= 2]
    if not line_offsets.size:
        return _point_subset(mesh, np.flatnonzero(point_keep))
    segment_mask = np.ones(connectivity.size, dtype=bool)
    segment_mask[offsets[1:][lengths > 0] - 1] = False
    if phase_min is not None and phase_max is not None and "PathlinePhase" in mesh.point_data:
        clock = np.asarray(mesh["PathlinePhase"], dtype=float)[connectivity]
        segment_mask[:-1] &= (clock[:-1] >= phase_min) | (clock[1:] >= phase_min)
        segment_mask[:-1] &= (clock[:-1] <= phase_max) | (clock[1:] <= phase_max)
    segment_indices = np.flatnonzero(segment_mask)
    starts = connectivity[segment_indices]
    ends = connectivity[segment_indices + 1]
    lo, hi = np.zeros(len(starts)), np.ones(len(starts))
    keep = np.all(np.isfinite(points[starts]), axis=1) & np.all(np.isfinite(points[ends]), axis=1)
    for values, sign, boundary in tests:
        first, second = values[starts]*sign, values[ends]*sign
        finite = np.isfinite(first) & np.isfinite(second)
        keep &= finite & ((first >= boundary) | (second >= boundary))
        delta = second - first
        fraction = np.divide(boundary-first, delta, out=np.zeros_like(delta), where=finite & (delta != 0))
        lo = np.maximum(lo, np.where(first < boundary, fraction, 0.))
        hi = np.minimum(hi, np.where(second < boundary, fraction, 1.))
    keep &= hi - lo > 1e-12
    selected = np.flatnonzero(keep)
    if not len(selected):
        return _point_subset(mesh, np.flatnonzero(point_keep))
    split = np.diff(segment_indices[selected]) != 1
    split |= (hi[selected[:-1]] < 1.) | (lo[selected[1:]] > 0.)
    group_ends = np.r_[np.flatnonzero(split), len(selected) - 1]
    lengths = np.diff(np.r_[-1, group_ends]) + 1
    group_offsets = np.r_[0, np.cumsum(lengths)]
    terminal_points = group_offsets[1:] - 1
    starts_group = np.r_[True, split]
    segment_points = np.arange(len(selected)) + np.cumsum(starts_group) - 1
    segments = np.empty(group_offsets[-1], dtype=np.intp)
    weights = np.empty(group_offsets[-1])
    segments[segment_points] = selected
    weights[segment_points] = lo[selected]
    segments[terminal_points] = selected[group_ends]
    weights[terminal_points] = hi[selected[group_ends]]
    left, right = starts[segments], ends[segments]
    lines = pv.CellArray.from_arrays(group_offsets, np.arange(len(segments)))
    result = pv.PolyData(points[left] + weights[:, None]*(points[right]-points[left]), lines=lines)
    for name, values in mesh.point_data.items():
        values = np.asarray(values)
        if np.issubdtype(values.dtype, np.floating):
            fraction = weights.reshape((-1,) + (1,)*(values.ndim-1))
            result.point_data[name] = values[left] + fraction*(values[right]-values[left])
        else:
            result.point_data[name] = values[np.where(weights < .5, left, right)]
    used = np.zeros(mesh.n_points, bool)
    used[starts[selected[lo[selected] <= 1e-12]]] = True
    used[ends[selected[hi[selected] >= 1.-1e-12]]] = True
    isolated = np.flatnonzero(point_keep & ~used)
    if len(isolated):
        offset = result.n_points
        arrays = {name: np.asarray(values) for name, values in result.point_data.items()}
        result.points = np.vstack((result.points, points[isolated]))
        for name, values in mesh.point_data.items():
            result.point_data[name] = np.concatenate((arrays[name], np.asarray(values)[isolated]))
        result.verts = np.column_stack((np.ones(len(isolated), np.int64),
                                       np.arange(offset, offset+len(isolated)))).reshape(-1)
    for name, values in mesh.field_data.items():
        result.field_data[name] = np.asarray(values)
    if mesh.active_scalars_name in result.point_data:
        result.set_active_scalars(mesh.active_scalars_name)
    if mesh.active_vectors_name in result.point_data:
        result.set_active_vectors(mesh.active_vectors_name)
    result._flow_display_source = mesh
    return result


def _pathline_seed_subset(mesh, fraction):
    fraction = float(fraction)
    if not np.isfinite(fraction) or not 0 < fraction <= 1:
        raise ValueError('Visible seed fraction must be greater than 0 and at most 1')
    if fraction >= 1 or 'SeedId' not in mesh.point_data:
        return mesh
    cached = getattr(mesh, '_flow_seed_subset', None)
    if cached is not None and cached[0] == fraction:
        return cached[1]
    seeds = np.asarray(mesh['SeedId'])
    sites = np.unique(seeds)
    count = max(1, int(np.ceil(len(sites)*fraction)))
    chosen = np.random.default_rng(0).choice(sites, min(count, len(sites)), replace=False)
    keep = np.isin(seeds, chosen)
    ids = np.flatnonzero(keep)
    remap = np.full(mesh.n_points, -1, np.int64); remap[ids] = np.arange(len(ids))
    lines = mesh.GetLines()
    offsets = np.asarray(pv.convert_array(lines.GetOffsetsArray()))
    connectivity = np.asarray(pv.convert_array(lines.GetConnectivityArray()))
    lengths = np.diff(offsets)
    retain = lengths > 0
    retain[retain] = keep[connectivity[offsets[:-1][retain]]]
    selected_offsets = np.r_[0, np.cumsum(lengths[retain], dtype=np.int64)]
    selected_points = remap[connectivity[np.repeat(retain, lengths)]]
    cells = pv.CellArray.from_arrays(selected_offsets, selected_points)
    result = pv.PolyData(np.asarray(mesh.points)[ids], lines=cells)
    for name, values in mesh.point_data.items():
        result.point_data[name] = np.asarray(values)[ids]
    for name, values in mesh.field_data.items():
        result.field_data[name] = np.asarray(values).copy()
    mesh._flow_seed_subset = (fraction, result)
    return result


@lru_cache(maxsize=1)
def _particle_arrow():
    return pv.Arrow(start=(-1., 0., 0.), direction=(1., 0., 0.), tip_length=.4,
                    tip_radius=.14, shaft_radius=.025, tip_resolution=6, shaft_resolution=6)


def _arrow_particle_heads(mesh, heads, length_mm):
    vectors = mesh.point_data.get('VelocityVector_m_s')
    if vectors is None:
        return mesh
    vectors = np.asarray(vectors)
    moving = np.all(np.isfinite(vectors[heads]), axis=1) & (np.linalg.norm(vectors[heads], axis=1) > 1e-9)
    if not np.any(moving):
        return mesh
    points = _point_subset(mesh, heads[moving])
    arrows = points.glyph(orient='VelocityVector_m_s', scale=False,
                          factor=max(.01, float(length_mm)), geom=_particle_arrow())
    base = mesh.copy(deep=False)
    stationary = heads[~moving]
    base.verts = np.column_stack((np.ones(len(stationary), np.int64), stationary)).reshape(-1)
    append = vtkAppendPolyData()
    if base.n_cells:
        append.AddInputData(base)
    append.AddInputData(arrows)
    append.Update()
    result = pv.wrap(append.GetOutput()).copy(deep=False)
    for name, values in mesh.field_data.items():
        result.field_data[name] = np.asarray(values)
    if mesh.active_scalars_name in result.point_data:
        result.set_active_scalars(mesh.active_scalars_name)
    result._flow_display_source = (mesh, arrows)
    return result


def _with_tracked_lifetime(mesh, rr_ms):
    cached = getattr(mesh, "_tracked_duration_cache", None)
    if cached is not None and cached[0] == rr_ms:
        return cached[1]
    lines = mesh.GetLines()
    offsets = np.asarray(pv.wrap(lines.GetOffsetsArray()))
    ids = np.asarray(pv.wrap(lines.GetConnectivityArray()))
    if not len(ids):
        return mesh
    times = mesh.point_data.get("ParticleAge_ms")
    if times is None:
        times = np.asarray(mesh["PathlinePhase"]) * rr_ms
    times = np.asarray(times)[ids]
    spans = np.maximum.reduceat(times, offsets[:-1]) - np.minimum.reduceat(times, offsets[:-1])
    duration = np.full(mesh.n_points, np.nan, dtype=np.float32)
    duration[ids] = np.repeat(spans, np.diff(offsets))
    result = mesh.copy(deep=False)
    result.point_data["TrackedLifetime_ms"] = duration
    mesh._tracked_duration_cache = rr_ms, result
    return result


def pathline_display(mesh, phase, *, style="history", trail_duration_ms=100., rr_ms=1000., minimum_cm_s=0., color=None,
                     seed_fraction=1., trail_length_mm=0., head_style='dot', arrow_length_mm=3., direction_color=False, lifetime_color=False):
    if mesh is None or "PathlinePhase" not in mesh.point_data:
        return clip_flow_lines(mesh, minimum_cm_s)
    mesh = _pathline_seed_subset(mesh, seed_fraction)
    if lifetime_color:
        mesh = _with_tracked_lifetime(mesh, rr_ms)
    target = float(np.clip(phase, 0., 1.))
    lower = None
    if style == "trails":
        lower = target - max(float(trail_duration_ms), 0.) / max(float(rr_ms), 1e-6)
        if not bool(np.asarray(mesh.field_data.get('PeriodicRelease', [False])).reshape(-1)[0]):
            lower = max(0., lower)
    elif style == 'history' and bool(np.asarray(mesh.field_data.get('PeriodicRelease', [False])).reshape(-1)[0]):
        lower = 0.
    visible = clip_flow_lines(mesh, minimum_cm_s, phase_min=lower, phase_max=target)
    if visible is not None and visible.n_points and style == 'trails' and float(trail_length_mm) > 0:
        visible = clip_flow_lines(visible, max_trail_length_mm=trail_length_mm)
    if visible is None or not visible.n_points:
        return visible
    visible = visible.copy(deep=False)
    phases = np.asarray(visible["PathlinePhase"], float)
    heads = np.flatnonzero(np.isclose(phases, target, atol=1e-7, rtol=0))
    if bool(np.asarray(mesh.field_data.get('PeriodicRelease', [False])).reshape(-1)[0]) and 'ParticleAge_ms' in visible.point_data:
        heads = heads[np.asarray(visible['ParticleAge_ms'])[heads] < float(rr_ms)-max(1e-3, float(rr_ms)*1e-6)]
    if style == "particles":
        if not len(heads):
            return None
        visible = _point_subset(visible, heads)
    elif style == "trails":
        visible.verts = np.column_stack((np.ones(len(heads), np.int64), heads)).reshape(-1)
    elif style != "history":
        raise ValueError(f"Unknown pathline display style: {style}")
    if 'ParticleAge_ms' not in visible.point_data:
        visible.point_data["ParticleAge_ms"] = np.asarray(visible["PathlinePhase"], float) * float(rr_ms)
    use_direction = direction_color and color is None and 'VelocityVector_m_s' in visible.point_data
    if head_style not in {'dot', 'arrow', 'sphere'}:
        raise ValueError(f'Unknown particle head style: {head_style}')
    colored = use_direction or (color is not None and style in {'particles', 'trails'})
    tapered = head_style == 'sphere' and style in {'particles', 'trails'}
    if colored or tapered:
        fade = np.ones(visible.n_points)
        if style == 'trails':
            elapsed = (target - np.asarray(visible['PathlinePhase'], float)) * float(rr_ms)
            fade = np.clip(1. - elapsed / max(float(trail_duration_ms), 1e-6), 0., 1.)
    if tapered:
        visible.point_data['PathlineTaper'] = fade.astype(np.float32)
    if colored:
        rgba = np.empty((visible.n_points, 4), np.uint8)
        if use_direction:
            direction = np.abs(np.nan_to_num(np.asarray(visible['VelocityVector_m_s'], dtype=float)))
            direction /= np.maximum(direction.max(axis=1, keepdims=True), 1e-12)
            rgba[:, :3] = np.rint(255 * direction).astype(np.uint8)
        else:
            rgba[:, :3] = pv.Color(color).int_rgb
        rgba[:, 3] = np.rint(255*fade).astype(np.uint8)
        visible.point_data['PathlineRGBA'] = rgba
        visible.set_active_scalars('PathlineRGBA')
    if head_style == 'arrow' and style in {'particles', 'trails'}:
        current = np.flatnonzero(np.isclose(np.asarray(visible['PathlinePhase']), target, atol=1e-7, rtol=0))
        if bool(np.asarray(mesh.field_data.get('PeriodicRelease', [False])).reshape(-1)[0]):
            current = current[np.asarray(visible['ParticleAge_ms'])[current] < float(rr_ms)-max(1e-3, float(rr_ms)*1e-6)]
        visible = _arrow_particle_heads(visible, current, arrow_length_mm)
    visible._flow_display_source = mesh
    return visible


def limit_polyline_length(points, maximum):
    points = np.asarray(points, dtype=float)
    if maximum <= 0 or len(points) < 2:
        return points
    distance = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    if distance[-1] <= maximum:
        return points
    index = min(int(np.searchsorted(distance, maximum, side="right")), len(points) - 1)
    fraction = (maximum - distance[index - 1]) / max(distance[index] - distance[index - 1], 1e-12)
    return np.vstack((points[:index], points[index - 1] + fraction * (points[index] - points[index - 1])))


def trace_planar_streamlines(vectors, spacing, *, mask=None, offset=(0.0, 0.0),
                             density=1.0, terminal_speed=1.0, max_steps=400):
    field = np.asarray(vectors, dtype=float)
    spacing = np.asarray(spacing, dtype=float).reshape(2)
    if field.ndim != 3 or field.shape[-1] != 2:
        raise ValueError("planar vectors must have shape (horizontal, vertical, 2)")
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("planar spacing must be positive and finite")
    support = np.all(np.isfinite(field), axis=-1)
    if mask is not None:
        support &= np.asarray(mask, dtype=bool)
    threshold = max(float(terminal_speed), 1e-8)
    support &= np.linalg.norm(field, axis=-1) >= threshold
    occupied = np.argwhere(support)
    if not len(occupied) or min(field.shape[:2]) < 2:
        return []
    field = np.where(support[..., None], field, 0.0)
    support_bytes = support.astype(np.uint8)
    density = float(np.clip(density, 0.25, 3.0))
    seed_step = 4.0 * float(np.min(spacing)) / density
    bins = np.floor(occupied * spacing / seed_step).astype(int)
    _, picks = np.unique(bins, axis=0, return_index=True)
    picks = picks[np.linspace(0, len(picks) - 1, min(len(picks), 512), dtype=int)]
    seeds = occupied[picks].astype(float) * spacing
    step = 0.45 * float(np.min(spacing))
    limit = max(1, min(int(max_steps), 800))

    def direction(points):
        coords = (points / spacing).T
        sampled = np.column_stack([
            map_coordinates(field[..., component], coords, order=1, mode="constant", cval=0.0)
            for component in range(2)
        ])
        speed = np.linalg.norm(sampled, axis=1)
        inside = map_coordinates(support_bytes, coords, order=0, mode="constant", cval=0)
        valid = (inside > 0) & np.isfinite(speed) & (speed >= threshold)
        return sampled / np.maximum(speed[:, None], 1e-12), valid

    def integrate(sign):
        points = seeds.copy()
        alive = np.ones(len(seeds), dtype=bool)
        history = [points.copy()]
        for index in range(limit):
            active = np.flatnonzero(alive)
            selected = points[active]
            unit, valid = direction(selected)
            midpoint = selected + sign * 0.5 * step * unit
            middle_unit, middle_valid = direction(midpoint)
            following = selected + sign * step * middle_unit
            _, end_valid = direction(following)
            survived = valid & middle_valid & end_valid
            if index > 8:
                survived &= np.linalg.norm(following - seeds[active], axis=1) > 0.75 * step
            alive[active] = survived
            if not np.any(alive):
                break
            points[active[survived]] = following[survived]
            history.append(np.where(alive[:, None], points, np.nan))
        return np.asarray(history)

    backward, forward = integrate(-1.0), integrate(1.0)
    used = set()
    curves = []
    for index, seed in enumerate(seeds):
        seed_bin = tuple(np.floor(seed / seed_step).astype(int))
        if seed_bin in used:
            continue
        before, after = backward[:, index], forward[1:, index]
        before = before[np.all(np.isfinite(before), axis=1)][::-1]
        after = after[np.all(np.isfinite(after), axis=1)]
        curve = np.vstack((before, after))
        if len(curve) < 3:
            continue
        used.update(map(tuple, np.floor(curve / seed_step).astype(int)))
        curves.append(curve + np.asarray(offset, dtype=float))
    return curves


def project_streamline_slab(mesh, center, horizontal, vertical, thickness, *, return_vectors=False, fraction=1.0):
    empty = ([], []) if return_vectors else []
    if mesh is None or not mesh.n_points:
        return empty
    horizontal = np.asarray(horizontal, dtype=float).reshape(3)
    vertical = np.asarray(vertical, dtype=float).reshape(3)
    normal = np.cross(horizontal, vertical)
    normal /= max(float(np.linalg.norm(normal)), 1e-12)
    points = np.asarray(mesh.points, dtype=float) - np.asarray(center, dtype=float).reshape(3)
    packed = np.asarray(mesh.lines, dtype=int)
    starts, ends, breaks = [], [], []
    cursor = 0
    line_index = 0
    fraction = float(np.clip(fraction, 0.0, 1.0))
    while cursor < len(packed):
        count = int(packed[cursor])
        indices = packed[cursor + 1:cursor + count + 1]
        keep_line = ((line_index * 2654435761) % 4294967296) / 4294967296.0 < fraction
        if count >= 2 and keep_line:
            starts.extend(indices[:-1])
            ends.extend(indices[1:])
            breaks.extend([True] + [False] * (count - 2))
        cursor += count + 1
        line_index += 1
    if not starts:
        return empty
    a, b = points[starts], points[ends]
    da, db = a @ normal, b @ normal
    delta = db - da
    half = max(float(thickness), 1e-6) / 2.0
    parallel = np.abs(delta) < 1e-12
    safe_delta = np.where(parallel, 1.0, delta)
    first, second = (-half - da) / safe_delta, (half - da) / safe_delta
    lo = np.where(parallel, 0.0, np.maximum(0.0, np.minimum(first, second)))
    hi = np.where(parallel, 1.0, np.minimum(1.0, np.maximum(first, second)))
    keep = (hi >= lo) & (~parallel | (np.abs(da) <= half))
    keep &= np.all(np.isfinite(a), axis=1) & np.all(np.isfinite(b), axis=1)
    basis = np.column_stack((horizontal, vertical))
    p = (a + lo[:, None] * (b - a)) @ basis
    q = (a + hi[:, None] * (b - a)) @ basis
    keep &= np.linalg.norm(q - p, axis=1) > 1e-8
    selected = np.flatnonzero(keep)
    if not len(selected):
        return empty
    p, q = p[selected], q[selected]
    split = np.asarray(breaks, dtype=bool)[selected[1:]]
    split |= np.diff(selected) != 1
    split |= np.linalg.norm(p[1:] - q[:-1], axis=1) > 1e-7
    groups = np.split(np.arange(len(selected)), np.flatnonzero(split) + 1)
    velocity = mesh.point_data.get("vector")
    alignment = None
    if velocity is not None and np.asarray(velocity).shape == (len(points), 3):
        velocity = np.asarray(velocity, dtype=float)
        alignment = np.einsum("ij,ij->i", b - a, velocity[starts] + velocity[ends])
    curves, curve_vectors = [], []
    if alignment is not None:
        velocity_a, velocity_b = velocity[starts], velocity[ends]
        vp = (velocity_a + lo[:, None] * (velocity_b - velocity_a))[selected]
        vq = (velocity_a + hi[:, None] * (velocity_b - velocity_a))[selected]
    for group in groups:
        curve = np.vstack((p[group], q[group[-1]]))
        vectors = np.vstack((vp[group], vq[group[-1]])) if alignment is not None else np.zeros((len(curve), 3))
        if alignment is not None and np.nanmean(alignment[selected[group]]) < 0.0:
            curve = curve[::-1].copy()
            vectors = vectors[::-1].copy()
        curves.append(curve)
        curve_vectors.append(vectors)
    return (curves, curve_vectors) if return_vectors else curves
