from collections import defaultdict

from scipy.spatial import cKDTree
import networkx as nx
import numpy as np

from pingu.algorithms.centerline.graph import graph_to_networkx
from pingu.algorithms.centerline.paths import _vector_orientation_text, inter_points


def graph_edge_chains(graph):
    network = graph_to_networkx(graph)
    junctions = {int(node) for node, degree in network.degree() if degree != 2}
    visited, chains = set(), []

    def walk(start, neighbor):
        chain = [int(start), int(neighbor)]
        visited.add(tuple(sorted((int(start), int(neighbor)))))
        previous, current = start, neighbor
        while current not in junctions:
            following = sorted(node for node in network.neighbors(current) if node != previous)
            if not following:
                break
            nxt = following[0]
            edge = tuple(sorted((int(current), int(nxt))))
            if edge in visited:
                break
            visited.add(edge)
            chain.append(int(nxt))
            previous, current = current, nxt
        return chain

    for start in sorted(junctions):
        for neighbor in sorted(network.neighbors(start)):
            if tuple(sorted((int(start), int(neighbor)))) not in visited:
                chains.append(walk(start, neighbor))
    for left, right in sorted(tuple(sorted(map(int, edge))) for edge in network.edges()):
        if (left, right) not in visited:
            chains.append(walk(left, right))
    return chains


def _direction(points, flow, mask, spacing, flow_spacing=None):
    if flow is None:
        return {"direction_status": "flow_unavailable", "direction_confidence": None, "flow_sign": None}
    from pingu.algorithms.planes.labels import _flow_direction
    score = _flow_direction(inter_points(points, time=3), flow, mask,
                            spacing if flow_spacing is None else flow_spacing, (0, 0, 0), mask_spacing=spacing)
    reliable = score["flow_direction_status"] == "reliable"
    return {"direction_status": "reliable" if reliable else "flow_direction_unreliable",
            "direction_confidence": score["flow_confidence"],
            "flow_sign": score["flow_sign"] if reliable else None}


def hierarchy_path_order(report):
    return [int(record["path_index"]) for record in sorted(report["paths"], key=lambda record: (
        int(record["subgroup_index"]), record["subgroup_level"] is None,
        record["subgroup_level"] if record["subgroup_level"] is not None else 0,
        int(record["path_index"]),
    ))]


def _rank(network, inlet_paths, blocked=(), first_level=1):
    components = sorted((sorted(nodes) for nodes in nx.strongly_connected_components(network)),
                        key=lambda nodes: nodes[0])
    membership = {node: index for index, nodes in enumerate(components) for node in nodes}
    dag = nx.DiGraph()
    dag.add_nodes_from(range(len(components)))
    dag.add_edges_from((membership[a], membership[b]) for a, b in network.edges()
                       if membership[a] != membership[b])
    levels, roots, loop_ids = {}, {}, {}
    for index, nodes in enumerate(components):
        if len(nodes) > 1 or any(network.has_edge(node, node) for node in nodes):
            loop_ids[index] = f"loop_{min(nodes)}"
    for index in nx.lexicographical_topological_sort(dag):
        parents = sorted(dag.predecessors(index))
        anchors = set(components[index]) & set(inlet_paths)
        roots[index] = anchors | set().union(*(roots[parent] for parent in parents))
        if set(components[index]) & set(blocked) or not roots[index] or any(levels[parent] is None for parent in parents):
            levels[index] = None
        else:
            levels[index] = max((levels[parent] + 1 for parent in parents), default=first_level)
    return {node: {"level": levels[membership[node]], "root_path_indices": sorted(roots[membership[node]]),
                   "loop_id": loop_ids.get(membership[node]), "block_index": membership[node]}
            for node in network}, components


