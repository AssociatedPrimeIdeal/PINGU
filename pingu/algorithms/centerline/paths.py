import os

from scipy.ndimage import distance_transform_edt, gaussian_filter1d, map_coordinates
from scipy.signal import savgol_filter
import numpy as np

from pingu.core.plane_rules import smoothing_options
from pingu.runtime.tasks import check_cancelled


def _vector_orientation_text(vec):
    vec = np.asarray(vec, dtype=float).reshape(3)
    n = np.linalg.norm(vec)
    if n <= 1e-12:
        return ""
    v = vec / n
    axis_names = ["LR", "AP", "HF"]
    idx = int(np.argmax(np.abs(v)))
    sign = "+" if v[idx] >= 0 else "-"
    return f"{axis_names[idx]}{sign}"


def _path_cumulative_distance(path_points):
    pts = np.asarray(path_points, dtype=float).reshape(-1, 3)
    if len(pts) == 0:
        return np.zeros(0, dtype=float)
    if len(pts) == 1:
        return np.zeros(1, dtype=float)
    seglens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(seglens)])


def _path_point_at_distance(path_points, distance):
    pts = np.asarray(path_points, dtype=float).reshape(-1, 3)
    cum = _path_cumulative_distance(pts)
    if len(pts) == 0:
        return np.zeros(3, dtype=float), 0, 0.0, cum
    if len(pts) == 1 or len(cum) <= 1 or float(cum[-1]) <= 1e-12:
        return pts[0].copy(), 0, 0.0, cum
    d = float(np.clip(float(distance), 0.0, float(cum[-1])))
    j = int(np.searchsorted(cum, d, side="right") - 1)
    j = min(max(0, j), len(pts) - 2)
    seg = pts[j + 1] - pts[j]
    seglen = float(np.linalg.norm(seg))
    if seglen <= 1e-12:
        alpha = 0.0
        point = pts[j].copy()
    else:
        alpha = float(np.clip((d - float(cum[j])) / seglen, 0.0, 1.0))
        point = pts[j] + alpha * seg
    return point.astype(float), int(j), float(alpha), cum


def _path_tangent_from_segment(path_points, seg_idx):
    pts = np.asarray(path_points, dtype=float).reshape(-1, 3)
    N = len(pts)
    if N < 2:
        return np.zeros(3, dtype=float), "degenerate", 0, 0
    seg_idx = min(max(0, int(seg_idx)), N - 2)
    i0 = max(0, seg_idx - 1)
    i1 = min(N - 1, seg_idx + 2)
    if i0 >= i1:
        i0 = max(0, seg_idx)
        i1 = min(N - 1, seg_idx + 1)
        if i0 >= i1:
            return np.zeros(3, dtype=float), "degenerate", i0, i1
    t = pts[i1] - pts[i0]
    n = float(np.linalg.norm(t))
    if n < 1e-12:
        return np.zeros(3, dtype=float), "degenerate", i0, i1
    source = "local" if (seg_idx > 0 and seg_idx < N - 2) else "endpoint"
    return (t / n).astype(float), source, int(i0), int(i1)


def _project_point_to_path(path_points, query_point):
    pts = np.asarray(path_points, dtype=float).reshape(-1, 3)
    q = np.asarray(query_point, dtype=float).reshape(3)
    cum = _path_cumulative_distance(pts)
    if len(pts) == 0:
        return np.zeros(3, dtype=float), 0, 0.0, 0.0, float("inf"), cum
    if len(pts) == 1:
        err = float(np.linalg.norm(pts[0] - q))
        return pts[0].copy(), 0, 0.0, 0.0, err, cum

    seg = pts[1:] - pts[:-1]
    seglen = np.linalg.norm(seg, axis=1)
    seglen2 = seglen * seglen
    valid = seglen2 > 1e-12
    if np.any(valid):
        base = pts[:-1][valid]
        direction = seg[valid]
        alpha = np.sum((q.reshape(1, 3) - base) * direction, axis=1) / seglen2[valid]
        alpha = np.clip(alpha, 0.0, 1.0)
        proj = base + alpha[:, None] * direction
        d2 = np.sum((proj - q.reshape(1, 3)) ** 2, axis=1)
        best_local = int(np.argmin(d2))
        seg_ids = np.nonzero(valid)[0]
        seg_idx = int(seg_ids[best_local])
        a = float(alpha[best_local])
        point = proj[best_local]
        distance = float(cum[seg_idx] + a * seglen[seg_idx])
        err = float(np.linalg.norm(point - q))
        return point.astype(float), int(seg_idx), float(a), distance, err, cum

    idx = int(np.argmin(np.linalg.norm(pts - q.reshape(1, 3), axis=1)))
    point = pts[idx].copy()
    if idx >= len(pts) - 1:
        seg_idx = max(0, len(pts) - 2)
        a = 1.0
    else:
        seg_idx = idx
        a = 0.0
    distance = float(cum[idx]) if len(cum) > idx else 0.0
    err = float(np.linalg.norm(point - q))
    return point.astype(float), int(seg_idx), float(a), distance, err, cum


