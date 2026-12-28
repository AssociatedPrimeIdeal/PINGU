from __future__ import annotations

from collections import deque

from matplotlib.path import Path
from scipy.interpolate import CubicSpline
from scipy.ndimage import (
    binary_erosion,
    distance_transform_edt,
    gaussian_filter,
    gaussian_filter1d,
    map_coordinates,
)
from scipy.signal import correlate
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from skimage.feature import match_template
import numpy as np

from pingu.runtime.tasks import check_cancelled


def track_roi_operations(plane, magnitude, spacing, basis, reference_frame, reference_polygon):
    reference_frame = int(reference_frame)
    source_polygon = _clean_points(reference_polygon)
    if len(source_polygon) > 1 and np.linalg.norm(source_polygon[0] - source_polygon[-1]) <= 1e-6:
        source_polygon = source_polygon[:-1]
    reference_polygon = _resample(source_polygon, max(0.25, float(min(spacing)) / 4), closed=True)
    if len(reference_polygon) < 3 or abs(polygon_area(reference_polygon)) <= 1e-3 or _self_intersects(reference_polygon):
        return {}, [], "Track phases requires a valid closed reference contour."

    automatic = plane.placement.get("contour_source") == "automatic_lumen"
    bookmarks = {}
    locked = set()
    for key, edits in plane.roi_edit_operations.items():
        if not key.isdigit() or not 0 <= int(key) < magnitude.shape[3] or not edits:
            continue
        frame = int(key)
        scope = edits[0].get("scope")
        simple = len(edits) == 1 and edits[0].get("mode") == "replace"
        if simple and (scope in {"all", "tracked"} or (scope is None and automatic)):
            continue
        locked.add(frame)
        if simple:
            polygon = np.asarray(edits[0].get("polygon", []), dtype=float)
            if polygon.ndim == 2 and polygon.shape[1] == 2 and len(polygon) >= 3 and np.all(np.isfinite(polygon)):
                bookmarks[frame] = polygon
    tracked, missed = track_phase_contours(magnitude, spacing, plane.center, basis,
                                           reference_frame, reference_polygon, bookmarks, locked)
    updates = {str(frame): [{"mode": "replace", "scope": "tracked", "polygon": polygon.tolist()}]
               for frame, polygon in tracked.items()}
    if updates and reference_frame not in locked:
        updates[str(reference_frame)] = [{"mode": "replace", "scope": "frame", "polygon": source_polygon.tolist()}]
    note = f"Tracked {len(tracked)} phases." if tracked else "No additional phases were tracked."
    if missed:
        note += " Review phases " + ", ".join(str(frame + 1) for frame in missed) + "; existing ROIs were kept."
    return updates, missed, note


def track_phase_contours(magnitude, spacing, center, basis, reference_frame, reference_polygon, bookmarks, locked):
    spacing = np.asarray(spacing, dtype=float)
    reference_polygon = np.asarray(reference_polygon, dtype=float)
    seeds = dict(bookmarks)
    seeds[reference_frame] = reference_polygon
    nt = magnitude.shape[3]
    step = max(0.4, float(spacing.min()) / 2.0)
    radius = np.sqrt(abs(polygon_area(reference_polygon)) / np.pi)
    search_mm = np.clip(2.5 + 0.2 * radius, 3.0, 6.0)
    seed_vertices = np.vstack(list(seeds.values()))
    padding = max(12.0, radius) + search_mm
    lower = seed_vertices.min(axis=0) - padding
    upper = seed_vertices.max(axis=0) + padding
    step = max(step, float(np.max(upper - lower)) / 240)
    band = min(2.5, max(1.5 * step, 0.26 * radius))
    search = max(2, int(np.ceil(search_mm / step)))
    axes = [np.arange(lo, hi + step * 0.5, step) for lo, hi in zip(lower, upper)]
    uv = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    ijk = ((uv @ np.asarray(basis) + np.asarray(center)) / spacing).reshape(-1, 3).T
    origin = np.asarray([axis[0] for axis in axes])
    slices = {}

    def image(frame):
        if frame not in slices:
            slices[frame] = map_coordinates(
                magnitude[..., frame], ijk, output=np.float32, order=1, mode="constant",
                cval=np.nan, prefilter=False,
            ).reshape(uv.shape[:2])
        return slices[frame]

    pending = deque([reference_frame, *(frame for frame in seeds if frame != reference_frame)])
    tracked = {}
    while pending:
        check_cancelled()
        previous = pending.popleft()
        polygon = seeds[previous] if previous in seeds else tracked[previous]
        for target in ((previous + 1) % nt, (previous - 1) % nt):
            if target in locked or target in seeds or target in tracked:
                continue
            shift = _match_displacement(image(previous), image(target), polygon, origin, step, search)
            if shift is None:
                continue
            refined = _trace_near_prediction(image(target), polygon + shift, origin, step, band)
            if refined is not None:
                tracked[target] = refined
                pending.append(target)

    missed = sorted(set(range(nt)) - set(seeds) - set(locked) - set(tracked))
    return tracked, missed


