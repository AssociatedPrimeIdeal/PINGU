from collections import defaultdict

import networkx as nx
import numpy as np


class JunctionArms:

    def __init__(self, branches):
        self.branches = branches
        self.context = branches.context
        self.spans = defaultdict(list)
        for (path, value), spans in self.context.spans.items():
            self.spans[path].extend((value, span) for span in spans)
        for spans in self.spans.values():
            spans.sort(key=lambda item: item[1]["sample_start"])
        self._arms = None

    def _walk(self, root, node, first):
        ctx = self.context
        runs, seen = [], {root}
        previous, index = root, first
        while node not in seen:
            seen.add(node)
            reverse = ctx.edges[index][1] == previous
            rows = self.spans[index]
            runs.extend((index, value, span, reverse) for value, span in (reversed(rows) if reverse else rows))
            if ctx.graph.degree(node) != 2:
                break
            continuations = [(other, path) for _, other, path in ctx.graph.edges(node, keys=True) if path != index]
            if len(continuations) != 1 or not self.spans[continuations[0][1]]:
                break
            previous, (node, index) = node, continuations[0]
        if not runs:
            return None
        last_edge = index
        index, value, _, reverse = runs[-1]
        sign = ctx.infos[index].get("hierarchy", {}).get("flow_sign") if index < len(ctx.infos) else None
        own = [runs[-1]]
        for piece in reversed(runs[:-1]):
            if piece[1] != value or not self._adjacent(piece, own[-1]):
                break
            own.append(piece)
        direction = None if sign not in (-1, 1) else (sign == -1) == reverse
        return {"label": value, "outgoing": direction, "first_edge": first,
                "end_node": node, "last_edge": last_edge, "runs": list(reversed(own))}

    @staticmethod
    def _adjacent(left, right):
        left_path, _, left_span, left_reverse = left
        right_path, _, right_span, right_reverse = right
        if left_path == right_path:
            if left_reverse:
                return left_span["sample_start"] == right_span["sample_end"] + 1
            return left_span["sample_end"] + 1 == right_span["sample_start"]
        left_end = "touches_path_start" if left_reverse else "touches_path_end"
        right_start = "touches_path_end" if right_reverse else "touches_path_start"
        return left_span.get(left_end) and right_span.get(right_start)

    def match(self, roles):
        if any(not labels for labels, _ in roles):
            return []
        if self._arms is None:
            ctx = self.context
            self._arms = {
                node: [arm for _, other, edge in ctx.graph.edges(node, keys=True)
                       if (arm := self._walk(node, other, edge)) is not None]
                for node in ctx.graph if ctx.graph.degree(node) >= 3
            }
        matches = []
        for node, arms in self._arms.items():
            legs = [
                [arm for arm in arms if arm["label"] in labels and arm["outgoing"] in (None, outward)]
                for labels, outward in roles
            ]
            if all(len(candidates) == 1 for candidates in legs):
                selected = [candidates[0] for candidates in legs]
                if len({arm["first_edge"] for arm in selected}) == len(roles):
                    matches.append((node, selected))
        return matches

    def has_inlet(self, node, labels, *, exclude):
        return any(arm["first_edge"] != exclude and arm["label"] in labels and arm["outgoing"] in (None, False)
                   for arm in self._arms.get(node, []))

    def selection(self, node, arms, selected, kind):
        ctx = self.context
        arm = arms[selected]
        index, value, span, reverse = arm["runs"][0]
        fork_edge = arm["first_edge"]
        fork_sample = 0 if ctx.edges[fork_edge][0] == node else -1
        row = next(row for row in self.branches.rows(value)
                   if self.branches.identity(row) == (index, span["segment_index"]))
        record = ctx.node_record(node)
        event = {
            "event_id": f"{kind}:{node!r}:{arm['first_edge']}", "kind": kind,
            "group_name": row["group_name"], "node_id": record["node_id"],
            "point_mm": ctx.paths[fork_edge][fork_sample].tolist(),
            "labels": sorted({leg["label"] for leg in arms}),
            "boundary_ports": [{"path_index": leg["first_edge"]} for leg in arms],
        }
        choice = self.branches.selection(row, reverse=reverse, event=event)
        choice["chain"] = [dict(path_index=i, span=s, reverse=r) for i, _, s, r in arm["runs"]]
        choice["route_path_indices"] = list(dict.fromkeys(leg["path_index"] for leg in choice["chain"]))
        return choice