def analyze_group_graph(graph, node_chains, *, flow=None, mask=None, spacing=(1, 1, 1),
                        segmentation_labels=None, label_map=None, group_name="", path_indices=None,
                        direction_paths=None, flow_spacing=None):
    indices = list(range(len(node_chains))) if path_indices is None else list(map(int, path_indices))
    network = graph_to_networkx(graph)
    used_nodes = {int(node) for chain in node_chains for node in chain}
    network = network.subgraph(used_nodes).copy()
    points = np.asarray(graph.points, dtype=float)
    degrees = dict(network.degree())
    bridges = {tuple(sorted(map(int, edge))) for edge in nx.bridges(network)}
    components = sorted((sorted(map(int, nodes)) for nodes in nx.connected_components(network)),
                        key=lambda nodes: nodes[0])
    component_of = {node: index for index, nodes in enumerate(components) for node in nodes}
    subgroup_ids = {index: f"{group_name}:subgroup_{index + 1}" for index in range(len(components))}
    names = {int(value): str(name) for name, value in dict(label_map or {}).items()}
    incoming, outgoing, unknown = defaultdict(list), defaultdict(list), defaultdict(list)
    records = {}
    for local_index, (path_index, nodes) in enumerate(zip(indices, node_chains)):
        curve = points[np.asarray(nodes, dtype=int)]
        sample = curve if direction_paths is None else direction_paths[local_index]
        direction = _direction(np.asarray(sample, dtype=float), flow, mask, spacing, flow_spacing)
        component = component_of[int(nodes[0])]
        record = {"path_index": path_index, "group_name": str(group_name),
                  "component_index": component, "subgroup_index": component,
                  "subgroup_id": subgroup_ids[component],
                  "start_node": int(nodes[0]), "end_node": int(nodes[-1]),
                  "length_mm": float(np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()),
                  "closed": bool(nodes[0] == nodes[-1]),
                  "topological_cycle": any(tuple(sorted((int(a), int(b)))) not in bridges
                                           for a, b in zip(nodes, nodes[1:])),
                  **direction}
        source, target = int(nodes[0]), int(nodes[-1])
        if direction["flow_sign"] == -1:
            source, target = target, source
        record.update(source_node=source if direction["flow_sign"] is not None else None,
                      target_node=target if direction["flow_sign"] is not None else None,
                      is_inlet=direction["flow_sign"] is not None and degrees[source] == 1,
                      is_outlet=direction["flow_sign"] is not None and degrees[target] == 1)
        if direction["flow_sign"] is None:
            unknown[source].append(path_index)
            unknown[target].append(path_index)
        else:
            outgoing[source].append(path_index)
            incoming[target].append(path_index)
        membership = []
        if segmentation_labels is not None:
            from pingu.algorithms.planes import _sample_path_labels
            dense = inter_points(curve, time=3)
            values = _sample_path_labels(dense, segmentation_labels, spacing, (0, 0, 0))
            lengths = np.linalg.norm(np.diff(dense, axis=0), axis=1)
            for value in sorted(int(value) for value in np.unique(values) if int(value) > 0):
                length = float(lengths[values[:-1] == value].sum())
                membership.append({"label": value, "label_name": names.get(value, f"Label {value}"),
                                   "length_mm": length})
        record["labels"] = membership
        record["label_names"] = [item["label_name"] for item in membership]
        records[path_index] = record
    directed = nx.DiGraph()
    directed.add_nodes_from(indices)
    junctions, blocked = [], set()
    for node in sorted(set(incoming) | set(outgoing) | set(unknown)):
        ins, outs, uncertain = sorted(incoming[node]), sorted(outgoing[node]), sorted(set(unknown[node]))
        directed.add_edges_from((parent, child) for parent in ins for child in outs if parent != child)
        if uncertain:
            blocked.update(outs)
        kind = ("undirected" if uncertain else "split" if len(ins) == 1 and len(outs) > 1 else
                "merge" if len(ins) > 1 and len(outs) == 1 else
                "mixed" if len(ins) > 1 and len(outs) > 1 else
                "inlet" if not ins and len(outs) == 1 else
                "outlet" if len(ins) == 1 and not outs else "direction_conflict")
        junctions.append({"node": node, "point_mm": points[node].tolist(), "degree": degrees[node],
                          "subgroup_index": component_of[node], "subgroup_id": subgroup_ids[component_of[node]],
                          "kind": kind, "incoming_path_indices": ins, "outgoing_path_indices": outs,
                          "undirected_path_indices": uncertain})
    for path_index, record in records.items():
        if record["closed"]:
            directed.add_edge(path_index, path_index)
        if record["direction_status"] != "reliable":
            blocked.add(path_index)
    rank, blocks = {}, []
    for component in range(len(components)):
        members = {i for i in indices if records[i]["subgroup_index"] == component}
        local_rank, local_blocks = _rank(directed.subgraph(members),
            [i for i in sorted(members) if records[i]["is_inlet"]], blocked & members)
        for item in local_rank.values():
            item["block_index"] += len(blocks)
        rank.update(local_rank)
        blocks.extend(local_blocks)
    loops = []
    for nodes in blocks:
        item = rank[nodes[0]]
        if item["loop_id"]:
            loop_id = f"{group_name}:{item['loop_id']}"
            for node in nodes:
                rank[node]["loop_id"] = loop_id
            loops.append({"loop_id": loop_id, "path_indices": nodes, "group_level": item["level"],
                          "subgroup_level": item["level"], "subgroup_id": records[nodes[0]]["subgroup_id"],
                          "subgroup_index": records[nodes[0]]["subgroup_index"],
                          "parent_path_indices": sorted({parent for node in nodes for parent in directed.predecessors(node)} - set(nodes)),
                          "child_path_indices": sorted({child for node in nodes for child in directed.successors(node)} - set(nodes))})
    for path_index, record in records.items():
        parents = sorted(directed.predecessors(path_index))
        children = sorted(directed.successors(path_index))
        level = rank[path_index]["level"]
        candidates = [parent for parent in parents if rank[parent]["block_index"] != rank[path_index]["block_index"]]
        display_parent = min(candidates, key=lambda parent: (-(rank[parent]["level"] or 0), parent)) if candidates else None
        record.update(group_level=level, subgroup_level=level, root_path_indices=rank[path_index]["root_path_indices"],
                      loop_id=rank[path_index]["loop_id"], parent_path_indices=parents,
                      child_path_indices=children, display_parent_path_index=display_parent,
                      reference_parent_path_indices=[parent for parent in parents if parent != display_parent],
                      level_status="unoriented" if record["direction_status"] != "reliable" else
                      "unrooted_loop" if level is None and rank[path_index]["loop_id"] else
                      "upstream_unresolved" if level is None else "ranked",
                      label_local_levels={})
    label_values = sorted({item["label"] for record in records.values() for item in record["labels"]})
    for value in label_values:
        members = {i for i, record in records.items() if any(item["label"] == value for item in record["labels"])}
        local = directed.subgraph(members).copy()
        local_roots = [i for i in members if local.in_degree(i) == 0 and records[i]["direction_status"] == "reliable"]
        local_rank, _ = _rank(local, local_roots, blocked & members, first_level=0)
        for i in members:
            records[i]["label_local_levels"][str(value)] = local_rank[i]["level"]
    subgroups = []
    for component, nodes in enumerate(components):
        members = sorted(i for i in indices if records[i]["subgroup_index"] == component)
        physical = network.subgraph(nodes)
        grades = [records[i]["subgroup_level"] for i in members if records[i]["subgroup_level"] is not None]
        subgroups.append({"subgroup_id": subgroup_ids[component], "subgroup_index": component,
            "group_name": str(group_name), "path_indices": members,
            "label_names": sorted({name for i in members for name in records[i]["label_names"]}),
            "node_count": physical.number_of_nodes(), "edge_count": physical.number_of_edges(),
            "inlet_path_indices": [i for i in members if records[i]["is_inlet"]],
            "outlet_path_indices": [i for i in members if records[i]["is_outlet"]],
            "loop_ids": [loop["loop_id"] for loop in loops if loop["subgroup_index"] == component],
            "undirected_cycle_rank": physical.number_of_edges() - physical.number_of_nodes() + 1,
            "ranked_path_count": len(grades), "unresolved_path_count": len(members) - len(grades),
            "maximum_level": max(grades, default=None)})
    return {"group_name": str(group_name), "grading_scope": "connected_subgroup", "subgroups": subgroups,
            "paths": list(records.values()), "junctions": junctions,
            "loops": loops, "inlet_path_indices": [i for i in indices if records[i]["is_inlet"]],
            "outlet_path_indices": [i for i in indices if records[i]["is_outlet"]],
            "component_count": nx.number_connected_components(network),
            "undirected_cycle_rank": network.number_of_edges() - network.number_of_nodes() + nx.number_connected_components(network)}