def _match_displacement(reference, target, polygon, origin, step, search):
    pixels = (polygon - origin) / step
    lo = np.floor(pixels.min(axis=0)).astype(int) - 2
    hi = np.ceil(pixels.max(axis=0)).astype(int) + 3
    start = lo - search
    stop = hi + search
    if np.any(start < 0) or np.any(stop > target.shape):
        return None
    patch = reference[tuple(slice(a, b) for a, b in zip(lo, hi))]
    window = target[tuple(slice(a, b) for a, b in zip(start, stop))]
    valid = np.isfinite(patch)
    if np.mean(valid) < 0.80 or np.std(patch[valid]) <= 1e-7:
        return None
    if valid.all() and np.isfinite(window).all():
        scores = match_template(window, patch)
    else:
        scores = _masked_match_template(window, patch, valid)
    iy = np.unravel_index(int(np.argmax(scores)), scores.shape)
    score = float(scores[iy])
    if not np.isfinite(score) or score < 0.60:
        return None
    peak = np.asarray(iy)
    delta = peak.astype(float) - search
    across = np.stack(np.meshgrid(*(np.arange(n) for n in scores.shape), indexing="ij"), axis=-1)
    separated = np.linalg.norm(across - peak, axis=-1) >= max(2.0, 1.5 / step)
    if np.any(separated & (scores >= score - 0.025)):
        return None
    for axis, index in enumerate(peak):
        if 0 < index < scores.shape[axis] - 1:
            before, after = peak.copy(), peak.copy()
            before[axis] -= 1
            after[axis] += 1
            left, right = float(scores[tuple(before)]), float(scores[tuple(after)])
            curvature = left - 2 * score + right
            if np.isfinite(curvature) and curvature < -1e-7:
                delta[axis] += np.clip(0.5 * (left - right) / curvature, -0.5, 0.5)
    return delta * step


def _masked_match_template(window, patch, valid):
    finite = np.isfinite(window)
    data = np.where(finite, window, 0.0).astype(np.float64)
    support = valid.astype(float)
    count = float(valid.sum())
    template = np.where(valid, patch - np.mean(patch[valid]), 0.0).astype(np.float64)
    overlap = correlate(finite.astype(float), support, mode="valid")
    total = correlate(data, support, mode="valid")
    variance = correlate(data**2, support, mode="valid") - total**2 / count
    numerator = correlate(data, template, mode="valid")
    norm = np.sqrt(np.maximum(variance, 0) * np.sum(template**2))
    return np.divide(numerator, norm, out=np.full_like(norm, -np.inf),
                     where=(overlap >= count - 0.5) & (norm > 1e-12))


