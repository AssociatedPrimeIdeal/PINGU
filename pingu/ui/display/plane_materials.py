from collections import OrderedDict

import numpy as np
import pyvista as pv
from scipy.ndimage import gaussian_filter1d, label, map_coordinates
from matplotlib import colormaps

from pingu.algorithms.geometry import _extract_surface


def _paint(mesh, rgb, alpha):
    colors = np.empty((mesh.n_points, 4), dtype=np.uint8)
    colors[:, :3] = rgb
    colors[:, 3] = alpha
    mesh.point_data["PlaneRGBA"] = colors
    return mesh


def _compact_disc(center, rim, color, selected):
    count = len(rim)
    points = np.vstack([center, center + .66 * (rim - center), center + .89 * (rim - center), rim])
    k = np.arange(1, count + 1)
    following = np.roll(k, -1)
    fan = np.column_stack((np.full(count, 3), np.zeros(count, dtype=int), k, following))
    faces = [fan.ravel()]
    for start in (0, count):
        a, b = start + k, start + following
        faces.append(np.column_stack((np.full(count, 4), a, b, b + count, a + count)).ravel())
    mesh = pv.PolyData(points, np.concatenate(faces))
    inner, outer = (.54, .93) if selected else (.17, .40)
    alpha = np.repeat([inner, (inner + outer) * .5, outer], [count + 1, count, count])
    return _paint(mesh, pv.Color(color or "#ffba57").int_rgb, np.rint(alpha * 255))


def _mask_vote(binary, labels, target, coords):
    shape = binary.shape[:3]
    inside = np.all((coords >= -.5) & (coords < np.asarray(shape) - .5), axis=-1)
    block = np.zeros(inside.shape, dtype=bool)
    if not inside.any():
        return block
    indices = np.floor(coords[inside] + .5).astype(np.intp).T
    flat, inverse = np.unique(np.ravel_multi_index(tuple(indices), shape), return_inverse=True)
    occupied = np.empty(len(flat), dtype=bool)
    for start in range(0, len(flat), 8192):
        rows = slice(start, start + 8192)
        xyz = np.unravel_index(flat[rows], shape)
        samples = (binary[xyz].reshape(len(flat[rows]), -1) > 0)
        if target > 0 and labels is not None:
            samples = samples & (labels[xyz].reshape(len(flat[rows]), -1) == target)
        occupied[rows] = 2 * np.count_nonzero(samples, axis=1) >= samples.shape[1]
    block[inside] = occupied[inverse]
    return block