def build_workspace_hierarchy(workspace):
    ws = workspace
    fine_labels = getattr(ws, 'segmentation_analysis_labels_3d', None)
    geometry_spacing = ws.resolution if fine_labels is None else ws.segmentation_spacing
    geometry_labels = ws.segmask_labels_3d if fine_labels is None else fine_labels
    groups, all_paths = [], []
    for group_name in ws.group_order:
        state = ws.multilabel_groups[group_name]
        indices = [int(item["path_index"]) for item in state.get("path_info", [])]
        report = analyze_group_graph(ws.graph, state.get("centerline_node_paths", []), flow=ws.flow_raw,
            mask=state.get("geometry_binary", state.get("segmask_binary")), spacing=geometry_spacing, segmentation_labels=geometry_labels,
            label_map=ws.skeleton_params.label_map, group_name=group_name, path_indices=indices, flow_spacing=ws.resolution)
        report["graph_connectivity"] = ws.skeleton_params.params_for_group(group_name).graph_connectivity
        report["cycle_cleanup"] = state.get("cycle_cleanup", {})
        report["junction_cluster_cleanup"] = state.get("junction_cluster_cleanup", {})
        if state.get("contact_merge"):
            report["contact_merge"] = state["contact_merge"]
        groups.append(report)
        all_paths.extend(report["paths"])
    by_index = {record["path_index"]: record for record in all_paths}
    for info in ws.path_info:
        if int(info.get("path_index", -1)) in by_index:
            info["hierarchy"] = by_index[int(info["path_index"])]
    return {"schema": "pingu.graph_hierarchy.v1", "status": "available" if all_paths else "empty",
            "grading_scope": "connected_subgroup",
            "graph_connectivity": int(ws.skeleton_params.graph_connectivity),
            "path_numbering": "group order; subgroup order; ascending level; unresolved last; ties keep graph traversal order",
            "level_rule": "within each connected subgroup: inlet=1; downstream=1+max(upstream); directed cycles condensed",
            "label_local_level_rule": "first label-bearing arm=0; each subsequent label-bearing junction adds 1",
            "direction_confidence_threshold": .05, "groups": groups, "paths": all_paths}


