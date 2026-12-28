from itertools import product

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from pingu.runtime.tasks import check_cancelled


def extend_tensor(points, tensors, queries, spacing, mode, neighbors=24, radius=1.8):
    result = np.full((len(queries), 3, 3), np.nan)
    k = min(int(neighbors), len(points)) if mode == "local" else 1
    if not len(points) or (mode == "local" and k < 4):
        return result
    tree = cKDTree(points*spacing)
    for start in range(0, len(queries), 8192):
        check_cancelled()
        q = queries[start:start+8192]
        dist, idx = tree.query(q*spacing, k=k)
        if mode == "nearest":
            ok = dist <= radius*spacing.max()
            result[start+np.flatnonzero(ok)] = tensors[idx[ok]]
            continue
        if mode != "local":
            raise ValueError("Unknown tensor interpolation")
        w = (1+(dist/spacing.mean())**2)**(-.75)
        design = np.concatenate([np.ones((*idx.shape, 1)), points[idx]-q[:, None]], axis=2)
        design *= w[..., None]
        ok = ((dist[:, 0] <= radius*spacing.max()) & (dist[:, -1] <= 4.5*spacing.max())
              & (np.linalg.cond(design) < 40))
        weights = np.linalg.pinv(design[ok], rcond=1e-9)[:, 0]*w[ok]
        result[start+np.flatnonzero(ok)] = np.einsum("ij,ijab->iab", weights, tensors[idx[ok]])
    return result


def partial_volume(lumen):
    core = ndi.binary_erosion(lumen, np.ones((3, 3, 3)))
    out = core.astype(np.float32)
    border = np.argwhere(ndi.binary_dilation(lumen, np.ones((3, 3, 3))) & ~core)
    src = np.pad(lumen.astype(np.float32), 1)
    fraction = np.zeros(len(border))
    for delta in product((np.arange(4)+.5)/4-.5, repeat=3):
        fraction += ndi.map_coordinates(src, (border+1+delta).T, order=1) >= .5
    out[tuple(border.T)] = fraction/64
    return out


def integration_samples(points, strain, lumen, spacing, options):
    region, mode = options.get("region", "all"), options.get("boundary", "exclude")
    weight = options.get("weight", "binary")
    if region not in ("all", "interior") or mode not in ("exclude", "nearest", "local"):
        raise ValueError("Unknown integration region or boundary treatment")
    if weight not in ("binary", "partial") or not 4 <= int(options.get("neighbors", 24)) <= 128:
        raise ValueError("Check volume weighting and neighborhood size")
    if region == "interior":
        keep = ndi.binary_erosion(lumen)[tuple(points.T)]
        points, strain = points[keep], strain[keep]
    weights = partial_volume(lumen) if weight == "partial" else lumen
    total = float(weights.sum())
    direct = float(weights[tuple(points.T)].sum())
    if mode != "exclude" and len(points):
        missing = weights > 0
        missing[tuple(points.T)] = False
        queries = np.argwhere(missing)
        values = extend_tensor(points, strain, queries, spacing, mode, options.get("neighbors", 24))
        valid = np.isfinite(values).all(axis=(1, 2))
        points = np.concatenate([points, queries[valid]])
        strain = np.concatenate([strain, values[valid]])
    w = weights[tuple(points.T)]
    return points[w > 0], strain[w > 0], w[w > 0], direct/total if total else 0.