def _compact_diameter(binary, labels, target, center, normal, spacing):
    length = np.linalg.norm(normal)
    if (not np.isfinite(length) or length < 1e-12 or not np.isfinite(center).all()
            or not np.isfinite(spacing).all() or np.any(spacing <= 0)):
        return None
    direction = normal / length
    u = np.cross(direction, [0, 0, 1] if abs(direction[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(direction, u)
    step = .5
    for half_width in (40., 80., 160.):
        positions = np.arange(-half_width, half_width + .01, step)
        offsets = positions[:, None, None] * u + positions[None, :, None] * v
        block = _mask_vote(binary, labels, target, (center + offsets) / spacing)
        components, count = label(block, np.ones((3, 3)))
        if not count:
            return None
        ii, jj = np.nonzero(components)
        distances = np.hypot(positions[ii], positions[jj])
        nearest = distances.argmin()
        if distances[nearest] > np.linalg.norm(spacing):
            return None
        ids = components[ii, jj]
        chosen = ids == ids[nearest]
        if max(abs(positions[ii[chosen]]).max(), abs(positions[jj[chosen]]).max()) < half_width:
            radius = distances[chosen].max() + step * np.sqrt(.5)
            padding = np.clip(.27 * radius, 1.75, 3.7)
            return float(.94 * 2 * (radius + padding))
    return None


class CompactPlaneSizing:

    def __init__(self):
        self._cache = OrderedDict()

    def clear(self):
        self._cache.clear()

    def diameter(self, ws, plane, fallback_mm):
        from pingu.core.plane_state import has_manual_contour, requires_manual_contour

        if requires_manual_contour(plane) or has_manual_contour(plane) or plane.roi_edit_operations:
            return fallback_mm
        binary, labels = ws.segmask_binary, ws.segmask_labels
        spacing = ws.resolution
        if binary is None:
            if ws.segmask_raw is not None:
                binary = labels = ws.segmask_raw
            else:
                binary, labels = ws.segmentation_analysis_binary, ws.segmentation_analysis_labels
                spacing = ws.segmentation_spacing
        if binary is None or binary.ndim not in (3, 4) or not binary.size:
            return fallback_mm
        if labels is not None and (labels.ndim not in (3, 4) or labels.shape[:3] != binary.shape[:3]
                or not labels.size or (labels.ndim == binary.ndim == 4 and
                min(labels.shape[3], binary.shape[3]) > 1 and labels.shape[3] != binary.shape[3])):
            return fallback_mm
        target = int(plane.segmentation_label or 0)
        spacing = np.asarray(spacing, dtype=float)
        center = np.asarray(plane.center, dtype=float)
        normal = np.asarray(plane.normal, dtype=float)
        if any(x.shape != (3,) for x in (spacing, center, normal)):
            return fallback_mm
        if ws.segmentation_analysis_binary is None:
            center = center - .5 * spacing
        key = (id(ws), id(binary), id(labels), ws.segmentation.revision, ws.analysis_revision,
               plane.plane_id, plane.geometry_revision, plane.roi_revision, target,
               tuple(spacing), tuple(center), tuple(normal))
        if key not in self._cache:
            self._cache[key] = _compact_diameter(binary, labels, target, center, normal, spacing)
            if len(self._cache) > 512:
                self._cache.popitem(last=False)
        self._cache.move_to_end(key)
        size = self._cache[key]
        return fallback_mm if size is None else size


def material_overlay(material, selection):
    if selection == "material":
        return {"glass": "outline", "magnitude": 3, "speed": 5}[material]
    return selection


def _smooth_lumen_surface(lumen, sigma_mm):
    if sigma_mm <= 0:
        return lumen
    edges = lumen.extract_feature_edges(boundary_edges=True, feature_edges=False,
                                        manifold_edges=False, non_manifold_edges=False)
    if not edges.n_lines:
        return lumen
    loops = edges.strip(join=True, max_length=max(1000, edges.n_lines))
    rings = []
    for cell in loops.cell:
        ids = cell.point_ids
        if len(ids) < 4 or ids[0] != ids[-1]:
            return lumen
        points = np.asarray(loops.points[ids], dtype=float)
        distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        length = distance[-1]
        if length <= 1e-6:
            return lumen
        count = int(np.clip(np.ceil(length / max(.15, sigma_mm / 3)), 24, 1024))
        arc = np.linspace(0., length, count, endpoint=False)
        samples = np.column_stack([np.interp(arc, distance, axis) for axis in points.T])
        center = samples.mean(axis=0)
        smooth = gaussian_filter1d(samples - center, min(sigma_mm / length, .045) * count,
                                   axis=0, mode="wrap")
        original = points[:-1] - center
        source_area = np.linalg.norm(np.cross(original, np.roll(original, -1, axis=0)).sum(axis=0))
        area = np.linalg.norm(np.cross(smooth, np.roll(smooth, -1, axis=0)).sum(axis=0))
        if min(source_area, area) <= 1e-8:
            return lumen
        rings.append(pv.lines_from_points(center + smooth * np.sqrt(source_area / area), close=True))
    if not rings:
        return lumen
    boundary = rings[0] if len(rings) == 1 else pv.merge(rings, merge_points=False)
    filled = boundary.triangulate_contours()
    if not filled.n_faces or not np.isclose(filled.area, lumen.area, rtol=.005, atol=1e-6):
        return lumen
    return filled


def _sample_overlay(lumen, frame, ws, content):
    volume, _title, style = frame
    if volume is None:
        return None
    image = lumen.subdivide_adaptive(max_edge_len=max(0.25, 0.65 * min(ws.resolution)),
                                     max_n_passes=6, max_n_tris=70000)
    points = np.asarray(image.points)
    coords = ((points - np.asarray(ws.origin)) / np.asarray(ws.resolution)).T
    order = 0 if content in (22, 23, 24, 25) else 1
    values = map_coordinates(volume, coords, order=order, mode="constant",
                             cval=np.nan, output=np.float32)
    finite = np.isfinite(values)
    if not finite.any():
        return None
    limits = style.get("clim")
    if limits is None or not np.isfinite(limits).all():
        limits = np.percentile(values[finite], [2, 98])
    lo, hi = limits
    scaled = np.clip((np.where(finite, values, lo) - lo) / max(hi - lo, 1e-8), 0, 1)
    cmap = style.get("cmap", "gray")
    palette = colormaps[cmap] if cmap in colormaps else colormaps["gray"]
    rgb = np.uint8(255 * palette(scaled)[:, :3])
    return _paint(image, rgb, np.uint8(finite) * 240)


def plane_material(ws, plane, outline, material, region, rim_color=None, *, scalar_frame=None,
                   display_scale=1.0, compact=False, selected=False):
    cfg = ws.render_settings.get("plane_render_cfg", {})
    show_inner = cfg.get("show_inner_contour", False)
    selection = cfg.get("inner_content", "material")
    content = material_overlay(material, selection)
    center = np.asarray(plane.center) + np.asarray(ws.origin)
    normal = np.asarray(plane.normal, dtype=float)
    normal = normal / max(np.linalg.norm(normal), 1e-12)
    base_rim = np.asarray(outline.points, dtype=float)
    rim = base_rim if display_scale == 1.0 else center + (base_rim - center) * display_scale
    lumen = None
    if region is not None and region.n_cells:
        lumen = _extract_surface(region).triangulate().clean()
        if lumen.n_faces:
            measured_points = np.asarray(lumen.points)
            if show_inner:
                smoothing = ws.render_settings.get("viewer_display", {}).get("contours", {}).get("smoothing", .8)
                lumen = _smooth_lumen_surface(lumen, smoothing * min(ws.resolution))
            r = base_rim - center
            inward = np.cross(normal, np.roll(r, -1, axis=0) - r)
            limits = np.einsum("ij,ij->i", r, inward)
            if cfg.get("fit_lumen", False) and np.all(abs(limits) > 1e-8):
                scale = max(1., 1.12 * np.max(((measured_points - center) @ inward.T) / limits))
                rim = center + r * (scale * display_scale)
            else:
                for vertex, axis in zip(rim, inward):
                    axis = axis * np.sign(np.dot(center-vertex, axis))
                    if lumen.n_points and np.any((lumen.points-vertex) @ axis < -1e-7):
                        lumen = lumen.clip(normal=axis, origin=vertex, invert=False)
                if not lumen.n_faces:
                    lumen = None
        else:
            lumen = None
    if compact:
        pieces = [_compact_disc(center, rim, rim_color, selected)]
    else:
        disc = pv.PolyData(rim, np.r_[len(rim), np.arange(len(rim))])
        ring = pv.lines_from_points(rim, close=True)
        tint = pv.Color(rim_color).int_rgb if rim_color else [127, 228, 239]
        pieces = [_paint(ring, tint, 255), _paint(disc, [77, 209, 227], 60)]
    if show_inner and lumen is not None:
        edges = lumen.extract_feature_edges(boundary_edges=True, feature_edges=False,
                                            manifold_edges=False, non_manifold_edges=False)
        if isinstance(content, int) and scalar_frame is not None:
            volume, title, style = scalar_frame
            if selection == "material":
                style = dict(style, clim=None if material == "magnitude" else (0., 140.))
            image = _sample_overlay(lumen, (volume, title, style), ws, content)
            if image is not None:
                pieces.append(image)
        if edges.n_points:
            pieces.append(_paint(edges, [117, 255, 227], 255))
    result = pv.merge(pieces,merge_points=False) if len(pieces)>1 else pieces[0]
    result.field_data["PlaneRim"] = rim
    return result