def _orient_node_paths_by_flow(node_paths, graph_points, flow_xyzt3=None, segmask_binary_4d=None,
                               spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0),
                               confidence_eps=0.05, sample_paths=None, mask_spacing=None):
    if flow_xyzt3 is None or segmask_binary_4d is None:
        return [list(map(int, p)) for p in node_paths]
    flow = np.asarray(flow_xyzt3, dtype=np.float32)
    mask = np.asarray(segmask_binary_4d, dtype=bool)
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    origin = np.asarray(origin, dtype=float).reshape(3)
    if mask.ndim == 3:
        mask = np.repeat(mask[..., np.newaxis], flow.shape[3], axis=3)
    out = []
    for path_index, nodes in enumerate(node_paths):
        nodes = list(map(int, nodes))
        if len(nodes) < 2:
            out.append(nodes)
            continue
        sampled_path = None
        if sample_paths is not None and path_index < len(sample_paths):
            candidate = np.asarray(sample_paths[path_index], dtype=float).reshape(-1, 3)
            if len(candidate) >= 2:
                sampled_path = candidate
        pts = sampled_path if sampled_path is not None else np.asarray(graph_points[nodes], dtype=float)
        vox = np.rint(pts / (spacing.reshape(1, 3) + 1e-12)).astype(int)
        for k in range(3):
            vox[:, k] = np.clip(vox[:, k], 0, flow.shape[k] - 1)
        vec = flow[vox[:, 0], vox[:, 1], vox[:, 2], :, :]
        mask_vox = np.rint(pts / np.asarray(mask_spacing if mask_spacing is not None else spacing)).astype(int)
        mask_vox = np.clip(mask_vox, 0, np.asarray(mask.shape[:3])-1)
        m = mask[mask_vox[:, 0], mask_vox[:, 1], mask_vox[:, 2], :]
        flow_per_pt = np.sum(vec * m[..., None], axis=1)
        seg_dl = pts[1:] - pts[:-1]
        flow_mid = 0.5 * (flow_per_pt[1:] + flow_per_pt[:-1])
        dots = np.sum(flow_mid * seg_dl, axis=1)
        score = float(np.sum(dots))
        norm_den = float(np.sum(
            np.linalg.norm(flow_mid, axis=1) * np.linalg.norm(seg_dl, axis=1)))
        confidence = score / (norm_den + 1e-12)

        reverse = False
        if abs(confidence) >= float(confidence_eps):
            reverse = (confidence < 0.0)
        else:
            geom_dir = pts[-1] - pts[0]
            mean_flow_global = flow_per_pt.sum(axis=0)
            if (np.linalg.norm(geom_dir) > 1e-12
                    and np.linalg.norm(mean_flow_global) > 1e-12
                    and np.dot(mean_flow_global, geom_dir) < 0):
                reverse = True
        if reverse:
            nodes = nodes[::-1]
        out.append(nodes)
    return out


