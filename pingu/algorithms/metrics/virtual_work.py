import numpy as np

from pingu.gradient_config import active_spatial_gradient

from .pressure import spatial_momentum
from .spatial_gradient import spatial_derivatives


def _boundary_curvature(velocity, valid, spacing, points):
    keep = np.ones(len(points), bool)
    lap = np.zeros((len(points), 3))
    for axis, h in enumerate(spacing):
        line = points[:, axis, None] + np.arange(-2, 3)
        index = list(points.T[:, :, None])
        index[axis] = np.clip(line, 0, valid.shape[axis] - 1)
        index = tuple(np.broadcast_arrays(*index))
        ok = (line >= 0) & (line < valid.shape[axis]) & valid[index]
        center = ok[:, 1] & ok[:, 3]
        forward = ok[:, 3] & ok[:, 4]
        backward = ok[:, 1] & ok[:, 0]
        keep &= center | forward | backward
        rows = np.flatnonzero(keep)
        middle = np.where(center, 2, np.where(forward, 3, 1))[rows]

        def sample(offset):
            return velocity[tuple(a[rows, middle + offset] for a in index)].astype(float)

        lap[rows] += (sample(-1) - 2*sample(0) + sample(1)) * (1e4 / h**2)
    return points[keep], lap[keep]


def strong_momentum(velocity, valid, spacing, centers, rho, mu, settings):
    options = active_spatial_gradient(settings)
    fd = options["method"] == "masked_fd"
    derivatives = spatial_derivatives(velocity, valid, spacing, centers=centers,
                                       settings=options, with_laplacian=not fd)
    if fd:
        derivatives.laplacian_points, derivatives.laplacian = _boundary_curvature(
            velocity, valid, spacing, derivatives.points)
    return spatial_momentum(derivatives, velocity, rho, mu, True)


def weak_gradients(velocity, valid, spacing, centers, settings):
    options = active_spatial_gradient(settings)
    primary = spatial_derivatives(velocity, valid, spacing, centers=centers, settings=options)
    points, gradients = [primary.points], [primary.gradient]
    fallbacks = []
    if options["method"] == "adaptive":
        fallbacks = [dict(method="local_wls", wls_degree=1, wls_radius=r) for r in (1, 2)]
    elif options["method"] == "masked_fd" and options["boundary_order"] == 2:
        fallbacks = [dict(options, boundary_order=1)]
    remaining = centers & ~primary.gradient_support
    for fallback in fallbacks:
        if not remaining.any():
            break
        edge = spatial_derivatives(velocity, valid, spacing, centers=remaining, settings=fallback)
        points.append(edge.points)
        gradients.append(edge.gradient)
        remaining[tuple(edge.points.T)] = False
    if len(points) == 1:
        return primary.points, primary.gradient
    return np.concatenate(points), np.concatenate(gradients)


def weak_drop(velocity, acceleration, gradient, rho, mu, cache):
    momentum = acceleration + np.einsum('nij,nj->ni', gradient, velocity)
    inertial = rho * np.sum(momentum * cache['weights'])
    viscous = mu * np.sum(gradient * cache['weight_gradient'])
    return float(inertial + viscous)


def build_weak_weights(support, ds, cache):
    lookup = np.full(support.shape, -1, dtype=np.intp)
    lookup[support] = np.arange(support.sum())
    low, high = (lookup[cache[side][:3]] for side in ('left', 'right'))
    axis = cache['left'][3]
    weight = np.zeros((support.sum(), 3))
    for cell in (low, high):
        np.add.at(weight, (cell, axis), -.5*cache['work'])

    gradient = np.zeros((len(weight), 3, 3))
    degree = np.zeros((len(weight), 3), dtype=np.int8)
    for cell in (low, high):
        np.add.at(degree, (cell, axis), 1)
    trace = (weight[low] / degree[low, axis, None]
             + weight[high] / degree[high, axis, None]) / ds[axis, None]
    np.add.at(gradient, (low, slice(None), axis), trace)
    np.add.at(gradient, (high, slice(None), axis), -trace)
    cache.update(weights=weight, weight_gradient=gradient)