def _trace_near_prediction(target, polygon, origin, step, band):
    margin = int(np.ceil(band / step)) + 2
    pixels = (polygon - origin) / step
    lo = np.floor(pixels.min(axis=0)).astype(int) - margin
    hi = np.ceil(pixels.max(axis=0)).astype(int) + margin + 1
    if np.any(lo < 0) or np.any(hi > target.shape):
        return None
    patch = target[tuple(slice(a, b) for a, b in zip(lo, hi))]
    local_origin = origin + lo * step
    fine = _resample(polygon, step * 0.35, closed=True, max_points=2048)
    nearest = np.rint((fine - local_origin) / step).astype(int)
    outline = np.zeros(patch.shape, dtype=bool)
    outline[tuple(nearest.T)] = True
    distance = distance_transform_edt(~outline, sampling=step)
    finite = np.isfinite(patch)
    if np.any(outline & ~finite):
        return None
    allowed = (distance <= band) & binary_erosion(finite, border_value=1)
    if not allowed.any():
        return None
    local = patch[allowed]
    intensity_span = float(np.percentile(local, 95) - np.percentile(local, 5))
    if intensity_span <= 1e-7:
        return None

    wire = Livewire(patch, local_origin, (step, step), allowed=allowed,
                    prior_cost=0.18 * (distance / band)**2)
    perimeter = float(np.linalg.norm(np.diff(np.vstack((polygon, polygon[0])), axis=0), axis=1).sum())
    count = int(np.clip(np.ceil(perimeter / max(4 * band, 4 * step)), 8, 24))
    coarse = fine[np.linspace(0, len(fine), count, endpoint=False, dtype=int)]
    grid = np.stack(np.meshgrid(*(np.arange(n) for n in patch.shape), indexing="ij"), axis=-1)
    grid = local_origin + step * grid[allowed]
    anchors = []
    for i, point in enumerate(coarse):
        tangent = coarse[(i + 1) % count] - coarse[i - 1]
        tangent /= max(np.linalg.norm(tangent), 1e-8)
        offset = grid - point
        radial_distance = np.linalg.norm(offset, axis=1)
        along = np.abs(offset @ tangent)
        cost = (radial_distance / band)**2 * 0.23 + (along / step)**2 * 0.24
        score = wire.edge_strength[allowed] - cost
        score[(radial_distance > band) | (along > step)] = -np.inf
        best = int(np.argmax(score))
        if not np.isfinite(score[best]):
            return None
        anchors.append(grid[best])

    segments = []
    for start, end in zip(anchors, anchors[1:] + anchors[:1]):
        check_cancelled()
        if not wire.set_anchor(start):
            return None
        segment = wire.path_to(end)
        if len(segment) < 2:
            return None
        length = np.linalg.norm(np.diff(segment, axis=0), axis=1).sum()
        if length > 2 * perimeter / count + 2 * band:
            return None
        segments.append(segment[:-1])
    traced = np.concatenate(segments)
    coords = np.rint((traced - local_origin) / step).astype(int)
    if np.median(wire.gradient[tuple(coords.T)]) * step < 0.065 * intensity_span:
        return None
    contour, _ = finish_anchored_contour(traced, step, livewire=True)
    if contour is None:
        return None
    area = abs(polygon_area(contour))
    previous_area = abs(polygon_area(polygon))
    if not 0.55 * previous_area <= area <= 1.8 * previous_area:
        return None
    return contour


def _clean_points(points, minimum_distance=1e-6):
    data = np.asarray(points, dtype=float).reshape(-1, 2)
    data = data[np.all(np.isfinite(data), axis=1)]
    if len(data) < 2:
        return data
    keep = np.r_[True, np.linalg.norm(np.diff(data, axis=0), axis=1) > float(minimum_distance)]
    return data[keep]


def _resample(points, spacing, *, closed=False, max_points=384):
    data = _clean_points(points)
    if len(data) < 2:
        return data
    if closed:
        data = np.vstack((data, data[0]))
    lengths = np.linalg.norm(np.diff(data, axis=0), axis=1)
    cumulative = np.r_[0.0, np.cumsum(lengths)]
    total = float(cumulative[-1])
    if total <= 1e-8:
        return data[:1]
    count = int(np.clip(np.ceil(total / max(float(spacing), 1e-3)) + (0 if closed else 1), 8, max_points))
    samples = np.linspace(0.0, total, count, endpoint=not closed)
    out = np.column_stack(
        (
            np.interp(samples, cumulative, data[:, 0]),
            np.interp(samples, cumulative, data[:, 1]),
        )
    )
    return _clean_points(out)


