import numpy as np
import pyvista as pv
from scipy import ndimage as ndi

from pingu.core.models import DEFAULT_WSS_STEPS
from pingu.runtime.tasks import check_cancelled, report_progress
from .boundary import extend_tensor
from .sampling import _build_mask_phase_lookup
from .wss import _prepare_wss_wall


def _sample(values, points, order=1):
    return ndi.map_coordinates(values, points.T, order=order, mode="constant", cval=np.nan)


def _prepare(mask, spacing, origin, pitch, steps, iterations):
    if not np.any(mask):
        return None
    lo, hi = np.array([(a.min(), a.max()) for a in np.nonzero(mask)]).T
    region = tuple(slice(a, b+1) for a, b in zip(lo, hi))
    pad = 3
    m = np.pad(mask[region].astype(np.float32), pad)
    base = origin + (lo-pad)*spacing
    if steps["surface"] == "laplacian":
        grid = pv.ImageData(dimensions=m.shape, spacing=spacing, origin=base)
        grid["lumen"] = m.ravel(order="F")
        wall = grid.contour([.5], scalars="lumen")
        wall.clear_data()
        if iterations:
            wall = wall.smooth(n_iter=int(iterations), relaxation_factor=.1, boundary_smoothing=False)
    elif steps["surface"] == "sdf_taubin":
        wall, _ = _prepare_wss_wall(mask, spacing, origin, iterations, voxel_centered=True)
    else:
        raise ValueError("Unknown wall reconstruction")
    if not wall.n_points:
        return None
    p = np.asarray(wall.points, float)
    x = (p-base)/spacing
    if steps["normal"] == "mask_gradient":
        blur = ndi.gaussian_filter(m, float(steps["normal_sigma"])*min(spacing)/spacing, mode="constant")
        n = np.column_stack([_sample(d, x) for d in np.gradient(blur, *spacing)])
    elif steps["normal"] == "mesh":
        wall.compute_normals(inplace=True, consistent_normals=True, auto_orient_normals=True)
        n = -np.asarray(wall.point_normals, float)
    else:
        raise ValueError("Unknown wall normal")
    n /= np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))
    ray = n / spacing
    step = min(spacing)*.25
    flip = _sample(m, x+step*ray) < _sample(m, x-step*ray)
    n[flip] *= -1
    ray[flip] *= -1
    wall.point_data["Normals"] = n
    wall.point_data["wss_normal_flipped"] = flip.astype(np.uint8)
    valid = np.linalg.norm(n, axis=1) > .5
    if steps["derivative"] == "spatial_gradient":
        return wall, n, valid, None, None
    count = {"quadratic": 2, "quadratic_ls": 3, "quintic": 5}[steps["derivative"]]
    h = np.linalg.norm(n*pitch, axis=1)*float(steps["factor"])
    if steps["sampling"] == "fixed":
        h[:] = float(steps["fixed_mm"])
    elif steps["sampling"] not in ("voxel", "diameter"):
        raise ValueError("Unknown wall sampling distance")
    bound = np.linalg.norm(np.array(m.shape)*spacing) if steps["sampling"] == "diameter" else (count+1)*h.max()
    depth = np.full(len(n), bound)
    active = np.flatnonzero(valid)
    for distance in np.arange(step, bound+step, step):
        if not len(active):
            break
        check_cancelled()
        inside = _sample(m, x[active]+distance*ray[active]) >= .5
        depth[active[~inside]] = distance-.5*step
        active = active[inside]
    if steps["sampling"] == "diameter":
        h = depth*float(steps["factor"])/6
    if steps["limit_depth"]:
        h = np.minimum(h, depth/(count+1))
    valid &= (h > 0) & (count*h < depth) & (depth >= 1.2*np.linalg.norm(n*pitch, axis=1))
    probes = [(p+j*h[:, None]*n-origin)/pitch for j in range(1, count+1)]
    return wall, n, valid, h, probes


def _profile(velocity, mask, probes, steps):
    kind = steps["interpolation"]
    if kind not in ("linear", "masked_linear", "cubic"):
        raise ValueError("Unknown wall interpolation")
    count = len(probes)
    xyz = np.concatenate(probes)
    if kind == "masked_linear":
        denominator = _sample(mask.astype(np.float32), xyz)
        velocity = np.where(mask[..., None], velocity, 0.)
    samples = np.column_stack([_sample(velocity[..., j].astype(np.float32, copy=False), xyz,
                                         3 if kind == "cubic" else 1) for j in range(3)])
    if kind == "masked_linear":
        samples /= np.where(denominator > .5, denominator, np.nan)[:, None]
    j = np.arange(1., count+1)
    degree = 5 if count == 5 else 2
    weights = np.linalg.pinv(j[:, None]**np.arange(1, degree+1))[0]
    return np.einsum("i,ijk->jk", weights, samples.reshape(count, -1, 3))


