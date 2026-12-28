import copy

from scipy.ndimage import (
    binary_dilation,
    binary_fill_holes,
    distance_transform_edt,
    gaussian_filter,
    label,
    map_coordinates,
)
from skimage.filters import threshold_otsu
from skimage.measure import approximate_polygon, find_contours
from skimage.segmentation import morphological_chan_vese
import numpy as np

from pingu.runtime.tasks import check_cancelled


def automatic_lumen_contours(plane, mask, spacing, *, mag=None, flow=None, reference=None, labels=None,
                             label_by_phase=None):
    spacing = np.asarray(spacing, float)
    center = np.asarray(plane.center, float)
    normal = np.asarray(plane.normal, float) / np.linalg.norm(plane.normal)
    u = np.cross(np.eye(3)[np.argmin(np.abs(normal))], normal)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    source = mask if mask is not None else flow
    if source is None:
        return {}, 'No segmentation or velocity image is available.'
    use_labels = mask is not None and labels is not None
    if use_labels and labels.shape[:3] != mask.shape[:3]:
        raise ValueError("Contour labels and support mask must share the same spatial grid.")
    nt = flow.shape[3] if flow is not None else max(_frame_count(source), _frame_count(labels))
    step = max(.35, min(float(np.min(spacing)) / 2, 1.))
    operations, missing = {}, []
    for t in range(nt):
        check_cancelled()
        frame = _frame_at(mask, t)
        label_frame = _frame_at(labels, t) if use_labels else None
        phase_operations = []
        for radius in (16., 32., 64.):
            half_samples = int(np.ceil(radius / step))
            axis = np.linspace(-radius, radius, 2 * half_samples + 1)
            xx, yy = np.meshgrid(axis, axis, indexing='ij')
            points = (center[:, None] + u[:, None]*xx.ravel()
                      + v[:, None]*yy.ravel()) / spacing[:, None]
            seed = (half_samples, half_samples)

            def sample(array, order=1):
                return map_coordinates(array, points, output=np.float32 if order else None,
                                       order=order, mode='constant' if order else 'grid-constant',
                                       cval=0, prefilter=False).reshape(xx.shape)

            if label_frame is not None:
                cut_labels = sample(label_frame, order=0)
                target = cut_labels[seed]
                if target <= 0:
                    break
                binary = (cut_labels == target) & sample(frame, order=0).astype(bool, copy=False)
            elif frame is not None:
                binary = sample(frame) >= .5
            else:
                velocity = flow[..., t, :]
                speed = np.sqrt(sum(sample(velocity[..., c])**2 for c in range(3)))
                amplitude = sample(_frame_at(mag, t)) if mag is not None else 1.
                image = gaussian_filter(np.maximum(amplitude, 0)*speed, .7)
                finite = image[np.isfinite(image)]
                if not finite.size or np.max(finite) <= 0:
                    break
                binary = image > max(threshold_otsu(finite), .15*float(np.max(finite)))
            components, _ = label(binary)
            component = int(components[seed])
            if not component:
                if frame is not None:
                    break
                candidates = np.argwhere(binary)
                if not len(candidates):
                    break
                distances = np.sum((candidates-seed)**2, axis=1)
                nearest = candidates[np.argmin(distances)]
                if np.sqrt(np.min(distances))*(axis[1]-axis[0]) > 3.:
                    break
                component = int(components[tuple(nearest)])
            component_mask = components == component
            lumen = binary_fill_holes(component_mask)
            if mask is None:
                selected = points[:, lumen.ravel()]
                shape = np.asarray(flow.shape[:3])[:, None]
                if np.any(selected < .5) or np.any(selected > shape-1.5):
                    break
            if any(np.any(edge) for edge in (lumen[0], lumen[-1], lumen[:, 0], lumen[:, -1])):
                continue
            if np.count_nonzero(lumen) < 4:
                break
            if frame is not None and label_frame is None:
                if reference is not None:
                    image = sample(_frame_at(reference, t))
                elif mag is not None and flow is not None:
                    amplitude = sample(_frame_at(mag, t))
                    speed = np.sqrt(sum(sample(flow[..., t, c])**2 for c in range(3)))
                    image = amplitude*speed
                else:
                    image = None
                if image is not None:
                    lumen = _refine_lumen_image(lumen, image, axis[1]-axis[0], np.min(spacing))
            contours = find_contours(gaussian_filter(lumen.astype(float), .5), .5)
            if not contours:
                break
            polygon = _contour_polygon(max(contours, key=len), axis)
            if len(polygon) >= 3:
                phase_operations.append({'mode': 'replace', 'polygon': polygon.tolist()})
                if label_frame is not None:
                    if label_by_phase is not None:
                        label_by_phase[t] = int(target)
                    holes = lumen & ~component_mask
                    for contour in find_contours(gaussian_filter(holes.astype(float), .5), .5):
                        ring = _contour_polygon(contour, axis)
                        if len(ring) >= 3:
                            phase_operations.append({'mode': 'remove', 'polygon': ring.tolist()})
            break
        if phase_operations:
            operations[str(t)] = phase_operations
        else:
            missing.append(t)
    message = ('Automatic contour unavailable in phases '+', '.join(map(str, missing))+
               '; review or draw the ROI manually.') if missing else ''
    return operations, message