def rounded_display_boundary(points, corner_mm):
    curve = _clean_points(points)
    if len(curve) > 1 and np.allclose(curve[0], curve[-1]):
        curve = curve[:-1]
    if len(curve) < 3 or corner_mm <= 0:
        return curve
    delta = np.roll(curve, -1, axis=0) - curve
    length = np.linalg.norm(delta, axis=1)
    trim = delta * np.minimum(.25, corner_mm / np.maximum(length, 1e-12))[:, None]
    start, end = curve - np.roll(trim, 1, axis=0), curve + trim
    t = np.linspace(0., 1., 5)[None, :, None]
    return ((1-t)**2 * start[:, None] + 2*t*(1-t) * curve[:, None] + t**2 * end[:, None]).reshape(-1, 2)


def spline_contour(anchors, spacing, *, closed):
    points = _clean_points(anchors)
    if closed and len(points) > 1 and np.linalg.norm(points[-1] - points[0]) <= 1e-6:
        points = points[:-1]
    if len(points) < 3:
        return points
    curve = np.vstack((points, points[0])) if closed else points
    distance = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    count = int(np.clip(np.ceil(distance[-1] / (0.5 * spacing)), 12, 384))
    samples = np.linspace(0.0, distance[-1], count, endpoint=not closed)
    knots = distance[:-1] if closed else distance
    samples = np.union1d(samples, knots)
    spline = CubicSpline(distance, curve, axis=0, bc_type="periodic" if closed else "natural")
    return spline(samples)


def finish_anchored_contour(points, spacing, *, livewire):
    points = _clean_points(points)
    crossing_message = "Contour crosses itself. Move or undo an anchor and try again."
    if livewire and len(np.unique(points, axis=0)) != len(points):
        return None, crossing_message
    polygon = _resample(points, spacing * 0.5, closed=True) if livewire else points
    if len(polygon) < 3 or _self_intersects(polygon):
        return None, crossing_message
    if abs(polygon_area(polygon)) < spacing**2 * 4.0:
        return None, "Contour is too small. Move or undo an anchor and try again."
    return polygon, "Contour replaced"


class Livewire:

    def __init__(self, image, origin, spacing, *, allowed=None, prior_cost=None):
        self.origin = np.asarray(origin, dtype=float)
        self.spacing = np.asarray(spacing, dtype=float)
        image = np.asarray(image, dtype=np.float32)
        self.shape = image.shape
        finite = np.isfinite(image)
        self.valid = finite if allowed is None else finite & np.asarray(allowed, dtype=bool)
        fill = np.median(image[finite]) if finite.any() else 0.0
        blurred = gaussian_filter(np.where(finite, image, fill), 0.85)
        gx, gy = np.gradient(blurred, *self.spacing)
        strength = self.gradient = np.hypot(gx, gy)
        normal_x = np.divide(gx, strength, out=np.zeros_like(gx), where=strength > 0)
        normal_y = np.divide(gy, strength, out=np.zeros_like(gy), where=strength > 0)
        positive = strength[(strength > 0) & self.valid]
        if len(positive):
            strength = np.clip(strength / np.percentile(positive, 95), 0.0, 1.0)
        self.edge_strength = strength

        pixels = np.arange(image.size).reshape(image.shape)
        edges_from, edges_to, weights = [], [], []
        for du, dv in ((1, 0), (0, 1), (1, 1), (1, -1)):
            start = tuple(slice(max(0, -step), n - max(0, step)) for n, step in zip(image.shape, (du, dv)))
            end = tuple(slice(max(0, step), n - max(0, -step)) for n, step in zip(image.shape, (du, dv)))
            valid = self.valid[start] & self.valid[end]
            dx, dy = self.spacing * (du, dv)
            length = np.hypot(dx, dy)
            edge_strength = (strength[start] + strength[end]) * 0.5
            crossing = np.abs(normal_x * dx + normal_y * dy) / length
            direction_cost = (crossing[start] + crossing[end]) * 0.5
            cost = 0.05 + 0.75 * (1.0 - edge_strength) + 0.2 * direction_cost
            if prior_cost is not None:
                cost += 0.5 * (prior_cost[start] + prior_cost[end])
            cost *= length
            edges_from.append(pixels[start][valid])
            edges_to.append(pixels[end][valid])
            weights.append(cost[valid])

        row, col = np.concatenate(edges_from), np.concatenate(edges_to)
        weight = np.concatenate(weights)
        self.graph = coo_matrix((np.r_[weight, weight], (np.r_[row, col], np.r_[col, row])),
                                shape=(image.size, image.size)).tocsr()
        self.anchor = None
        self.predecessors = None

    def pixel(self, point):
        ij = np.rint((np.asarray(point) - self.origin) / self.spacing).astype(int)
        if np.any(ij < 0) or np.any(ij >= self.shape) or not self.valid[tuple(ij)]:
            return None
        return int(np.ravel_multi_index(tuple(ij), self.shape))

    def set_anchor(self, point):
        anchor = self.pixel(point)
        if anchor is None:
            return False
        self.anchor = anchor
        _, self.predecessors = dijkstra(self.graph, indices=anchor, return_predecessors=True)
        return True

    def path_to(self, point):
        target = self.pixel(point)
        if target is None or self.anchor is None:
            return np.empty((0, 2))
        path = [target]
        while path[-1] != self.anchor:
            previous = int(self.predecessors[path[-1]])
            if previous < 0:
                return np.empty((0, 2))
            path.append(previous)
        coords = np.column_stack(np.unravel_index(path[::-1], self.shape))
        return self.origin + coords * self.spacing


