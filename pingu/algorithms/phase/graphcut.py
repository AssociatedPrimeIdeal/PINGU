from __future__ import annotations

import numpy as np


try:
    import maxflow
except ImportError:
    print("PyMaxflow not found, graph-cut unwrapping will fail")


def puma(psi: np.ndarray, edges: np.ndarray, period, max_jump: int = 1, p: float = 1, **kwargs):

    if max_jump > 1:
        jump_steps = list(range(1, max_jump + 1))
    else:
        jump_steps = [max_jump]

    total_nodes = psi.size

    def V(x, potential_mode='truncated', delta=1 / np.sqrt(2), lam=0.5, **kwargs):
        if potential_mode == 'truncated':
            potential = x ** 2 / (2 * delta ** 2)
            potential[potential > lam] = lam

        elif potential_mode == 'smooth':
            potential = lam * x ** 2 / (2 * delta ** 2 + x ** 2)

        elif potential_mode == 'tanh':
            potential = lam * np.tanh(x ** 2 / (2 * delta ** 2))

        else:
            raise Exception(f'Potential mode {potential_mode} not implemented...')

        return potential

    K = np.zeros_like(psi)

    def cal_Ek(K, psi, i, j):
        return np.sum(V(K[j] - K[i] - psi[i] + psi[j], **kwargs))

    prev_Ek = cal_Ek(K, psi, edges[:, 0], edges[:, 1])

    energy_list = []

    for step in jump_steps:
        while 1:
            energy_list.append(prev_Ek)
            G = maxflow.Graph[float]()
            G.add_nodes(total_nodes)

            i, j = edges[:, 0], edges[:, 1]
            psi_diff = psi[i] - psi[j]
            a = (K[j] - K[i]) - psi_diff
            e00 = e11 = V(a)
            e01 = V(a - step, **kwargs)
            e10 = V(a + step, **kwargs)
            weight = np.maximum(0, e10 + e01 - e00 - e11)

            G.add_edges(edges[:, 0], edges[:, 1], weight, np.zeros_like(weight))

            tmp_st_weight = np.zeros((2, total_nodes))

            for i in range(edges.shape[0]):
                u, v = edges[i]
                tmp_st_weight[0, u] += max(0, e10[i] - e00[i])
                tmp_st_weight[0, v] += max(0, e11[i] - e10[i])
                tmp_st_weight[1, u] -= min(0, e10[i] - e00[i])
                tmp_st_weight[1, v] -= min(0, e11[i] - e10[i])

            for i in range(total_nodes):
                G.add_tedge(i, tmp_st_weight[0, i], tmp_st_weight[1, i])

            G.maxflow()

            partition = G.get_grid_segments(np.arange(total_nodes))
            K[~partition] += step

            energy = cal_Ek(K, psi, edges[:, 0], edges[:, 1])

            if energy < prev_Ek:
                prev_Ek = energy
            else:
                K[~partition] -= step
                break

    return K


def get_3d_masked_edges(masked_array):
    coord_to_node = {}
    node_id = 0

    nodes = []
    values = []
    for z in range(masked_array.shape[0]):
        for y in range(masked_array.shape[1]):
            for x in range(masked_array.shape[2]):
                if masked_array[z, y, x]:
                    coord_to_node[(z, y, x)] = node_id
                    nodes.append(node_id)
                    values.append(masked_array[z, y, x])
                    node_id += 1

    neighbor_offsets = [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)]

    edges = []
    for z in range(masked_array.shape[0]):
        for y in range(masked_array.shape[1]):
            for x in range(masked_array.shape[2]):
                if masked_array[z, y, x]:
                    current_node_id = coord_to_node[(z, y, x)]

                    for offset in neighbor_offsets:
                        new_z, new_y, new_x = z + offset[0], y + offset[1], x + offset[2]
                        if (new_z, new_y, new_x) in coord_to_node:
                            adjacent_node_id = coord_to_node[(new_z, new_y, new_x)]

                            edges.append([current_node_id, adjacent_node_id])

    return np.array(values), np.array(edges), coord_to_node