def _frame_count(array):
    return array.shape[3] if array is not None and array.ndim >= 4 else 1


def _frame_at(array, t):
    if array is None or array.ndim == 3:
        return array
    return array[..., min(t, array.shape[3]-1)]


def _contour_polygon(contour, axis):
    indices = np.arange(len(axis))
    uv = np.column_stack([np.interp(coordinates, indices, axis) for coordinates in contour.T])
    return approximate_polygon(uv, tolerance=.12)


def _refine_lumen_image(lumen, image, step, voxel_mm):
    occupied = np.argwhere(lumen)
    margin = max(2, int(np.ceil(voxel_mm/step)))
    lo = np.maximum(0, occupied.min(axis=0)-margin-1)
    hi = np.minimum(lumen.shape, occupied.max(axis=0)+margin+2)
    slices = tuple(slice(a,b) for a,b in zip(lo,hi))
    initial = lumen[slices]
    patch = np.nan_to_num(image[slices], nan=0., posinf=0., neginf=0.).astype(np.float32)
    domain = binary_dilation(initial, iterations=margin)
    ring = domain & ~initial
    if not np.any(ring):
        return lumen
    low, high = np.percentile(patch[domain], [5,95])
    if high-low <= 1e-7 or np.percentile(patch[initial], 90)-np.median(patch[ring]) < .12*(high-low):
        return lumen
    normalized = np.clip((patch-low)/(high-low),0.,1.)
    candidate = morphological_chan_vese(normalized, 8, init_level_set=initial, smoothing=1).astype(bool)
    candidate &= domain
    components, count = label(candidate)
    if not count:
        return lumen
    scores = np.bincount(components[initial].ravel(), minlength=count+1)
    scores[0] = 0
    if not np.any(scores):
        return lumen
    candidate = binary_fill_holes(components == int(np.argmax(scores)))
    size = np.count_nonzero(candidate)
    if not .35*np.count_nonzero(initial) <= size <= 2.5*np.count_nonzero(initial):
        return lumen
    displacement = np.linalg.norm(np.argwhere(candidate).mean(axis=0)-np.argwhere(initial).mean(axis=0))*step
    if displacement > 1.5*voxel_mm:
        return lumen
    result = lumen.copy()
    result[slices] = candidate
    return result


def roi_pixel_metadata(sources=(), interpolated=False, weight=None, resolution='missing'):
    pair = list(sources)[:2]
    pair += [-1] * (2 - len(pair))
    modes = {'observed': 0, 'interpolated': 1, 'single_source_hold': 2,
             'explicit_empty': 3, 'missing': 4, 'interpolation_empty': 5}
    return {'roi_source_frames': np.asarray(pair, dtype=np.int32),
            'roi_interpolated': np.asarray([interpolated], dtype=np.uint8),
            'roi_interpolation_weight': np.asarray([np.nan if weight is None else weight], dtype=float),
            'roi_resolution_code': np.asarray([modes.get(resolution, 4)], dtype=np.uint8)}