def _smooth(points, sigma, *, closed=False):
    data = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(data) < 5 or float(sigma) <= 0:
        return data.copy()
    mode = "wrap" if closed else "nearest"
    return np.column_stack(
        (
            gaussian_filter1d(data[:, 0], float(sigma), mode=mode),
            gaussian_filter1d(data[:, 1], float(sigma), mode=mode),
        )
    )


def polygon_area(points):
    data = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(data) < 3:
        return 0.0
    return 0.5 * float(
        np.sum(data[:, 0] * np.roll(data[:, 1], -1) - data[:, 1] * np.roll(data[:, 0], -1))
    )


def _self_intersects(points):
    data = np.asarray(points, dtype=float).reshape(-1, 2)
    count = len(data)
    if count < 4:
        return False
    first, second = np.triu_indices(count, k=2)
    keep = ~((first == 0) & (second == count - 1))
    first = first[keep]
    second = second[keep]
    if len(first) == 0:
        return False
    a = data[first]
    b = data[(first + 1) % count]
    c = data[second]
    d = data[(second + 1) % count]
    r = b - a
    s = d - c
    denominator = r[:, 0] * s[:, 1] - r[:, 1] * s[:, 0]
    valid = np.abs(denominator) > 1e-9
    if not np.any(valid):
        return False
    offset = c - a
    denominator = denominator[valid]
    r = r[valid]
    s = s[valid]
    offset = offset[valid]
    t = (offset[:, 0] * s[:, 1] - offset[:, 1] * s[:, 0]) / denominator
    u = (offset[:, 0] * r[:, 1] - offset[:, 1] * r[:, 0]) / denominator
    return bool(np.any(
        (t >= -1e-9) & (t <= 1.0 + 1e-9)
        & (u >= -1e-9) & (u <= 1.0 + 1e-9)
    ))


def _nearest_boundary_point(contour, point):
    best_distance = np.inf
    best_point = None
    best_index = 0
    count = len(contour)
    for index in range(count):
        start = contour[index]
        end = contour[(index + 1) % count]
        segment = end - start
        denom = float(np.dot(segment, segment))
        fraction = 0.0 if denom <= 1e-12 else float(np.clip(np.dot(point - start, segment) / denom, 0.0, 1.0))
        projected = start + fraction * segment
        distance = float(np.linalg.norm(point - projected))
        if distance < best_distance:
            best_distance = distance
            best_point = projected
            best_index = index if fraction < 0.5 else (index + 1) % count
    return best_distance, np.asarray(best_point, dtype=float), int(best_index)


