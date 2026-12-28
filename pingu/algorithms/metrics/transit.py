import numpy as np


def joint_arrival_ms(wave, rr, wrap=True):
    y = np.asarray(wave, float).reshape(-1)
    if len(y) < 3 or not np.isfinite(y).all():
        return None
    peak = int(np.argmax(y))
    start = peak - len(y)//2
    if not wrap:
        start = max(0, start)
    segment = y[np.arange(start, peak+1) % len(y)]
    if np.ptp(segment) < 1e-10:
        return None
    norm = (segment-segment.min()) / np.ptp(segment)
    times = []
    for height in np.linspace(.2, .8, 7):
        i = np.flatnonzero(norm < height)[-1]
        times.append(start + i + (height-norm[i])/(norm[i+1]-norm[i]))
    return float(np.mean(times) % len(y) * rr / len(y))


def labels_on_path(points, labels, spacing, origin):
    vox = np.rint((points-origin)/spacing).astype(int)
    inside = ((vox >= 0) & (vox < labels.shape)).all(axis=1)
    return labels[tuple(vox[inside].T)]


def resolve_path(paths, index, labels, spacing, origin):
    if paths is None or not 0 <= index < len(paths):
        raise ValueError("Choose an existing centerline path for PWV.")
    path = np.asarray(paths[index], float).reshape(-1, 3)
    if len(path) < 2 or not np.isfinite(path).all():
        raise ValueError("PWV requires a finite centerline with at least two points.")
    path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-8]]
    if len(path) < 2:
        raise ValueError("Selected PWV path has zero length.")
    ids = np.unique(labels_on_path(path, labels, spacing, origin))
    return path, ids[ids > 0].astype(int).tolist()


def ordered_route(points, labels, spacing, origin, order):
    values = labels_on_path(points, labels, spacing, origin)
    values = values[values > 0]
    runs = [int(x) for i, x in enumerate(values) if not i or x != values[i-1]]
    if runs == list(order):
        return points
    if runs == list(reversed(order)):
        return points[::-1]
    return None


def connected_path(paths, node_paths, indices):
    indices = [int(i) for i in indices]
    if len(indices) < 2 or len(set(indices)) != len(indices):
        raise ValueError("Select at least two distinct paths.")
    endpoints, segments, interior = {}, {}, set()
    for i in sorted(indices):
        if paths is None or node_paths is None or not 0 <= i < min(len(paths), len(node_paths)):
            raise ValueError("Regenerate the graph to identify shared path endpoints.")
        nodes = list(map(int, node_paths[i]))
        if len(nodes) < 2 or min(nodes) < 0 or len(set(nodes)) != len(nodes):
            raise ValueError(f"Path {i} is incomplete or has a loop.")
        p = np.asarray(paths[i], float).reshape(-1, 3)
        if len(p) < 2 or not np.isfinite(p).all():
            raise ValueError(f"Path {i} has invalid geometry.")
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-8]]
        if len(p) < 2:
            raise ValueError(f"Path {i} has zero length.")
        if interior.intersection(nodes) or set(nodes[1:-1]).intersection(endpoints):
            raise ValueError("Selected paths overlap at an interior node.")
        interior.update(nodes[1:-1])
        for node in (nodes[0], nodes[-1]):
            endpoints.setdefault(node, []).append(i)
            if len(endpoints[node]) > 2:
                raise ValueError("Selection branches. Keep only two arms at each junction.")
        segments[i] = nodes[0], nodes[-1], p, np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    ends = sorted(node for node, links in endpoints.items() if len(links) == 1)
    if not ends:
        raise ValueError("Closed loop. Select a route with two distinct ends.")
    if len(ends) != 2:
        raise ValueError("Paths are disconnected. Select the missing connecting segments.")
    current = ends[0]
    visited = set()
    route = []
    while True:
        links = [i for i in endpoints[current] if i not in visited]
        if not links:
            break
        i = links[0]
        visited.add(i)
        start, end, p, length = segments[i]
        route.append((i, current == end))
        current = end if current == start else start
    if current != ends[1] or len(visited) != len(indices):
        raise ValueError("Paths include a disconnected component or loop.")
    score = sum((-1 if reverse else 1)*segments[i][3] for i, reverse in route)
    if score < 0:
        route = [(i, not reverse) for i, reverse in reversed(route)]
    pieces, spans = [], []
    distance = 0.
    for i, reverse in route:
        start, end, p, length = segments[i]
        if reverse:
            p = p[::-1]
        if pieces:
            if not np.allclose(pieces[-1][-1], p[0], atol=1e-4, rtol=0):
                raise ValueError("Shared graph node has inconsistent coordinates. Regenerate paths.")
            p = p[1:]
        pieces.append(p)
        spans.append(dict(path_index=i, reversed=bool(reverse), start_mm=float(distance),
                          end_mm=float(distance+length)))
        distance += length
    return np.vstack(pieces), spans
