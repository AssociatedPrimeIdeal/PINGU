from dataclasses import dataclass
from functools import lru_cache, partial
from itertools import product

import numpy as np
from scipy.ndimage import binary_erosion, label
from scipy.sparse import csr_matrix

from pingu.gradient_config import active_spatial_gradient
from pingu.runtime.tasks import check_cancelled


_CUBE_VERTICES = np.array(list(product((0, 1), repeat=3)))
_WLS_MAX_CONDITION = 30.0
_POINT_BATCH = 8192


def _lumen_gradient(velocity, valid, spacing_mm, *, centers=None, center_order=2, boundary_order=2):
    points = np.column_stack(np.nonzero(valid if centers is None else valid & centers))
    if not len(points) or min(valid.shape) < 2:
        return points[:0], np.empty((0, 3, 3), dtype=np.float64)
    gradient = np.zeros((len(points), 3, 3), dtype=np.float64)
    supported = np.ones(len(points), dtype=bool)

    for axis, step in enumerate(spacing_mm):
        index = points[:, axis]
        end = valid.shape[axis] - 1

        def shifted(offset):
            xyz = points.T.copy()
            xyz[axis] = np.clip(index + offset, 0, end)
            return tuple(xyz)

        lower, upper = shifted(-1), shifted(1)
        lo = (index > 0) & valid[lower]
        hi = (index < end) & valid[upper]
        central = lo & hi
        left, right = velocity[lower].astype(np.float64), velocity[upper].astype(np.float64)
        derivatives = gradient[..., axis]
        has_edge = not np.all(central)
        if has_edge:
            derivatives[central] = right[central] - left[central]
        else:
            derivatives[:] = right - left

        if center_order == 4 or (boundary_order == 2 and has_edge):
            lower2, upper2 = shifted(-2), shifted(2)
            lo2 = (index >= 2) & valid[lower2]
            hi2 = (index <= end - 2) & valid[upper2]

        if center_order == 4:
            central4 = central & lo2 & hi2
            left2 = velocity[tuple(coordinate[central4] for coordinate in lower2)].astype(np.float64)
            right2 = velocity[tuple(coordinate[central4] for coordinate in upper2)].astype(np.float64)
            derivatives[central4] = (left2 - right2 + 8 * derivatives[central4]) / 6

        if has_edge:
            forward = ~lo & hi
            backward = lo & ~hi
            if boundary_order == 2:
                forward &= hi2
                backward &= lo2
            forward_centers = velocity[tuple(points[forward].T)].astype(np.float64)
            backward_centers = velocity[tuple(points[backward].T)].astype(np.float64)
            if boundary_order == 2:
                forward_ends = velocity[tuple(coordinate[forward] for coordinate in upper2)]
                backward_ends = velocity[tuple(coordinate[backward] for coordinate in lower2)]
                derivatives[forward] = -3 * forward_centers + 4 * right[forward] - forward_ends
                derivatives[backward] = 3 * backward_centers - 4 * left[backward] + backward_ends
            else:
                derivatives[forward] = 2 * (right[forward] - forward_centers)
                derivatives[backward] = 2 * (backward_centers - left[backward])
            supported &= central | forward | backward

        derivatives *= 5.0 / step
    return points[supported], gradient[supported]


@lru_cache(maxsize=2)
def _window_offsets(radius):
    return np.array(list(product(range(-radius, radius + 1), repeat=3)))


@lru_cache(maxsize=4096)
def _wls_stencil(packed, spacing_mm, radius, degree, weight_power):
    offsets = _window_offsets(radius)
    cube = np.unpackbits(np.frombuffer(packed, np.uint8), count=len(offsets))
    labels, _ = label(cube.reshape((2 * radius + 1,) * 3))
    local = offsets[labels.ravel() == labels[radius, radius, radius]]
    if len(local) < (6 if degree == 1 else 11):
        return None

    scale = float(np.median(spacing_mm))
    xyz = local * np.asarray(spacing_mm) / scale
    x, y, z = xyz.T
    design = np.column_stack((np.ones(len(local)), xyz))
    if degree == 2:
        design = np.column_stack((design, x*x, y*y, z*z, x*y, x*z, y*z))

    weights = (1 + np.sum(xyz**2, axis=1)) ** (-weight_power / 4)
    u, singular, vt = np.linalg.svd(design * weights[:, None], full_matrices=False)
    if singular[-1] < singular[0] / _WLS_MAX_CONDITION:
        return None
    inverse = (vt.T / singular) @ u.T
    slopes = inverse[1:4] * weights * (10 / scale)
    lap = None if degree == 1 else inverse[4:7].sum(axis=0) * weights * (2e4 / scale**2)
    return local, slopes, lap