def _find_endpoint_forks(node_paths, node_points):
    forks = []
    seen = set()
    for i, path in enumerate(node_paths):
        if len(path) == 0:
            continue
        last_node = int(path[-1])
        fork = {"left": [int(i)], "right": [], "crosspoint": np.asarray(node_points[last_node], dtype=float).tolist(), "node": int(last_node)}
        found = False
        for j, other in enumerate(node_paths):
            if i == j or len(other) == 0:
                continue
            if last_node == int(other[0]):
                fork["right"].append(int(j))
                found = True
            if last_node == int(other[-1]):
                fork["left"].append(int(j))
                found = True
        if found:
            left_sorted = tuple(sorted(set(fork["left"])))
            right_sorted = tuple(sorted(set(fork["right"])))
            key = (left_sorted, right_sorted, int(last_node))
            if key not in seen:
                seen.add(key)
                fork["left"] = list(left_sorted)
                fork["right"] = list(right_sorted)
                forks.append(fork)
    return forks


def find_path_forks(node_paths, node_points, graph=None):
    if graph is None:
        return _find_endpoint_forks(node_paths, node_points)
    G = graph_to_networkx(graph)
    points = np.asarray(node_points, dtype=float)
    forks = []
    for node, degree in sorted(G.degree(), key=lambda item: int(item[0])):
        if int(degree) < 3:
            continue
        left = [
            int(index) for index, path in enumerate(node_paths)
            if len(path) > 0 and int(path[-1]) == int(node)
        ]
        right = [
            int(index) for index, path in enumerate(node_paths)
            if len(path) > 0 and int(path[0]) == int(node)
        ]
        incident = sorted(set(left + right))
        if len(incident) < 2:
            continue
        point = points[int(node)].tolist() if 0 <= int(node) < len(points) else [0.0, 0.0, 0.0]
        forks.append({
            "left": sorted(set(left)),
            "right": sorted(set(right)),
            "crosspoint": point,
            "node": int(node),
            "topology": "degree",
            "degree": int(degree),
        })
    return forks


def build_path_info(node_paths, graph_points, forks=None):
    path_to_forks = {}
    path_to_roles = {}
    path_to_incoming = {}
    path_to_outgoing = {}
    path_to_junction_endpoints = {}
    for fork_id, fork in enumerate(forks or []):
        left = [int(pid) for pid in fork.get("left", [])]
        right = [int(pid) for pid in fork.get("right", [])]
        for pid in left:
            path_to_forks.setdefault(pid, []).append(int(fork_id))
            path_to_roles.setdefault(pid, []).append({"fork_id": int(fork_id), "role": "incoming"})
            path_to_incoming.setdefault(pid, set()).update(x for x in left if x != pid)
            path_to_outgoing.setdefault(pid, set()).update(right)
            path_to_junction_endpoints.setdefault(pid, set()).add("end")
        for pid in right:
            path_to_forks.setdefault(pid, []).append(int(fork_id))
            path_to_roles.setdefault(pid, []).append({"fork_id": int(fork_id), "role": "outgoing"})
            path_to_incoming.setdefault(pid, set()).update(left)
            path_to_outgoing.setdefault(pid, set()).update(x for x in right if x != pid)
            path_to_junction_endpoints.setdefault(pid, set()).add("start")
    infos = []
    for i, nodes in enumerate(node_paths):
        pts = np.asarray(graph_points[nodes], dtype=float) if len(nodes) else np.empty((0, 3), dtype=float)
        d = pts[-1] - pts[0] if len(pts) >= 2 else np.zeros(3, dtype=float)
        nd = d / (np.linalg.norm(d) + 1e-12) if np.linalg.norm(d) > 0 else np.zeros(3, dtype=float)
        incoming_ids = sorted(int(x) for x in path_to_incoming.get(int(i), set()) if int(x) != int(i))
        outgoing_ids = sorted(int(x) for x in path_to_outgoing.get(int(i), set()) if int(x) != int(i))
        junction_endpoints = path_to_junction_endpoints.get(int(i), set())
        if junction_endpoints == {"start"}:
            junction_endpoint = "start"
        elif junction_endpoints == {"end"}:
            junction_endpoint = "end"
        elif junction_endpoints == {"start", "end"}:
            junction_endpoint = "both"
        else:
            junction_endpoint = "none"
        infos.append({
            "path_index": int(i),
            "start_node": int(nodes[0]) if len(nodes) else -1,
            "end_node": int(nodes[-1]) if len(nodes) else -1,
            "start_point": pts[0].tolist() if len(pts) else [0.0, 0.0, 0.0],
            "end_point": pts[-1].tolist() if len(pts) else [0.0, 0.0, 0.0],
            "direction_vector": nd.tolist(),
            "direction_text": _vector_orientation_text(nd),
            "fork_ids": path_to_forks.get(int(i), []),
            "fork_roles": path_to_roles.get(int(i), []),
            "incoming_path_ids": incoming_ids,
            "outgoing_path_ids": outgoing_ids,
            "junction_endpoint": junction_endpoint,
        })
    return infos