def _determine_plane_forward(plane, path_points, path_info, eps=0.1):
    sign, source, tangent, cosine = _automatic_plane_forward(plane, path_points, path_info, eps)
    if (getattr(plane, "placement", {}) or {}).get("reverse_forward"):
        return -sign, "reversed_" + source, tangent, cosine
    return sign, source, tangent, cosine


def _automatic_plane_forward(plane, path_points, path_info, eps):
    center = np.asarray(getattr(plane, "center", [0.0, 0.0, 0.0]), dtype=float).reshape(3)
    normal = np.asarray(getattr(plane, "normal", [1.0, 0.0, 0.0]), dtype=float).reshape(3)
    n_mag = float(np.linalg.norm(normal))
    if n_mag > 1e-12:
        normal = normal / n_mag
    else:
        normal = np.zeros(3, dtype=float)

    pp = np.asarray(path_points, dtype=float).reshape(-1, 3) if path_points is not None else np.empty((0, 3), dtype=float)
    local_t = np.zeros(3, dtype=float)
    local_src = "none"
    cos_local = 0.0

    if len(pp) >= 2:
        seglens = np.linalg.norm(np.diff(pp, axis=0), axis=1)
        pos = seglens[seglens > 1e-12]
        seg_step = float(np.median(pos)) if len(pos) else 0.0
        tol = max(1.0, 2.0 * seg_step)

        try:
            qd = float(getattr(plane, "distance", None))
        except (TypeError, ValueError):
            qd = None

        tan_d = np.zeros(3, dtype=float)
        cos_d = 0.0
        err_d = float("inf")
        src_d = "none"
        if qd is not None and np.isfinite(qd):
            pt_d, seg_d, _alpha_d, _cum_d = _path_point_at_distance(pp, qd)
            err_d = float(np.linalg.norm(pt_d - center))
            tan_d, src_d, _i0_d, _i1_d = _path_tangent_from_segment(pp, seg_d)
            cos_d = float(np.dot(normal, tan_d)) if np.linalg.norm(tan_d) > 0 else 0.0
        else:
            qd = None

        _pt_p, seg_p, _alpha_p, _dist_p, err_p, _cum_p = _project_point_to_path(pp, center)
        tan_p, src_p, _i0_p, _i1_p = _path_tangent_from_segment(pp, seg_p)
        cos_p = float(np.dot(normal, tan_p)) if np.linalg.norm(tan_p) > 0 else 0.0

        if qd is not None and np.isfinite(err_d) and err_d <= max(tol, err_p + tol):
            local_t = tan_d
            local_src = str(src_d) if src_d != "degenerate" else "none"
            cos_local = float(cos_d)
        else:
            local_t = tan_p
            local_src = str(src_p) if src_p != "degenerate" else "none"
            cos_local = float(cos_p)

    fallback = np.zeros(3, dtype=float)
    if path_info is not None and 0 <= int(getattr(plane, "path_index", -1)) < len(path_info):
        info = path_info[int(getattr(plane, "path_index", -1))]
        sp = np.asarray(info.get("start_point", [0.0, 0.0, 0.0]), dtype=float).reshape(3)
        ep = np.asarray(info.get("end_point", [0.0, 0.0, 0.0]), dtype=float).reshape(3)
        fallback = ep - sp
    if np.linalg.norm(fallback) < 1e-12 and len(pp) >= 2:
        fallback = pp[-1] - pp[0]
    fb_mag = float(np.linalg.norm(fallback))
    if fb_mag > 1e-12:
        fb_unit = fallback / fb_mag
        cos_fb = float(np.dot(normal, fb_unit))
    else:
        fb_unit = np.zeros(3, dtype=float)
        cos_fb = 0.0

    if local_src != "none" and abs(cos_local) >= float(eps):
        return 1 if cos_local >= 0 else -1, "flow_tangent", local_t, float(cos_local)
    if fb_mag > 1e-12:
        if local_src != "none":
            return 1 if cos_fb >= 0 else -1, "geometry_fallback", local_t, float(cos_local)
        return 1 if cos_fb >= 0 else -1, "geometry_fallback", fb_unit, float(cos_fb)
    return 1, "none", local_t, float(cos_local)