def _wall_tensor(raw, x, pitch, method):
    points, tensor = raw
    if method != "normalized":
        return extend_tensor(points, tensor, x, pitch, method, radius=1.5)
    if not len(points):
        return np.full((len(x), 3, 3), np.nan)
    lower = points.min(axis=0)-1
    field = np.zeros(points.max(axis=0)-lower+2, dtype=float)
    index = tuple((points-lower).T)
    field[index] = 1.
    den = _sample(field, x-lower)
    out = np.empty((len(x), 3, 3))
    for i, j in np.ndindex(3, 3):
        field[index] = tensor[:, i, j]
        out[:, i, j] = _sample(field, x-lower)/np.where(den > .05, den, np.nan)
    return out


class WallPhases:
    def __init__(self, mask, spacing, flow, lumen, pitch, origin, steps, iterations, viscosity):
        self.mask, self.flow, self.lumen = mask, np.asarray(flow), lumen
        self.spacing, self.pitch, self.origin = (np.asarray(a, float) for a in (spacing, pitch, origin))
        self.steps = {**DEFAULT_WSS_STEPS, **steps}
        self.iterations, self.mu = iterations, float(viscosity)*.001
        if self.mu < 0 or not np.isfinite(self.mu) or self.iterations < 0:
            raise ValueError("Invalid viscosity or surface smoothing")
        self.lookup = _build_mask_phase_lookup(mask)
        self.cache = {}
        self.last_phase = {rep: t for t, rep in enumerate(self.lookup)}
        if len(self.lookup) == 1:
            self.last_phase[0] = flow.shape[3]-1
        self.surfaces = [None]*flow.shape[3]
        self.volume = np.zeros(flow.shape[:4], dtype=np.float32)

    def phase(self, t, raw=None):
        report_progress({"stage":"wss", "current":t, "total":len(self.surfaces),
                         "message":f"Computing WSS phase {t+1}/{len(self.surfaces)}"})
        rep = self.lookup[t if len(self.lookup) > 1 else 0]
        if rep not in self.cache:
            self.cache[rep] = _prepare(self.mask[..., rep], self.spacing, self.origin, self.pitch,
                                       self.steps, self.iterations)
        if self.cache[rep] is None:
            return
        wall, n, valid, h, probes = self.cache[rep]
        if self.last_phase[rep] == t:
            self.cache.pop(rep)
        surf = wall.copy(deep=True)
        xyz = (np.asarray(surf.points, float)-self.origin)/self.pitch
        if raw is None:
            v = self.flow[..., t, :]
            mask = self.lumen[..., t if self.lumen.shape[3] > 1 else 0]
            slope = _profile(v, mask, probes, self.steps)
            vector = slope*(10./np.maximum(h[:, None], 1e-12))
            surf["wss_sample_distance_mm"] = np.where(valid, h, np.nan)
        else:
            g = _wall_tensor(raw, xyz, self.pitch, self.steps["gradient_sampling"])
            vector = np.einsum("ijk,ik->ij", g+g.swapaxes(-1, -2), n)
            surf["wss_sample_distance_mm"] = np.full(len(xyz), np.nan)
        vec = self.mu*(vector-n*(vector*n).sum(axis=1, keepdims=True))
        ok = valid & np.isfinite(vec).all(axis=1)
        vec[~ok] = np.nan
        surf["wss_sample_distance_mm"][~ok] = np.nan
        surf["wss_valid"] = ok.astype(np.uint8)
        surf["wss_vectors"] = vec
        surf["wss"] = np.linalg.norm(vec, axis=1)
        self.surfaces[t] = surf
        vox = np.rint(xyz).astype(int)
        inside = ((vox >= 0) & (vox < self.volume.shape[:3])).all(1)
        target = self.volume[..., t]
        target[tuple(vox[inside & ~ok].T)] = np.nan
        np.fmax.at(target, tuple(vox[inside & ok].T), surf["wss"][inside & ok])

    def result(self):
        return dict(wss_surfaces=self.surfaces, wss_volume=self.volume)