def cumulative(points):
    return np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def candidate_key(span):
    return int(span['segmentation_label']), int(span['path_index']), int(span['segment_index'])

def build_observed_connections(paths, candidates, infos=None):
    from pingu.algorithms.planes import _build_plane
    infos = list(infos or [])
    candidates = {int(value): [dict(row) for row in spans] for value, spans in candidates.items()}
    graph, by_path, ends = nx.MultiGraph(), {}, {}
    for value, spans in candidates.items():
        for span in spans:
            span['segmentation_label'] = int(value)
            by_path.setdefault(span['path_index'], []).append(span)
    distances = [cumulative(path) for path in paths]
    incident = {}
    for i, path in enumerate(paths):
        if len(path) < 2:
            continue
        info = infos[i] if i < len(infos) else {}
        group = str(info.get('group_name', ''))
        def endpoint(side, point):
            node = int(info.get(side + '_node', -1))
            return (group, 'node', node) if node >= 0 else (group, 'point', *np.round(point, 6))
        u, v = endpoint('start', path[0]), endpoint('end', path[-1])
        graph.add_edge(u, v, key=i)
        ends[i] = (u, v)
        incident.setdefault(u, []).append((i, False))
        incident.setdefault(v, []).append((i, True))
    component_of = {node: i for i, nodes in enumerate(nx.connected_components(graph)) for node in nodes}
    for spans in candidates.values():
        for span in spans:
            span['component_index'] = component_of[ends[span['path_index']][0]]
    ports, gaps, junction_ports = [], [], {}
    for i, spans in by_path.items():
        spans.sort(key=lambda s: s['sample_start'])
        for a, b in zip(spans, spans[1:]):
            if a['segmentation_label'] == b['segmentation_label']:
                continue
            if b['sample_start'] != a['sample_end'] + 1:
                gaps.append({'path_index': i, 'labels': [a['segmentation_label'], b['segmentation_label']], 'reason': 'intervening_background'})
                continue
            distance = .5 * (a['end_distance_mm'] + b['start_distance_mm'])
            event = {'kind': 'label_boundary', 'path_index': i, 'point_mm': _build_plane(paths[i], distances[i], distance, i).center.tolist(),
                     'distance_mm': distance, 'arms': [(a, True), (b, False)], 'group_name': ends[i][0][0],
                     'component_index': a['component_index'], 'node_id': None, 'boundary_ports': []}
            event['boundary_ports'] = [{'path_index': i, 'distance_mm': distance, 'labels': [a['segmentation_label'], b['segmentation_label']], 'point_mm': event['point_mm']}]
            options = []
            if a['sample_start'] == 0 and len(incident[ends[i][0]]) >= 3:
                options.append((distance, ends[i][0], a['segmentation_label']))
            if b['sample_end'] == len(paths[i])-1 and len(incident[ends[i][1]]) >= 3:
                options.append((distances[i][-1]-distance, ends[i][1], b['segmentation_label']))
            options.sort(key=lambda x: x[0])
            if options and (len(options) == 1 or abs(options[0][0]-options[1][0]) > 1e-6):
                _, node, node_label = options[0]
                junction_ports.setdefault((node, node_label), []).append(event)
            ports.append(event)
    events, consumed = [], set()
    for (node, node_label), local_ports in sorted(junction_ports.items()):
        labels = {s['segmentation_label'] for e in local_ports for s, _ in e['arms']}
        if len({e['path_index'] for e in local_ports}) < 2 or len(labels) < 2:
            continue
        arms = []
        boundary_paths = {event['path_index'] for event in local_ports}
        for event in local_ports:
            consumed.add(id(event))
            arms.extend((s, reverse) for s, reverse in event['arms'] if s['segmentation_label'] != node_label)
        junction_label_arms = []
        for i, reverse in incident[node]:
            spans = sorted(by_path.get(i, []), key=lambda s: s['sample_start'])
            if not spans:
                continue
            span = spans[-1] if reverse else spans[0]
            touches = span['sample_end'] == len(paths[i])-1 if reverse else span['sample_start'] == 0
            if touches and span['segmentation_label'] == node_label:
                junction_label_arms.append((span, reverse))
        continuing = [row for row in junction_label_arms if row[0]['path_index'] not in boundary_paths]
        if continuing:
            arms.extend(continuing)
        elif junction_label_arms:
            arms.append(min(junction_label_arms, key=lambda row: (-row[0]['length_mm'], row[0]['path_index'])))
        i, reverse = incident[node][0]
        events.append({'kind': 'junction_region', 'point_mm': paths[i][-1 if reverse else 0].tolist(),
            'arms': arms, 'group_name': node[0], 'node_id': int(node[2]) if node[1]=='node' else None, 'junction_label': node_label, 'component_index': component_of[node],
            'boundary_ports': [p for e in local_ports for p in e['boundary_ports']]})
    events.extend(event for event in ports if id(event) not in consumed)
    serialized = []
    for index, event in enumerate(events):
        unique = {(candidate_key(s), bool(reverse)): (s, reverse) for s, reverse in event['arms']}
        labels = sorted({s['segmentation_label'] for s, _ in unique.values()})
        selected = {value: sorted((row for row in unique.values() if row[0]['segmentation_label'] == value),
            key=lambda row: (row[0]['path_index'], row[0]['segment_index'], row[1])) for value in labels}
        event.update(event_id=f'C{index:03d}', labels=labels, cross_label=len(labels) >= 2, selected=selected)
        record = {k: v for k, v in event.items() if k not in ('arms', 'selected')}
        record['selected_arms'] = [{'label': value, 'path_index': s['path_index'], 'segment_index': s['segment_index'],
                                   'length_mm': s['length_mm'], 'near_end': reverse}
                                  for value, rows in selected.items() for s, reverse in rows]
        serialized.append(record)
    return events, serialized, gaps