def smooth_path_savgol(points, window=15, polyorder=3):
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    n = len(pts)
    if n <= polyorder:
        return pts.copy()
    w = int(window)
    if w % 2 == 0:
        w += 1
    w = min(w, n if n % 2 == 1 else max(1, n - 1))
    if w <= polyorder:
        return pts.copy()
    out = np.zeros_like(pts, dtype=float)
    for dim in range(3):
        out[:, dim] = savgol_filter(pts[:, dim], w, polyorder)
    out[0] = pts[0]
    out[-1] = pts[-1]
    return out


def inter_points(points, time=100):
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    if len(pts) <= 2:
        return pts
    x = np.arange(len(pts))
    fine_x = np.linspace(0, len(pts) - 1, num=max(len(pts) * time, len(pts)))
    return np.stack([np.interp(fine_x, x, pts[:, k]) for k in range(3)], axis=1)


class PathSmoothingContext:

    def __init__(self, mask, spacing=(1, 1, 1), origin=(0, 0, 0)):
        mask = np.asarray(mask, dtype=bool)
        self.spacing = np.asarray(spacing, dtype=float).reshape(3)
        self.origin = np.asarray(origin, dtype=float).reshape(3)
        if mask.ndim != 3 or np.any(~np.isfinite(self.spacing)) or np.any(self.spacing <= 0):
            raise ValueError('Path smoothing needs a 3-D mask and positive physical spacing')
        bounds = [np.flatnonzero(np.any(mask, axis=tuple(k for k in range(3) if k != axis)))
                  for axis in range(3)]
        if not all(len(axis) for axis in bounds):
            self.mask = np.zeros((3, 3, 3), dtype=np.uint8)
        else:
            lower = np.array([axis[0] for axis in bounds])
            upper = np.array([axis[-1]+1 for axis in bounds])
            local = mask[tuple(slice(int(lo), int(hi)) for lo, hi in zip(lower, upper))]
            self.mask = np.pad(local.astype(np.uint8), 1)
            self.origin = self.origin+(lower-1)*self.spacing
        self._radius = None

    def radii(self, points):
        if self._radius is None:
            check_cancelled()
            self._radius = distance_transform_edt(self.mask, sampling=self.spacing)
        coordinates = ((np.asarray(points)-self.origin)/self.spacing).T
        return map_coordinates(self._radius, coordinates, order=1, mode='constant', cval=0., prefilter=False)

    def contains(self, points):
        coordinates = ((np.asarray(points)-self.origin)/self.spacing).T
        return map_coordinates(self.mask, coordinates, order=0, mode='constant', cval=0, prefilter=False) > 0

    def constrain(self, source, delta):
        count = max(10, int(np.ceil(np.max(np.linalg.norm(delta, axis=1), initial=0.) /
                                    (0.25*float(np.min(self.spacing))))))
        alive = self.contains(source)
        fraction = np.zeros(len(source), dtype=float)
        for index in range(1, count+1):
            alive &= self.contains(source+(index/count)*delta)
            fraction[alive] = index/count
        return source+fraction[:, None]*delta, fraction


def _uniform_path(points, step):
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    if len(points) < 2:
        return points.copy(), np.zeros(len(points))
    if not np.all(np.isfinite(points)):
        raise ValueError('Centerline coordinates must be finite')
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    keep = np.r_[True, np.diff(arc) > 1e-10]
    points, arc = points[keep], arc[keep]
    if len(points) < 2:
        return points.copy(), np.zeros(len(points))
    distances = np.linspace(0., arc[-1], int(np.ceil(arc[-1]/step))+1)
    return np.column_stack([np.interp(distances, arc, points[:, k]) for k in range(3)]), distances