def _fit_groups(points, valid, spacing_mm, wls_radius, wls_degree, wls_weight_power):
    offsets = _window_offsets(wls_radius)
    valid_padded = np.pad(valid, wls_radius)
    spacing = tuple(spacing_mm)

    for start in range(0, len(points), _POINT_BATCH):
        check_cancelled()
        end = min(start + _POINT_BATCH, len(points))
        padded_centers = points[start:end] + wls_radius
        stencil = tuple(np.moveaxis(padded_centers[:, None, :] + offsets, -1, 0))
        masks = np.packbits(valid_padded[stencil], axis=1)
        patterns, inverse, counts = np.unique(masks, axis=0, return_inverse=True, return_counts=True)
        inverse = inverse.ravel()
        groups = np.split(np.argsort(inverse, kind="stable"), np.cumsum(counts)[:-1])
        for pattern, local_rows in zip(patterns, groups):
            fit = _wls_stencil(pattern.tobytes(), spacing, wls_radius, wls_degree, wls_weight_power)
            if fit is None:
                continue
            local, slopes, lap = fit
            rows = local_rows + start
            vertices = tuple(np.moveaxis(points[rows, None, :] + local, -1, 0))
            yield rows, vertices, slopes, lap


def _local_wls(velocity, valid, spacing_mm, *, centers=None, wls_radius, wls_degree,
               wls_weight_power, with_laplacian=False):
    points = np.column_stack(np.nonzero(valid if centers is None else valid & centers))
    groups = _fit_groups(points, valid, spacing_mm, wls_radius, wls_degree, wls_weight_power)
    return _evaluate_stencils(velocity, points, groups, with_laplacian)


def _evaluate_stencils(velocity, points, groups, with_laplacian):
    gradient = np.empty((len(points), 3, 3), dtype=np.float64)
    supported = np.zeros(len(points), dtype=bool)
    if with_laplacian:
        laplacian = np.empty((len(points), 3), dtype=np.float64)
    for rows, vertices, slopes, lap in groups:
        samples = velocity[vertices].transpose(0, 2, 1)
        gradient[rows] = samples @ slopes.T
        if with_laplacian:
            laplacian[rows] = (samples.astype(float) - velocity[tuple(points[rows].T)][..., None]) @ lap
        supported[rows] = True
    if with_laplacian:
        return points[supported], gradient[supported], laplacian[supported]
    return points[supported], gradient[supported]


def _adaptive_groups(points, valid, spacing_mm):
    spacing = np.asarray(spacing_mm, dtype=float)
    unit = np.eye(3, dtype=int)
    padded = np.pad(valid, 1)
    central = np.ones(len(points), bool)
    for delta in unit:
        central &= padded[tuple((points + 1 - delta).T)] & padded[tuple((points + 1 + delta).T)]
    offsets = np.vstack((np.zeros(3, int), -unit, unit))
    slopes = offsets.T * (5.0 / spacing[:, None])
    sides = 1e4 / spacing**2
    lap = np.r_[-2*sides.sum(), sides, sides]
    rows = np.flatnonzero(central)
    for start in range(0, len(rows), _POINT_BATCH):
        check_cancelled()
        group = rows[start:start + _POINT_BATCH]
        vertices = tuple(np.moveaxis(points[group, None, :] + offsets, -1, 0))
        yield group, vertices, slopes, lap

    pending = ~central
    for radius in (1, 2):
        candidates = np.flatnonzero(pending)
        if not len(candidates):
            break
        for local, vertices, slopes, lap in _fit_groups(
                points[candidates], valid, spacing, radius, 2, 2.0):
            rows = candidates[local]
            pending[rows] = False
            yield rows, vertices, slopes, lap