def ranked_inlet(branches, value, spec, rank):
    rows = branches.rows(value)
    effective = dict(spec, anchor="flow_inlet_branch", fraction_reference="flow_start")
    provenance = dict(placement_spec=effective, branch_selection_anchor="flow_inlet_branch")
    candidates = branches._flow_endpoint_choices(rows, True, provenance)
    reason = ("flow_direction_unavailable" if rows and not any(row["flow_sign"] in (-1, 1) for row in rows)
              else "flow_endpoint_branch_not_found")
    return _select_medial_entry(branches, candidates, reason, rank=rank)


def _select_medial_entry(branches, candidates, reason, *, rank):
    x_sign = -1 if rank == "x_high" else 1

    if not candidates:
        return [], reason

    for candidate in candidates:
        anchor_nodes = candidate["anchor_nodes"]
        point = candidate.get("branch_entry_point_mm")
        if point is None:
            point = anchor_nodes[0]["point_mm"] if anchor_nodes else candidate["branch_start_point_mm"]
        candidate["branch_entry_point_mm"] = point

    def order(candidate):
        return round(x_sign * candidate["branch_entry_point_mm"][0], 5), -round(candidate["branch_length_mm"], 6)

    best = min(order(candidate) for candidate in candidates)
    winners = [candidate for candidate in candidates if order(candidate) == best]
    selected = winners[0] if len(winners) == 1 else None
    branches.audit.append({"medial_entry": {
        "source": "flow_inlet",
        "selected_path": selected["branch_path_index"] if selected is not None else None,
        "candidates": [{"path_index": candidate["branch_path_index"],
                        "segment_index": candidate["branch_segment_index"],
                        "point_mm": candidate["branch_entry_point_mm"],
                        "ba_distance_mm": candidate.get("branch_ba_distance_mm")}
                       for candidate in candidates],
    }})
    if selected is None:
        return [], "ambiguous_label_branch"
    selected.update(path_selection="medial_pca_entry", branch_pca_entry_source="flow_inlet")
    return [selected], ""