def resolve_roi_frame(cache, plane, frame, count, build, interpolate):
    count = int(count)
    t = int(frame)
    if count < 1 or not 0 <= t < count:
        raise ValueError("ROI phase is outside the cardiac cycle")
    raw = cache.setdefault("_observed_roi_frames", {})
    resolved = cache.setdefault("_resolved_roi_frames", {})
    provenance = cache.setdefault("_roi_frame_provenance", {})
    if t in resolved:
        return resolved[t]
    edits = getattr(plane, "roi_edit_operations", {}) or {}

    def observed(i):
        if i not in raw:
            check_cancelled()
            raw[i] = build(i)
        return raw[i]

    def save(region, source, mode, sources=(), weight=None):
        resolved[t] = (region, source)
        provenance[t] = {"mode": mode, "source_frames": list(sources), "weight": weight}
        return resolved[t]

    current = observed(t)
    if current is not None:
        return save(current, t, "observed", [t, t], 0.0)
    if edits.get(str(t)):
        return save(None, None, "explicit_empty")

    def neighbor(direction):
        for distance in range(1, count):
            i = (t + direction * distance) % count
            value = observed(i)
            if value is not None:
                return i, distance, value
            if edits.get(str(i)):
                break
        return None

    before, after = neighbor(-1), neighbor(1)
    if before is not None and after is not None and before[0] != after[0]:
        weight = before[1] / float(before[1] + after[1])
        region = interpolate(before[2], after[2], weight)
        if region is None:
            return save(None, None, "interpolation_empty", [before[0], after[0]], weight)
        return save(region, before[0], "interpolated", [before[0], after[0]], weight)
    available = before or after
    if available is not None:
        return save(available[2], available[0], "single_source_hold", [available[0], available[0]], 0.0)
    return save(None, None, "missing")


def interpolate_plane_regions(first, second, weight, plane, shape, spacing, origin, *, voxel_centered=False):
    from matplotlib.path import Path as Polygon
    from pingu.algorithms.metrics.sampling import _build_plane_slice_region

    spacing = np.asarray(spacing, float)
    origin = np.asarray(origin, float)
    normal = np.asarray(plane.normal, float).copy()
    normal /= np.linalg.norm(normal)
    u = np.cross(np.eye(3)[np.argmin(np.abs(normal))], normal)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    basis = np.column_stack((u, v))
    center = np.asarray(plane.center, float) + origin
    meshes = [region.extract_surface().triangulate() for region in (first, second)]
    coordinates = [(np.asarray(mesh.points) - center) @ basis for mesh in meshes]
    centroids = []
    for mesh in meshes:
        area = np.asarray(mesh.compute_cell_sizes(area=True).cell_data['Area'])
        centroids.append(np.average((np.asarray(mesh.cell_centers().points) - center) @ basis, axis=0, weights=area))
    destination = (1 - weight) * centroids[0] + weight * centroids[1]
    aligned = [points - centroid for points, centroid in zip(coordinates, centroids)]
    step = float(np.min(spacing)) / 2
    lower = np.floor(np.min(np.vstack(aligned), axis=0) / step) * step - 3 * step
    upper = np.ceil(np.max(np.vstack(aligned), axis=0) / step) * step + 3 * step
    grid_origin = lower + step / 2
    axes = [np.arange(grid_origin[i], upper[i], step) for i in range(2)]
    if len(axes[0]) * len(axes[1]) > 4_000_000:
        raise ValueError("Temporal ROI interpolation exceeds the local plane-grid limit")
    xx, yy = np.meshgrid(*axes, indexing='ij')
    samples = np.column_stack((xx.ravel(), yy.ravel()))
    distances = []
    for mesh, points in zip(meshes, aligned):
        inside = np.zeros(len(samples), bool)
        faces = np.asarray(mesh.faces).reshape(-1, 4)[:, 1:]
        for triangle in faces:
            polygon = points[triangle]
            selected = np.all((samples >= polygon.min(axis=0) - 1e-9) & (samples <= polygon.max(axis=0) + 1e-9), axis=1)
            ids = np.flatnonzero(selected)
            if len(ids):
                boundary = Polygon(polygon)
                inside[ids] |= (boundary.contains_points(samples[ids], radius=step * 1e-6)
                                | boundary.contains_points(samples[ids], radius=-step * 1e-6))
        inside = inside.reshape(xx.shape)
        if not inside.any():
            return None
        distances.append((distance_transform_edt(inside) - distance_transform_edt(~inside)) * step)
    signed = (1 - weight) * distances[0] + weight * distances[1]
    rectangle = np.array([[lower[0], lower[1]], [upper[0], lower[1]], [upper[0], upper[1]], [lower[0], upper[1]]]) + destination
    target = copy.copy(plane)
    target.roi_polygon_uv_mm = []
    target.roi_edit_operations = {'0': [{'mode': 'replace', 'polygon': rectangle.tolist()}]}
    region = _build_plane_slice_region(np.zeros(shape, bool), target, spacing, origin, frame_index=0, voxel_centered=voxel_centered)
    if region is None:
        return None
    uv = (np.asarray(region.cell_centers().points) - center) @ basis - destination
    values = map_coordinates(signed, ((uv - grid_origin) / step).T, order=1, mode='constant', cval=-step, prefilter=False)
    selected = np.flatnonzero(values >= 0)
    if not len(selected):
        return None
    return region.extract_cells(selected).compute_cell_sizes(area=True)