def _stroke_intersections(stroke, contour, merge_distance):
    drawn = np.asarray(stroke, dtype=float).reshape(-1, 2)
    boundary = np.asarray(contour, dtype=float).reshape(-1, 2)
    if len(drawn) < 2 or len(boundary) < 2:
        return []
    starts = drawn[:-1]
    r = drawn[1:] - starts
    boundary_starts = boundary
    s = np.roll(boundary, -1, axis=0) - boundary
    denominator = r[:, None, 0] * s[None, :, 1] - r[:, None, 1] * s[None, :, 0]
    valid_denominator = np.abs(denominator) > 1e-9
    if not np.any(valid_denominator):
        return []
    offset = boundary_starts[None, :, :] - starts[:, None, :]
    t = np.divide(
        offset[:, :, 0] * s[None, :, 1] - offset[:, :, 1] * s[None, :, 0],
        denominator,
        out=np.zeros_like(denominator),
        where=valid_denominator,
    )
    u = np.divide(
        offset[:, :, 0] * r[:, None, 1] - offset[:, :, 1] * r[:, None, 0],
        denominator,
        out=np.zeros_like(denominator),
        where=valid_denominator,
    )
    valid = valid_denominator & (t >= -1e-9) & (t <= 1.0 + 1e-9) & (u >= -1e-9) & (u <= 1.0 + 1e-9)
    stroke_indices, contour_indices = np.nonzero(valid)
    if len(stroke_indices) == 0:
        return []
    fractions = np.clip(t[stroke_indices, contour_indices], 0.0, 1.0)
    points = starts[stroke_indices] + fractions[:, None] * r[stroke_indices]
    parameters = stroke_indices.astype(float) + fractions
    order = np.argsort(parameters)
    hits = []
    for position in order:
        parameter = float(parameters[position])
        point = np.asarray(points[position], dtype=float)
        contour_index = int(contour_indices[position])
        boundary_fraction = float(u[stroke_indices[position], contour_index])
        boundary_index = contour_index if boundary_fraction < 0.5 else (contour_index + 1) % len(boundary)
        if any(abs(parameter - old[0]) < 0.1 or np.linalg.norm(point - old[1]) < merge_distance for old in hits):
            continue
        hits.append((parameter, point, int(boundary_index)))
    return hits


def _trim_stroke(stroke, start_parameter, start_point, end_parameter, end_point):
    first_segment = int(np.floor(start_parameter))
    last_segment = int(np.floor(end_parameter))
    interior_start = first_segment + 1
    interior_end = min(last_segment + 1, len(stroke))
    interior = stroke[interior_start:interior_end]
    return _clean_points(np.vstack((start_point, interior, end_point)))


def _arc(contour, start, end, direction):
    indices = [int(start)]
    current = int(start)
    for _ in range(len(contour) + 1):
        if current == int(end):
            break
        current = (current + int(direction)) % len(contour)
        indices.append(current)
    return contour[np.asarray(indices, dtype=int)]


def _smooth_junctions(points, junctions, radius=3):
    data = np.asarray(points, dtype=float).copy()
    count = len(data)
    if count < 8:
        return data
    for _ in range(2):
        old = data.copy()
        for junction in junctions:
            for offset in range(-int(radius), int(radius) + 1):
                index = (int(junction) + offset) % count
                weight = 1.0 - abs(offset) / float(radius + 1)
                averaged = 0.25 * old[(index - 1) % count] + 0.5 * old[index] + 0.25 * old[(index + 1) % count]
                data[index] = (1.0 - 0.65 * weight) * old[index] + 0.65 * weight * averaged
    return data


def new_contour_from_stroke(stroke, spacing, *, validate=True):
    data = _resample(stroke, spacing, closed=False)
    if len(data) < 8:
        return None, "Draw a longer closed contour"
    data = _smooth(data, 1.2, closed=False)
    closed = _resample(data, spacing, closed=True)
    closed = _smooth(closed, 1.0, closed=True)
    if len(closed) < 8 or abs(polygon_area(closed)) < max(float(spacing) ** 2 * 4.0, 1e-3):
        return None, "The drawn contour is too small"
    if validate and _self_intersects(closed):
        return None, "Contour was not changed: the new boundary self-intersects"
    return closed, "New contour"