def get_4d_masked_edges(masked_array):
    coord_to_node = {}
    node_id = 0

    nodes = []
    values = []
    for z in range(masked_array.shape[0]):
        for y in range(masked_array.shape[1]):
            for x in range(masked_array.shape[2]):
                for t in range(masked_array.shape[3]):
                    if masked_array[z, y, x, t]:
                        coord_to_node[(z, y, x, t)] = node_id
                        nodes.append(node_id)
                        values.append(masked_array[z, y, x, t])
                        node_id += 1

    neighbor_offsets = [
        (0, 0, 0, 1), (0, 0, 0, -1), (0, 0, 1, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, -1, 0, 0),
        (1, 0, 0, 0), (-1, 0, 0, 0)
    ]

    edges = []
    for z in range(masked_array.shape[0]):
        for y in range(masked_array.shape[1]):
            for x in range(masked_array.shape[2]):
                for t in range(masked_array.shape[3]):
                    if masked_array[z, y, x, t]:
                        current_node_id = coord_to_node[(z, y, x, t)]

                        for offset in neighbor_offsets:
                            new_z, new_y, new_x, new_t = z + offset[0], y + offset[1], x + offset[2], t + offset[3]
                            if (new_z, new_y, new_x, new_t) in coord_to_node:
                                adjacent_node_id = coord_to_node[(new_z, new_y, new_x, new_t)]

                                edges.append([current_node_id, adjacent_node_id])

    return np.array(values), np.array(edges), coord_to_node


def gc3D_unwrap(phi_w, mask, start_index=0, period=2 * np.pi, **kwargs):
    masked_to_unwrap = np.ma.masked_array(phi_w, 1 - mask)

    if phi_w.ndim != 3:
        raise ValueError("Input array phi_w must have 3 dimensions.")

    x, edges, coord_to_node = get_3d_masked_edges(masked_to_unwrap)

    m = puma(x / period, edges, period, **kwargs)
    m -= m[start_index]

    for index, loc in enumerate(coord_to_node.keys()):
        phi_w[loc] = m[index] * period + phi_w[loc]

    return phi_w


def gc4D_unwrap(phi_w, mask, start_index=0, period=2 * np.pi, **kwargs):
    masked_to_unwrap = np.ma.masked_array(phi_w, 1 - mask)

    if phi_w.ndim != 4:
        raise ValueError("Input array phi_w must have 4 dimensions.")

    x, edges, coord_to_node = get_4d_masked_edges(masked_to_unwrap)

    m = puma(x / period, edges, period, **kwargs)
    m -= m[start_index]

    for index, loc in enumerate(coord_to_node.keys()):
        phi_w[loc] = m[index] * period + phi_w[loc]

    return phi_w


def _gc3d_torch_edges(phi_w: np.ndarray, mask: np.ndarray, device: str):
    import torch

    phase = np.asarray(phi_w)
    include = np.asarray(mask, dtype=bool) & (phase != 0)
    dev = torch.device(device)
    include_t = torch.as_tensor(include, device=dev)
    coords = torch.nonzero(include_t, as_tuple=False)
    n_nodes = int(coords.shape[0])
    if n_nodes == 0:
        return np.asarray([], dtype=phase.dtype), np.empty((0, 2), dtype=np.int64), {}
    node_ids = torch.full(include_t.shape, -1, dtype=torch.int64, device=dev)
    node_ids[tuple(coords.T)] = torch.arange(n_nodes, device=dev, dtype=torch.int64)
    neighbor_ids = []
    for axis, direction in ((2, 1), (2, -1), (1, 1), (1, -1), (0, 1), (0, -1)):
        shifted = torch.full_like(node_ids, -1)
        src = [slice(None)] * 3
        dst = [slice(None)] * 3
        if direction > 0:
            src[axis] = slice(0, -1); dst[axis] = slice(1, None)
        else:
            src[axis] = slice(1, None); dst[axis] = slice(0, -1)
        shifted[tuple(src)] = node_ids[tuple(dst)]
        neighbor_ids.append(shifted[tuple(coords.T)])
    neigh = torch.stack(neighbor_ids, dim=1)
    src_ids = torch.arange(n_nodes, device=dev, dtype=torch.int64).view(-1, 1).expand(-1, 6)
    edge_pairs = torch.stack((src_ids, neigh), dim=-1).reshape(-1, 2)
    edge_pairs = edge_pairs[edge_pairs[:, 1] >= 0]
    coords_cpu = coords.detach().cpu().numpy()
    edges_cpu = edge_pairs.detach().cpu().numpy().astype(np.int64, copy=False)
    coord_to_node = {tuple(int(v) for v in coord): int(i) for i, coord in enumerate(coords_cpu)}
    return np.asarray(phase[include], dtype=phase.dtype), edges_cpu, coord_to_node


def _gc3d_unwrap_torch(phi_w: np.ndarray, mask: np.ndarray, device: str):

    values, edges, coord_to_node = _gc3d_torch_edges(phi_w, mask, device)
    out = np.array(phi_w, copy=True)
    if values.size == 0 or edges.size == 0:
        return out
    shifts = puma(values / (2.0 * np.pi), edges, 2.0 * np.pi)
    shifts = shifts - shifts[0]
    for index, loc in enumerate(coord_to_node.keys()):
        out[loc] = shifts[index] * (2.0 * np.pi) + out[loc]
    return out