def _adaptive(velocity, valid, spacing_mm, *, centers=None, with_laplacian=False):
    points = np.argwhere(valid if centers is None else valid & centers)
    groups = _adaptive_groups(points, valid, spacing_mm)
    return _evaluate_stencils(velocity, points, groups, with_laplacian)


def _green_gauss(velocity, valid, spacing_mm, *, centers=None, gauss_min_cells):
    points = np.column_stack(np.nonzero(valid if centers is None else valid & centers))
    gradient = np.zeros((len(points), 3, 3), dtype=np.float64)
    if not len(points) or min(valid.shape) < 2:
        return points[:0], gradient[:0]

    shape = np.asarray(valid.shape) - 1
    cell_valid = np.ones(shape, dtype=bool)
    for offset in _CUBE_VERTICES:
        view = tuple(slice(start, start + size) for start, size in zip(offset, shape))
        cell_valid &= valid[view]

    cells = np.column_stack(np.nonzero(cell_valid))
    mapping = np.full(valid.shape, -1, dtype=np.intp)
    mapping[tuple(points.T)] = np.arange(len(points))
    count = np.zeros(len(points), dtype=np.uint8)
    face_coefficients = (2 * _CUBE_VERTICES - 1) * (10.0 / (4.0 * np.asarray(spacing_mm)))
    for start in range(0, len(cells), _POINT_BATCH):
        check_cancelled()
        vertices = cells[start:start + _POINT_BATCH, None, :] + _CUBE_VERTICES
        samples = velocity[tuple(np.moveaxis(vertices, -1, 0))]
        cell_gradient = samples.transpose(0, 2, 1) @ face_coefficients
        for corner in range(len(_CUBE_VERTICES)):
            rows = mapping[tuple(vertices[:, corner, :].T)]
            include = rows >= 0
            gradient[rows[include]] += cell_gradient[include]
            count[rows[include]] += 1
    supported = count >= gauss_min_cells
    return points[supported], gradient[supported] / count[supported, None, None]


def select_spatial_gradient(settings=None):
    options = active_spatial_gradient(settings)
    functions = {
        "masked_fd": _lumen_gradient,
        "local_wls": _local_wls,
        "gauss": _green_gauss,
        "adaptive": _adaptive,
    }
    method = options.pop("method")
    return partial(functions[method], **options)

@dataclass
class SpatialDerivatives:
    shape: tuple
    points: np.ndarray
    gradient: np.ndarray
    laplacian_points: np.ndarray | None = None
    laplacian: np.ndarray | None = None

    def _support(self, points):
        if points is None:
            return None
        mask = np.zeros(self.shape, bool)
        mask[tuple(points.T)] = True
        return mask

    @property
    def gradient_support(self):
        return self._support(self.points)

    @property
    def laplacian_support(self):
        return self._support(self.laplacian_points)


def _centered_laplacian(velocity, valid, spacing, centers):
    support = binary_erosion(valid)
    if centers is not None:
        support &= centers
    points = np.argwhere(support)
    lap = np.zeros((len(points), 3), dtype=np.float64)
    for start in range(0, len(points), _POINT_BATCH):
        check_cancelled()
        block = slice(start, start+_POINT_BATCH)
        index = tuple(points[block].T)
        v = velocity[index].astype(float)
        for axis, h in enumerate(spacing):
            left, right = list(index), list(index)
            left[axis] = index[axis]-1
            right[axis] = index[axis]+1
            lap[block] += ((velocity[tuple(left)]-v) + (velocity[tuple(right)]-v)) * (1e4/h**2)
    return points, lap