class ConfluenceRoutes:
    def __init__(self, branches, trunk, inlets):
        self.branches = branches
        self.context = branches.context
        self.trunk = trunk
        self.values = {name: int(self.context.labels.get(name, 0)) for name in (trunk, *inlets)}
        self.inlet_values = tuple(self.values[name] for name in inlets)
        self.regions = {}
        self.graph = self._bridge_graph()
        spacing_mm = float(self.context.trunk_spacing.min())
        self.minimum_inlet_mm = 2 * spacing_mm
        self.max_pv_island_mm = 5 * spacing_mm
        self.pv = self._portal_tree()
        self.inlets = self._find_inlets()
        self.inlet_forks = self._recover_inlet_forks()
        self._anchor_inlets_at_fork()

    def _bridge_graph(self):
        ctx = self.context
        by_path = defaultdict(list)
        for value in set(self.values.values()) - {0}:
            for row in self.branches.rows(value):
                by_path[row['path_index']].append((value, row))
        labeled_endpoints = {node for rows in by_path.values() for _, row in rows
                             for node in row['nodes'] if node[1] != 'label_end'}
        raw = nx.MultiGraph()
        for index, rows in sorted(by_path.items()):
            path = ctx.paths[index]
            rows.sort(key=lambda item: item[1]['span']['sample_start'])
            before = None
            for value, row in rows:
                span = row['span']
                start, stop = span['sample_start'], span['sample_end']
                u, v = (node if node[1] != 'label_end' else (*node, value) for node in row['nodes'])
                entry = exit = None
                first, last = ctx.edges[index]
                if start == 1 and first in labeled_endpoints:
                    u, entry = first, 0
                if stop == len(path) - 2 and last in labeled_endpoints:
                    v, exit = last, len(path) - 1
                if before is not None:
                    end, previous, previous_edge = before
                    if end + 1 == start:
                        u = previous
                        raw.edges[previous_edge]['last_neighbor'] = start
                        entry = end
                    elif previous != u:
                        raw.add_edge(previous, u, value=0)
                elif start and first != u:
                    raw.add_edge(first, u, value=0)
                edge = raw.add_edge(u, v, value=value, row=row, start=u, end=v,
                                    first_neighbor=entry, last_neighbor=exit)
                before = stop, v, (u, v, edge)
            if before[0] < len(path) - 1 and before[1] != last:
                raw.add_edge(before[1], last, value=0)

        bridges = {frozenset((u, v)) for u, v in nx.bridges(nx.Graph(raw)) if raw.number_of_edges(u, v) == 1}
        cyclic = nx.Graph((u, v) for u, v in raw.edges() if frozenset((u, v)) not in bridges)
        region_of = {}
        for region in nx.connected_components(cyclic):
            node = min(region)
            self.regions[node] = set(region)
            region_of.update(dict.fromkeys(region, node))
        graph = nx.Graph()
        for u, v, edge in raw.edges(data=True):
            if edge['value'] and frozenset((u, v)) in bridges:
                a, b = region_of.get(u, u), region_of.get(v, v)
                graph.add_edge(a, b, **edge, from_node=region_of.get(edge['start'], edge['start']))
        return graph

    def _portal_tree(self):
        pv = self.values[self.trunk]
        return self.graph.edge_subgraph((u, v) for u, v, edge in self.graph.edges(data=True)
                                        if edge['value'] == pv and not self._pv_transition(u, v, edge))

    def _pv_transition(self, u, v, edge):
        if (u[1] != 'label_end' or v[1] != 'label_end'
                or edge['row']['length_mm'] > self.max_pv_island_mm
                or self.graph.degree(u) != 2 or self.graph.degree(v) != 2):
            return False
        incoming = set(self.inlet_values)
        path = edge['row']['path_index']
        neighbors = (arm for node, opposite in ((u, v), (v, u))
                     for end, arm in self.graph[node].items() if end != opposite)
        return all(arm['value'] in incoming and arm['row']['path_index'] == path for arm in neighbors)

    def _arm(self, u, v):
        edge = self.graph[u][v]
        reverse = u != edge['from_node']
        arm = dict(path_index=edge['row']['path_index'], span=edge['row']['span'], reverse=reverse)
        for is_start, neighbor in ((True, edge['first_neighbor']), (False, edge['last_neighbor'])):
            if neighbor is not None:
                arm['entry_neighbour' if is_start != reverse else 'exit_neighbour'] = neighbor
        return arm

    def _find_inlets(self):
        inlets = defaultdict(list)
        incoming = set(self.inlet_values) - {0}
        for root in self.pv:
            stack = [(root, end, frozenset()) for end, edge in self.graph[root].items()
                     if edge['value'] in incoming]
            while stack:
                start, end, upstream_labels = stack.pop()
                value = self.graph[start][end]['value']
                if value in upstream_labels:
                    continue
                used_labels = upstream_labels | {value}
                ports = [(start, end)]
                while end not in self.pv:
                    same, other = [], []
                    for next_node, edge in self.graph[end].items():
                        if next_node == start:
                            continue
                        label = edge['value']
                        if label == value:
                            same.append(next_node)
                        elif label in incoming - used_labels:
                            other.append(next_node)
                    if self.graph.degree(end) >= 3:
                        stack.extend((end, neighbor, used_labels) for neighbor in other)
                    if len(same) != 1:
                        break
                    if other or end in self.regions:
                        ports.clear()
                    start, end = end, same[0]
                    ports.append((start, end))
                inlets[value].append((root, ports))
        return inlets

    def _inlet_length(self, ports):
        return sum(self.graph[u][v]['row']['length_mm'] for u, v in ports)

    def _linear_neighbor(self, start, end):
        if end in self.pv or end in self.regions or self.graph.degree(end) != 2:
            return None
        return next(node for node in self.graph[end] if node != start)

    def _fork_arm(self, start, end):
        if end in self.pv or end in self.regions:
            return None, None
        edge = self.graph[start][end]
        value = edge['value']
        if value not in self.inlet_values:
            return None, None

        ports = [(start, end)]
        length = edge['row']['length_mm']
        while (neighbor := self._linear_neighbor(start, end)) is not None and neighbor not in self.pv:
            next_edge = self.graph[end][neighbor]
            if next_edge['value'] != value:
                break
            ports.append((end, neighbor))
            length += next_edge['row']['length_mm']
            start, end = end, neighbor
        return (value, ports) if length >= self.minimum_inlet_mm else (None, None)

    def _recover_inlet_forks(self):
        by_root = defaultdict(list)
        for candidates in self.inlets.values():
            for root, ports in candidates:
                by_root[root].append(ports)
        recovered = {}
        for root, candidates in by_root.items():
            if len(candidates) != 1 or self._inlet_length(candidates[0]) >= self.minimum_inlet_mm:
                continue
            stem = candidates[0]
            previous, fork = stem[-1]
            physical = self.context.graph
            if (fork in self.pv or fork in self.regions or fork not in physical
                    or physical.degree(fork) != len(self.inlet_values) + 1
                    or self.graph.degree(fork) != len(self.inlet_values) + 1):
                continue
            arms = dict(self._fork_arm(fork, node) for node in self.graph[fork] if node != previous)
            if arms.keys() != set(self.inlet_values):
                continue
            for entries in self.inlets.values():
                entries[:] = [(entry, ports) for entry, ports in entries if entry != root]
            for value, ports in arms.items():
                self.inlets[value].append((root, ports))
            recovered[root] = (fork, [(v, u) for u, v in reversed(stem)])
        return recovered

    def _anchor_inlets_at_fork(self):
        inlet_values = self.inlet_values
        if self.inlet_forks or any(len(self.inlets[value]) != 1 for value in inlet_values):
            return
        roots = {self.inlets[value][0][0] for value in inlet_values}
        if not roots <= nx.node_connected_component(self.pv, next(iter(roots))):
            return
        trunk, _ = self._common_trunk(roots)
        if not trunk:
            return
        fork, down = trunk[0]
        physical = self.context.graph
        if fork not in physical or fork in self.regions or physical.degree(fork) != len(self.inlet_values) + 1:
            return

        trunk_index = self.graph[fork][down]['row']['path_index']
        used_paths = {trunk_index}
        aligned = {}
        for value in inlet_values:
            root, ports = self.inlets[value][0]
            nodes = nx.shortest_path(self.pv, fork, root)
            prefix = list(zip(nodes, nodes[1:]))
            inlet_index = self.graph[ports[0][0]][ports[0][1]]['row']['path_index']
            prefix_length = self._inlet_length(prefix)
            if (inlet_index in used_paths or fork not in self.context.edges[inlet_index]
                    or any(self.graph[u][v]['row']['path_index'] != inlet_index for u, v in prefix)
                    or self._inlet_length(ports) <= prefix_length):
                return
            used_paths.add(inlet_index)
            aligned[value] = prefix + ports

        for value, ports in aligned.items():
            self.inlets[value] = [(fork, ports)]
        self.inlet_forks[fork] = (fork, [])

    def _selection(self, ports, value, roots, *, fork=None):
        u, v = ports[0]
        edge = self.graph[u][v]
        arm = self._arm(u, v)
        points = self.context.paths[arm['path_index']]
        span = arm['span']
        sample = span['sample_end'] if arm['reverse'] else span['sample_start']
        neighbor = arm.get('entry_neighbour')
        point = points[sample] if neighbor is None else (points[sample] + points[neighbor]) / 2
        inlet = value != self.values[self.trunk]
        if fork is not None:
            at_start = self.context.edges[arm['path_index']][0] == fork
            endpoint = 0 if at_start else len(points) - 1
            point = points[endpoint]
            if not inlet:
                key = 'sample_start' if at_start else 'sample_end'
                arm['span'] = dict(arm['span'], **{key: endpoint})
                arm.pop('entry_neighbour', None)
        related = [self.values[self.trunk], value] if inlet else list(self.values.values())
        event = dict(event_id=f'portal:{u!r}:{edge["row"]["path_index"]}',
                     kind='portal_inlet' if inlet else 'portal_common_trunk',
                     group_name=edge['row']['group_name'], point_mm=point.tolist(),
                     labels=sorted(set(related) - {0}))
        if inlet:
            first = 1 + max((i for i, (a, b) in enumerate(ports) if self.graph[a][b]['value'] != value), default=-1)
            ports = ports[first:]
            chain = [self._arm(a, b) for a, b in ports]
            for segment in chain:
                segment.pop('entry_neighbour', None)
                segment.pop('exit_neighbour', None)
            reference_u, reference_v = ports[0]
        else:
            chain = [arm, *(self._arm(a, b) for a, b in ports[1:])]
            reference_u, reference_v = next(((a, b) for a, b in ports if self.graph[a][b]['value'] == value), (u, v))
        reference = self.graph[reference_u][reference_v]
        choice = self.branches.selection(reference['row'], reverse=reference_u != reference['from_node'], event=event)
        choice.update(chain=chain, route_path_indices=list(dict.fromkeys(segment['path_index'] for segment in chain)),
                      branch_portal_root_count=len(roots))
        if fork is not None:
            choice['anchor_nodes'][0]['node_id'] = self.context.node_record(fork)['node_id']
            choice['branch_confluence_source'] = 'skeleton_fork'
        return choice

    def _can_flow(self, u, v):
        edge = self.graph[u][v]
        sign = edge['row']['flow_sign']
        return sign not in (-1, 1) or (sign == 1) == (u == edge['from_node'])

    def _directed_pv(self, *, allow_uncertain):
        reach = nx.DiGraph()
        reach.add_nodes_from(self.pv)
        for u, v, edge in self.pv.edges(data=True):
            if allow_uncertain or edge['row']['flow_sign'] in (-1, 1):
                reach.add_edges_from((a, b) for a, b in ((u, v), (v, u)) if self._can_flow(a, b))
        return reach

    @staticmethod
    def _shared_reach(reach, roots):
        return set.intersection(*(nx.descendants(reach, root) | {root} for root in roots))

    def _terminal_trunk(self, roots):
        reach = self._directed_pv(allow_uncertain=False)
        shared = reach.subgraph(self._shared_reach(reach, roots))
        starts = [node for node, degree in shared.in_degree() if degree == 0]
        if len(starts) != 1:
            return []
        node, = starts
        ports = []
        while True:
            possible = [other for other in self.pv[node] if self._can_flow(node, other)]
            if len(possible) != 1 or not shared.has_edge(node, possible[0]):
                return ports
            other, = possible
            ports.append((node, other))
            node = other

    def _common_trunk(self, roots):
        forks = []
        reach = self._directed_pv(allow_uncertain=True)
        reachable = self._shared_reach(reach, roots)
        for fork in reachable:
            if self.pv.degree(fork) < 3:
                continue
            routes = [nx.shortest_path(self.pv, root, fork) for root in roots]
            arriving = {route[-2] for route in routes if len(route) > 1}
            if len(set(reach[fork]) - arriving) < 2:
                continue
            common_length = 0
            for legs in zip(*(reversed(route) for route in routes)):
                if len(set(legs)) != 1:
                    break
                common_length += 1
            chain = routes[0][-common_length:]
            if len(chain) > 1:
                forks.append((fork, chain))
        first = [(fork, chain) for fork, chain in forks if not any(
            other != fork and all(other in nx.shortest_path(self.pv, root, fork) for root in roots)
            for other, _ in forks)]
        if len(first) != 1:
            return [], 'ambiguous_portal_confluence' if first else 'pv_first_split_not_found'
        _, chain = first[0]
        if any(node in self.regions for node in chain[1:-1]):
            return [], 'ambiguous_portal_confluence'
        return list(zip(chain, chain[1:])), ''

    def resolve(self, name, *, allow_terminal_trunk=False):
        value = self.values[name]
        if name != self.trunk:
            inlets = self.inlets[value]
            return ([self._selection(ports, value, {root}, fork=self.inlet_forks.get(root, (None,))[0])
                     for root, ports in inlets],
                    '' if inlets else 'portal_inlet_not_found')
        roots = {root for inlets in self.inlets.values() for root, ports in inlets
                 if self._inlet_length(ports) >= self.minimum_inlet_mm}
        if not roots:
            return [], 'portal_confluence_not_found'
        if not roots <= nx.node_connected_component(self.pv, next(iter(roots))):
            return [], 'ambiguous_portal_confluence'
        ports, reason = self._common_trunk(roots)
        if allow_terminal_trunk and reason == 'pv_first_split_not_found':
            ports = self._terminal_trunk(roots)
        if not ports:
            return [], reason
        fork, upstream = self.inlet_forks.get(ports[0][0], (None, []))
        choice = self._selection(upstream + ports, value, roots, fork=fork)
        if reason:
            choice.update(requested_anchor='portal_common_trunk', connection_fallback=True,
                          fallback_reason=reason, fallback_endpoint='downstream_terminal')
        return [choice], ''