def segment_vessels_from_graph_and_mask(segmask_3d, graph, resolution, flow_xyzt3=None,
                                        segmask_binary_4d=None, origin=(0, 0, 0),
                                        segmentation_labels=None, flow_spacing=None):
    mask3d = np.asarray(segmask_3d, dtype=bool)
    G = graph_to_networkx(graph)
    if G.number_of_nodes() == 0:
        return mask3d.astype(np.int16), [], [], [], []

    node_paths = graph_edge_chains(graph)
    graph_points = np.asarray(graph.points, dtype=float)
    raw_point_paths = [graph_points[np.asarray(nodes, dtype=int)] for nodes in node_paths]

    topology_forks = find_path_forks(node_paths, graph_points, graph=graph)
    topology_info = build_path_info(node_paths, graph_points, topology_forks)
    for item in topology_info:
        item["fork_roles"] = []
        item["incoming_path_ids"] = []
        item["outgoing_path_ids"] = []
    filtered_paths = raw_point_paths
    if segmentation_labels is not None:
        from pingu.algorithms.planes import filter_paths_by_segmentation

        filtered_paths, _ = filter_paths_by_segmentation(
            raw_point_paths,
            segmentation_labels,
            spacing=resolution,
            origin=origin,
            path_info=topology_info,
            forks=topology_forks,
            inter_time=10,
        )

    node_paths = _orient_node_paths_by_flow(
        node_paths, graph_points,
        flow_xyzt3=flow_xyzt3, segmask_binary_4d=segmask_binary_4d,
        spacing=flow_spacing if flow_spacing is not None else resolution, origin=origin,
        sample_paths=filtered_paths, mask_spacing=resolution,
    )
    hierarchy = analyze_group_graph(graph, node_paths, flow=flow_xyzt3,
        mask=segmask_binary_4d, spacing=resolution, segmentation_labels=segmentation_labels, flow_spacing=flow_spacing)
    assignment_paths = [graph_points[np.asarray(nodes, dtype=int)] for nodes in node_paths]
    order = hierarchy_path_order(hierarchy)
    old_to_new = {old: new for new, old in enumerate(order)}
    if order != list(range(len(node_paths))):
        node_paths = [node_paths[index] for index in order]
        hierarchy = analyze_group_graph(graph, node_paths, flow=flow_xyzt3,
            mask=segmask_binary_4d, spacing=resolution, segmentation_labels=segmentation_labels, flow_spacing=flow_spacing)
    point_paths = [graph_points[np.asarray(nodes, dtype=int)] for nodes in node_paths]
    forks = find_path_forks(node_paths, graph_points, graph=graph)
    path_info = build_path_info(node_paths, graph_points, forks)
    for info, record in zip(path_info, hierarchy["paths"]):
        info["hierarchy"] = record

    labels = np.zeros(mask3d.shape, dtype=np.int16)
    if len(point_paths) == 0:
        labels[mask3d > 0] = 1
        return labels, [], [], path_info, forks

    all_pts_list = []
    all_ids_list = []
    for i, p in enumerate(assignment_paths):
        fine = inter_points(p, time=10)
        all_pts_list.append(fine)
        all_ids_list.extend([old_to_new[i]] * len(fine))
    tree = cKDTree(np.vstack(all_pts_list))
    all_ids = np.array(all_ids_list, dtype=int)

    idx_mask = np.argwhere(mask3d > 0)
    if len(idx_mask) > 0:
        world = idx_mask.astype(float) * np.asarray(resolution, dtype=float).reshape(1, 3)
        _, nearest = tree.query(world)
        labels[tuple(idx_mask.T)] = all_ids[np.asarray(nearest, dtype=int)] + 1
    return labels, point_paths, node_paths, path_info, forks