def spatial_derivatives(velocity, valid, spacing_mm, *, settings=None, centers=None,
                        with_laplacian=False, estimate=None):
    velocity = np.asarray(velocity)
    spacing = np.asarray(spacing_mm, float).reshape(3)
    valid = np.asarray(valid, bool)
    if velocity.shape != valid.shape+(3,) or valid.ndim != 3:
        raise ValueError("Expected a velocity phase XYZ3 and a matching XYZ mask")
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError("Derivative spacing must be finite and positive")
    valid = valid & np.isfinite(velocity).all(axis=-1)
    options = active_spatial_gradient(settings)
    if estimate is None:
        estimate = select_spatial_gradient(options)
    fits_curvature = options["method"] == "adaptive" or (
        options["method"] == "local_wls" and options["wls_degree"] == 2)
    if with_laplacian and fits_curvature:
        points, grad, lap = estimate(velocity, valid, spacing, centers=centers, with_laplacian=True)
        return SpatialDerivatives(valid.shape, points, grad, points, lap)
    points, grad = estimate(velocity, valid, spacing, centers=centers)
    if not with_laplacian:
        return SpatialDerivatives(valid.shape, points, grad)
    pts, lap = _centered_laplacian(velocity, valid, spacing, centers)
    return SpatialDerivatives(valid.shape, points, grad, pts, lap)


def divergence_operator(valid, centers, spacing_mm, settings):
    options = active_spatial_gradient(settings)
    method = options.pop("method")
    pts = np.argwhere(centers)
    n = len(pts)
    rows, cols, weights = [], [], []

    def append(which, vertices, coefficients):
        indices = np.ravel_multi_index(vertices, valid.shape)
        for axis in range(3):
            w = np.broadcast_to(coefficients[axis], indices.shape)
            i, j = np.nonzero(w)
            rows.append(which[i])
            cols.append(3*indices[i, j]+axis)
            weights.append(w[i, j])

    if method in ("local_wls", "adaptive"):
        groups = (_adaptive_groups(pts, valid, spacing_mm) if method == "adaptive"
                  else _fit_groups(pts, valid, spacing_mm, **options))
        for which, vertices, slopes, _ in groups:
            append(which, vertices, slopes)
    elif method == "gauss":
        face = (2*_CUBE_VERTICES-1) * (2.5/np.asarray(spacing_mm))
        for start in range(0, n, _POINT_BATCH):
            check_cancelled()
            block = pts[start:start+_POINT_BATCH]
            cells = block[:, None, :] - _CUBE_VERTICES
            ok = np.all((cells >= 0) & (cells < np.asarray(valid.shape)-1), axis=2)
            i, j = np.nonzero(ok)
            vertices = (cells[i, j, None, :] + _CUBE_VERTICES).transpose(2, 0, 1)
            good = valid[tuple(vertices)].all(axis=1)
            i = i[good]
            count = np.bincount(i, minlength=len(block))
            include = count[i] >= options["gauss_min_cells"]
            append(start+i[include], tuple(vertices[:, good][:, include]),
                   face.T[:, None, :]/count[i[include]][None, :, None])
    else:
        for axis, h in enumerate(spacing_mm):
            offsets = np.arange(-2, 3)
            loc = pts[:, axis, None] + offsets
            indices = list(pts.T[:, :, None])
            indices[axis] = np.clip(loc, 0, valid.shape[axis]-1)
            indices = tuple(np.broadcast_arrays(*indices))
            ok = (loc >= 0) & (loc < valid.shape[axis]) & valid[indices]
            w = np.zeros((n,5))
            central = ok[:,1] & ok[:,3]
            w[central] = [0,-.5,0,.5,0]
            if options["center_order"] == 4:
                w[ok.all(axis=1)] = np.array([1,-8,0,8,-1])/12
            for sign in (-1,1):
                edge = ~central & ok[:,2+sign]
                if options["boundary_order"] == 2:
                    edge &= ok[:,2+2*sign]
                    w[edge, ::sign] = sign*np.array([0,0,-1.5,2,-.5])
                else:
                    w[edge, ::sign] = sign*np.array([0,0,-1,1,0])
            i,j = np.nonzero(w)
            rows.append(i)
            cols.append(3*np.ravel_multi_index(tuple(a[i,j] for a in indices),valid.shape)+axis)
            weights.append(w[i,j]*(10/h))
    if not rows:
        return csr_matrix((n,3*valid.size))
    return csr_matrix((np.concatenate(weights), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(n, 3*valid.size))