def _fit_batch(points, arc, radii, radius_factor, backend):
    xp, selected, fallback = np, 'cpu', None
    if backend == 'gpu':
        try:
            if os.name == 'nt':
                import torch
            import cupy as cp
            if cp.cuda.runtime.getDeviceCount() < 1:
                raise RuntimeError('No CUDA device')
            xp, selected = cp, 'gpu'
        except Exception as error:
            fallback = f'{type(error).__name__}: {error}'
    half = np.maximum(radius_factor*radii, 1e-8)
    sample_step = np.minimum(.5, np.maximum(radii/5., 1e-4))
    sizes = np.maximum(5, (2*half/sample_step).astype(int)+1)
    delta = np.zeros_like(points)
    xp_arc, xp_points = xp.asarray(arc), xp.asarray(points)
    try:
        for count in np.unique(sizes):
            indices = np.flatnonzero(sizes == count)
            batch_size = max(1, 262144//int(count))
            for first in range(0, len(indices), batch_size):
                check_cancelled()
                ids = indices[first:first+batch_size]
                target, width = xp.asarray(arc[ids]), xp.asarray(half[ids])
                lower, upper = xp.maximum(0., target-width), xp.minimum(arc[-1], target+width)
                samples = lower[:, None]+(upper-lower)[:, None]*xp.linspace(0., 1., int(count))
                offset = samples-target[:, None]
                u = offset/width[:, None]
                weights = xp.maximum(1.-xp.abs(u)**3, 1e-12)**3
                v = offset/xp.minimum(width, arc[-1])[:, None]
                design = xp.stack((xp.ones_like(v), v, v*v), axis=-1)
                locations = xp.stack([xp.interp(samples, xp_arc, xp_points[:, k]) for k in range(3)], axis=-1)
                locations -= xp.asarray(points[ids])[:, None, :]
                normal = xp.einsum('nmi,nmj,nm->nij', design, design, weights)
                right = xp.einsum('nmi,nmc,nm->nic', design, locations, weights)
                coefficients = xp.linalg.solve(normal, right)
                output = coefficients[:, 0, :]
                delta[ids] = output if xp is np else xp.asnumpy(output)
        if not np.all(np.isfinite(delta)):
            raise FloatingPointError('Nonfinite local quadratic fit')
    except Exception as error:
        if selected != 'gpu':
            raise
        delta, selected, _ = _fit_batch(points, arc, radii, radius_factor, 'cpu')
        fallback = f'{type(error).__name__}: {error}'
    return delta, selected, fallback


def prepare_centerline(points, *, context=None, smoothing_window=15,
                       smoothing_polyorder=2, inter_time=10, **options):
    options = smoothing_options(options)
    method = options['smoothing_method']
    report = dict(options, endpoint_displacement_mm=0., constrained_samples=0)
    if method != 'radius_adaptive':
        source = inter_points(points, time=inter_time)
        smooth = (smooth_path_savgol(source, smoothing_window, smoothing_polyorder)
                  if method == 'savgol' else source.copy())
        report.update(backend='cpu', samples=len(source))
        return source, smooth, report
    source, arc = _uniform_path(points, options['smoothing_sample_step_mm'])
    report['samples'] = len(source)
    if len(source) < 3 or arc[-1] <= 1e-10:
        report['backend'] = 'identity'
        return source, source.copy(), report
    if context is None:
        report.update(backend='identity', lumen_guard=False, reason='segmentation_unavailable')
        return source, source.copy(), report
    radii = np.maximum(context.radii(source), .5)
    report['outside_source_samples'] = int(np.count_nonzero(~context.contains(source)))
    sigma = options['smoothing_radius_sigma_mm']
    if sigma > 0:
        radii = gaussian_filter1d(radii, sigma/max(arc[1]-arc[0], 1e-8), mode='nearest')
    delta, selected, fallback = _fit_batch(source, arc, radii, options['smoothing_radius_factor'], options['smoothing_backend'])
    proposed = np.linalg.norm(delta, axis=1)
    cap = options['smoothing_max_displacement_ratio']*radii
    delta *= np.minimum(1., cap/np.maximum(proposed, 1e-12))[:, None]
    delta[[0, -1]] = 0.
    if context is not None:
        smooth, fraction = context.constrain(source, delta)
        report['constrained_samples'] = int(np.count_nonzero(fraction < 1.))
    else:
        smooth = source+delta
    smooth[[0, -1]] = source[[0, -1]]
    report.update(backend=selected, lumen_guard=context is not None,
                  outside_fitted_samples=int(np.count_nonzero(~context.contains(smooth))),
                  p95_displacement_mm=float(np.percentile(np.linalg.norm(smooth-source, axis=1), 95)),
                  max_displacement_mm=float(np.max(np.linalg.norm(smooth-source, axis=1), initial=0.)))
    if fallback:
        report['backend_fallback'] = fallback
    return source, smooth, report