def replace_contour_segment(contour, stroke, spacing, snap_distance, *, validate=True):
    boundary = _resample(contour, spacing, closed=True)
    drawn = _resample(stroke, spacing, closed=False)
    if len(boundary) < 8 or len(drawn) < 3:
        return None, "Draw a longer stroke across the boundary"

    merge_distance = max(float(spacing) * 0.75, 1e-3)
    hits = _stroke_intersections(drawn, boundary, merge_distance)
    close_distance = min(float(snap_distance), max(2.5 * float(spacing), 1.5))
    if not hits and np.linalg.norm(drawn[-1] - drawn[0]) <= close_distance:
        outer, _message = new_contour_from_stroke(stroke, spacing, validate=validate)
        if outer is not None:
            outer_path = Path(np.vstack((outer, outer[0])), closed=True)
            original = _clean_points(contour)
            original_path = Path(np.vstack((original, original[0])), closed=True)
            if (outer_path.contains_point(original[0])
                    and not outer_path.intersects_path(original_path, filled=False)):
                return outer, "Enclosing contour replaced"
    if len(hits) > 2:
        updated = boundary
        for first, second in zip(hits, hits[1:]):
            segment = _trim_stroke(drawn, first[0], first[1], second[0], second[1])
            start_snap = _nearest_boundary_point(updated, segment[0])
            end_snap = _nearest_boundary_point(updated, segment[-1])
            if max(start_snap[0], end_snap[0]) > min(snap_distance, 2 * spacing):
                return None, "Contour was not changed: the stroke revisits an edited section"
            start_join = (0.0, start_snap[1], start_snap[2])
            end_join = (float(len(segment) - 1), end_snap[1], end_snap[2])
            updated, message = _replace_between_joins(updated, segment, start_join, end_join, spacing, validate)
            if updated is None:
                return None, message
        return updated, "Multiple boundary segments replaced"

    if len(hits) == 2:
        first, second = hits
    else:
        start_snap = _nearest_boundary_point(boundary, drawn[0])
        end_snap = _nearest_boundary_point(boundary, drawn[-1])
        endpoint_joins = []
        if start_snap[0] <= snap_distance and (not hits or hits[0][0] > 0.5):
            endpoint_joins.append((0.0, start_snap[1], start_snap[2]))
        if end_snap[0] <= snap_distance and (not hits or hits[0][0] < len(drawn) - 1.5):
            endpoint_joins.append((float(len(drawn) - 1), end_snap[1], end_snap[2]))
        attachments = hits + endpoint_joins
        if len(attachments) != 2:
            return None, "Contour was not changed: two clear joins are needed within the snap distance"
        first, second = sorted(attachments, key=lambda item: item[0])
    return _replace_between_joins(boundary, drawn, first, second, spacing, validate)


def _replace_between_joins(boundary, drawn, first, second, spacing, validate):
    if second[0] - first[0] < 1.0:
        return None, "Contour was not changed: the boundary joins are too close"
    replacement = _trim_stroke(drawn, first[0], first[1], second[0], second[1])
    replacement = _smooth(replacement, 1.0, closed=False)
    replacement[0] = first[1]
    replacement[-1] = second[1]

    first_index = int(first[2])
    second_index = int(second[2])
    forward = _arc(boundary, first_index, second_index, 1)
    backward = _arc(boundary, first_index, second_index, -1)
    forward_length = float(np.sum(np.linalg.norm(np.diff(forward, axis=0), axis=1)))
    backward_length = float(np.sum(np.linalg.norm(np.diff(backward, axis=0), axis=1)))
    if min(forward_length, backward_length) < 2.0 * float(spacing):
        return None, "Contour was not changed: the replaced boundary segment is too short"

    candidates = [
        _clean_points(np.vstack((replacement, arc[-2:0:-1])))
        for arc in (forward, backward)
    ]
    first_area, second_area = (abs(polygon_area(candidate)) for candidate in candidates)
    if first_area == second_area:
        return None, "Contour was not changed: the two regions have equal area"
    candidate = candidates[0] if first_area > second_area else candidates[1]
    candidate = _smooth_junctions(candidate, (0, len(replacement) - 1))
    if len(candidate) < 8 or abs(polygon_area(candidate)) < max(float(spacing) ** 2 * 4.0, 1e-3):
        return None, "Contour was not changed: the result is too small"
    if validate and _self_intersects(candidate):
        return None, "Contour was not changed: the replacement would self-intersect"
    return candidate, "Local boundary replaced"
