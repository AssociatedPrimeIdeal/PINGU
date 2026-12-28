from collections import defaultdict, deque

import networkx as nx
import numpy as np

from pingu.core.plane_rules import FH_BRANCH_POLICIES, placement_query
from pingu.runtime.tasks import check_cancelled


class LabelBranches:
    def __init__(self, context):
        self.context = context
        self.cache = {}
        self.audit = []

    def rows(self, value):
        if value in self.cache:
            return self.cache[value]
        rows = []
        for (index, label), spans in sorted(self.context.spans.items()):
            if label != value:
                continue
            for span in spans:
                row = self._interval_row(index, span)
                if row is not None:
                    rows.append(row)
        self.cache[value] = rows
        return rows

    def _interval_row(self, index, span):
        ctx = self.context
        info = ctx.infos[index] if index < len(ctx.infos) else {}
        group = str(info.get('group_name', ''))
        hierarchy = info.get('hierarchy', {})
        points = np.asarray(ctx.paths[index][span['sample_start']:span['sample_end'] + 1])
        if len(points) < 2:
            return None
        ends = tuple(ctx.edges[index][side == 'end'] if span.get('touches_path_' + side) else
                     (group, 'label_end', index, span['segment_index'], side) for side in ('start', 'end'))
        radii = ctx.trunk_radii(index, points)
        dl = np.linalg.norm(np.diff(points, axis=0), axis=1)
        support = float(np.sum(dl * (.5 * (radii[:-1] + radii[1:]) + .5 * ctx.trunk_spacing.min()) ** 2))
        return dict(path_index=index, span=span, points=points, nodes=ends, closed=ends[0] == ends[1],
                    length_mm=float(dl.sum()), support_mm3=support, flow_sign=hierarchy.get('flow_sign'),
                    direction_status=hierarchy.get('direction_status'), group_name=group)

    @staticmethod
    def identity(row):
        return row['path_index'], row['span']['segment_index']

    def extent(self, value, spans):
        rows = self.rows(value)
        network = nx.Graph()
        by_id = {self.identity(row):row for row in rows}
        for row in rows:
            network.add_edge(*row['nodes'])
        nodes = set()
        for span in spans:
            row = by_id.get((span['path_index'],span['segment_index']))
            if row:
                nodes.update(nx.node_connected_component(network,row['nodes'][0]))
        points = [row['points'] for row in rows if set(row['nodes']).intersection(nodes)]
        return float(np.ptp(np.vstack(points),axis=0).max(initial=0.)) if points else 0.

    def selection(self, row, *, reverse=False, event=None):
        span = dict(row['span'])
        arm = dict(path_index=row['path_index'], span=span, reverse=bool(reverse))
        points = row['points'][::-1] if reverse else row['points']
        result = dict(chain=[arm], anchor_nodes=[], boundary_path_indices=[],
            route_path_indices=[row['path_index']], branch_route_schema='pingu.label_branch.v1',
            selection_scope='label',
            branch_path_index=row['path_index'], branch_segment_index=span['segment_index'],
            branch_support_mm3=row['support_mm3'], branch_length_mm=row['length_mm'],
            branch_start_point_mm=points[0].tolist(), branch_end_point_mm=points[-1].tolist(),
            branch_flow_sign=row['flow_sign'], branch_closed=bool(row['closed']))
        if event:
            result.update(connection_id=event['event_id'], connection_kind=event['kind'],
                connected_labels=event['labels'],
                anchor_nodes=[dict(group_name=event['group_name'],node_id=event.get('node_id'),
                    point_mm=event['point_mm'])],
                boundary_path_indices=sorted({p['path_index'] for p in event.get('boundary_ports',[])}),
                branch_reference_component_extent_mm=event.get('reference_component_extent_mm'))
        return result

    def targets(self, selection, spec):
        arm = selection['chain'][0]
        points = self.context.paths[arm['path_index']][arm['span']['sample_start']:arm['span']['sample_end']+1]
        points = points[::-1] if arm['reverse'] else points
        arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        length = arc[-1]
        distances = [length*f for f in spec['fractions']] if spec['position']=='fractions' else [spec.get('offset_mm',5.)]
        if spec['position']=='before_end':
            distances = [length-spec.get('offset_mm',5.)]
        if spec.get('fraction_reference')=='flow_end':
            distances = [length-d for d in distances]
        if spec['position'] != 'fractions' and spec.get('offset_mm', 5.) > length:
            distances = [length / 2]
        if any(d<0 or d>length for d in distances):
            return None
        locations, normals = [], []
        for distance in distances:
            locations.append([np.interp(distance,arc,points[:,axis]) for axis in range(3)])
            lo,hi = max(0.,distance-.5),min(length,distance+.5)
            normal = np.array([np.interp(hi,arc,points[:,axis])-np.interp(lo,arc,points[:,axis]) for axis in range(3)])
            normals.append(normal/max(np.linalg.norm(normal),1e-12))
        return np.asarray(locations),np.asarray(normals)

    def choose(self, choices, spec, reason='no_label_branch'):
        if not choices:
            return [],reason
        outlet = spec.get('query', {}).get('direction', 'out' if spec['anchor'] == 'flow_outlet_branch' else 'in') == 'out'
        endpoint_selection = 'outlet_selection' if outlet else 'inlet_selection'
        mode = spec.get(endpoint_selection)
        if mode in {'lowest_z', 'highest_fh', 'leftmost', 'rightmost', 'anterior'}:
            point = 'branch_end_point_mm' if outlet else 'branch_start_point_mm'
            axis = {'lowest_z': 2, 'highest_fh': 2, 'anterior': 1}.get(mode, 0)
            extreme = max if mode in {'highest_fh', 'rightmost'} else min
            target = extreme(row[point][axis] for row in choices)
            choices = [row for row in choices if abs(row[point][axis] - target) <= 1e-6]
            detail = {'lowest_z': 'minimum_z_mm', 'highest_fh': 'maximum_fh_mm',
                      'anterior': 'minimum_y_mm'}.get(mode, 'selected_x_mm')
            self.audit.append({endpoint_selection: mode, detail: target, 'candidate_count': len(choices)})
        policy = spec.get('path_selection','unique')
        if policy in FH_BRANCH_POLICIES:
            eligible = []
            for candidate in choices:
                delta = np.abs(np.asarray(candidate['branch_end_point_mm']) -
                               np.asarray(candidate['branch_start_point_mm']))
                if policy == 'hf_longest' and (delta[2] <= 1e-8 or delta[2] + 1e-8 < max(delta[0], delta[1])):
                    continue
                candidate['branch_hf_span_mm'] = float(delta[2])
                eligible.append(candidate)
            self.audit.append(dict(hf_candidates=[dict(path_index=c['branch_path_index'],
                length_mm=c['branch_length_mm'],hf_span_mm=c['branch_hf_span_mm']) for c in eligible]))
            if not eligible:
                return [], 'hf_branch_not_found'
            hf_span = max(c['branch_hf_span_mm'] for c in eligible)
            tied = [c for c in eligible if abs(c['branch_hf_span_mm'] - hf_span) <= 1e-6]
            longest = max(c['branch_length_mm'] for c in tied)
            tied = [c for c in tied if abs(c['branch_length_mm'] - longest) <= 1e-6]
            return (tied, '') if len(tied) == 1 else ([], 'ambiguous_label_branch')
        if policy=='all':
            return choices,''
        if policy=='unique':
            return (choices,'') if len(choices)==1 else ([], 'ambiguous_label_branch')
        choices.sort(key=lambda row:(-row['branch_support_mm3'],-row['branch_length_mm'],
            tuple(row['branch_start_point_mm']),tuple(row['branch_end_point_mm'])))
        best = choices[0]
        first = self.targets(best,spec)
        for other in choices[1:]:
            if other['branch_support_mm3'] < .9*best['branch_support_mm3']:
                break
            second = self.targets(other,spec)
            if first is None or second is None:
                return [],'ambiguous_label_branch'
            shifts = np.linalg.norm(first[0]-second[0],axis=1)
            angles = np.degrees(np.arccos(np.clip(np.abs(np.sum(first[1]*second[1],axis=1)),0.,1.)))
            radii = self.context.trunk_radii(best['branch_path_index'],first[0])
            if np.any(shifts>np.maximum(2*self.context.trunk_spacing.max(),radii)) or np.any(angles>30.):
                self.audit.append(dict(reason='ambiguous_label_branch',target_shift_mm=float(shifts.max()),
                    normal_angle_deg=float(angles.max())))
                return [],'ambiguous_label_branch'
        return [best],''

    def volume_connections(self, rows, value, expected):
        ctx = self.context
        if ctx.trunk_segmentation is None:
            return [],0
        volume = np.asarray(ctx.trunk_segmentation)
        shape = np.asarray(volume.shape)
        steps = np.vstack((np.eye(3,dtype=int),-np.eye(3,dtype=int)))
        threshold = 2*float(ctx.trunk_spacing.min())
        choices, weak = [],0
        for row in rows:
            for reverse,point in ((False,row['points'][0]),(True,row['points'][-1])):
                voxel = np.rint((point-np.asarray(ctx.trunk_origin))/ctx.trunk_spacing).astype(int)
                if np.any(voxel<0) or np.any(voxel>=shape) or volume[tuple(voxel)]!=value:
                    continue
                for step in steps:
                    neighbor = voxel+step
                    if np.any(neighbor<0) or np.any(neighbor>=shape):
                        continue
                    label = int(volume[tuple(neighbor)])
                    if label not in expected:
                        continue
                    seen = {tuple(neighbor)};queue = deque(seen)
                    lo = neighbor.copy();hi = neighbor.copy();extent = 0.
                    while queue and extent<threshold:
                        check_cancelled()
                        current = np.asarray(queue.popleft())
                        for direction in steps:
                            test = current+direction;key = tuple(test)
                            if key in seen or np.any(test<0) or np.any(test>=shape) or volume[key]!=label:
                                continue
                            seen.add(key);queue.append(key)
                            lo = np.minimum(lo,test);hi = np.maximum(hi,test)
                            extent = float(np.max((hi-lo)*ctx.trunk_spacing))
                            if extent>=threshold:
                                break
                    if extent<threshold:
                        weak += 1
                        continue
                    event = dict(event_id='volume_interface:'+repr(row['nodes'][int(reverse)]),
                        kind='label_volume_interface',labels=sorted((value,label)),point_mm=point.tolist(),
                        group_name=row['group_name'],boundary_ports=[],reference_component_extent_mm=extent)
                    choices.append((row,reverse,event))
        return choices,weak

    def references(self, name, value, spec, *, graph_only=False):
        ctx, rows = self.context,self.rows(value)
        query = placement_query(name, spec)
        reference_labels = query.get("references", spec.get("reference_labels", ()))
        policy = query.get("connection_policy", "interface")
        expected = {int(ctx.labels[token]) for token in reference_labels if token in ctx.labels}
        graph_choices = self._pattern_choices(query.get("patterns", ()))
        if graph_choices and policy == "prefer_junction":
            return self.choose(graph_choices, spec, "mca_exit_not_found")
        by_id = {self.identity(row):row for row in rows}
        candidates, weak = [],0
        for source in ctx.observed_connections()[0]:
            foreign = expected.intersection(source['labels'])
            if not foreign or value not in source['selected']:
                continue
            extent = max((self.extent(label,[s for s,_ in source['selected'].get(label,[])]) for label in foreign),default=0.)
            if extent < 2*float(ctx.trunk_spacing.min()):
                weak += 1
                continue
            event = dict(source,reference_component_extent_mm=extent)
            if policy == 'merge' and source['kind'] == 'junction_region':
                for port in source['boundary_ports']:
                    if value not in port['labels'] or not expected.intersection(port['labels']):
                        continue
                    reverse = port['labels'][0] == value
                    distance_key = 'end_distance_mm' if reverse else 'start_distance_mm'
                    target = port['distance_mm']
                    options = [r for r in rows if r['path_index'] == port['path_index'] and
                               (r['span'][distance_key] <= target if reverse else r['span'][distance_key] >= target)]
                    if options:
                        row = min(options, key=lambda r: abs(r['span'][distance_key] - target))
                        candidates.append((row, reverse, dict(event, labels=port['labels'],
                            point_mm=port['point_mm'], boundary_ports=[port], kind='label_boundary')))
                continue
            for span,reverse in source['selected'][value]:
                row = by_id.get((span['path_index'],span['segment_index']))
                if row:
                    candidates.append((row,reverse,event))
        if not graph_only and (policy != "prefer_junction" or not candidates):
            volume, volume_weak = self.volume_connections(rows, value, expected)
            candidates.extend(volume)
            weak += volume_weak
        unique = {}
        for row,reverse,event in candidates:
            if policy == "merge" and self._enclosed_reference(row, reverse, value, expected):
                continue
            key = self.identity(row)+(bool(reverse),)
            priority = (event['kind']=='junction_region',event['kind']!='label_volume_interface',len(event['labels']))
            if key not in unique or priority>unique[key][0]:
                unique[key] = priority,self.selection(row,reverse=reverse,event=event)
        choices = [item[1] for item in unique.values()]
        self.audit.append({"reference_candidates": [
            {"path_index": c["branch_path_index"], "segment_index": c["branch_segment_index"],
             "kind": c["connection_kind"], "labels": c["connected_labels"],
             "connection_mm": c["anchor_nodes"][0]["point_mm"]}
            for c in choices
        ]})
        for selection in choices:
            selection['reference_labels'] = list(reference_labels)
        if policy == 'merge':
            by_path = defaultdict(list)
            known = {candidate["branch_path_index"] for candidate in graph_choices}
            for candidate in graph_choices + [c for c in choices if c["branch_path_index"] not in known]:
                by_path[candidate['branch_path_index']].append(candidate)
            choices = []
            ambiguous = 0
            for options in by_path.values():
                if len(options) > 1:
                    options = [c for c in options if c['branch_flow_sign'] in (-1, 1)
                               and c['chain'][0]['reverse'] == (c['branch_flow_sign'] == -1)]
                if len(options) == 1:
                    choices.extend(options)
                else:
                    ambiguous += 1
            if ambiguous:
                self.audit.append(dict(failed_origins=ambiguous))
                if not choices or spec.get('path_selection') == 'all':
                    return choices, 'ambiguous_label_branch'
        if policy == "prefer_junction":
            if not choices:
                return [], 'label_reference_too_short' if weak else 'label_reference_not_found'
            return self.choose(choices, spec, 'mca_exit_not_found')
        if spec.get('path_selection')=='all':
            return choices, '' if choices else 'label_reference_too_short' if weak else 'label_reference_not_found'
        return self.choose(choices,spec,'label_reference_too_short' if weak else 'label_reference_not_found')

    def _rooted_reference_entries(self, rows, target, reference):
        from pingu.algorithms.planes import _sample_path_labels

        ctx = self.context
        ref = ctx.labels.get(reference)
        if ref is None:
            return []

        def node(path, sample):
            if sample == 0:
                return ctx.edges[path][0]
            if sample == len(ctx.paths[path]) - 1:
                return ctx.edges[path][1]
            return ("sample", path, sample)

        network = nx.Graph()
        positions, arrivals, labels = {}, defaultdict(list), {}
        for path, ends in ctx.edges.items():
            points, arc = ctx.paths[path], ctx.cums[path]
            if ctx.trunk_segmentation is None:
                sampled = np.zeros(len(points), dtype=int)
                for value in (int(ref), target):
                    for span in ctx.spans.get((path, value), []):
                        sampled[span["sample_start"]:span["sample_end"] + 1] = value
            else:
                sampled = _sample_path_labels(points, ctx.trunk_segmentation, ctx.trunk_spacing, ctx.trunk_origin)
            labels[path] = sampled
            bounds = np.flatnonzero(np.diff(np.r_[False, sampled == ref, False]))
            for start, stop in bounds.reshape(-1, 2):
                end = stop - 1
                left, right = node(path, start), node(path, end)
                weight = float(arc[end] - arc[start])
                if not network.has_edge(left, right) or weight < network[left][right]["weight"]:
                    network.add_edge(left, right, weight=weight, path=path)
                positions[left], positions[right] = points[start], points[end]
                for vertex in (left, right):
                    arrivals[vertex].append((vertex, 0., path))
            for vertex, end, inside in zip(ends, (0, len(points) - 1), (1, len(points) - 2)):
                if sampled[end] == target and sampled[inside] == ref:
                    arrivals[vertex].append((node(path, inside), abs(float(arc[end] - arc[inside])), path))

        if not positions:
            return []
        lowest = min(point[2] for point in positions.values())
        roots = [vertex for vertex, point in positions.items() if abs(point[2] - lowest) <= 1e-6]
        distances, approaches = nx.multi_source_dijkstra(network, roots, weight="weight")
        choices = []
        for row in rows:
            path, span = row["path_index"], row["span"]
            points, arc = ctx.paths[path], ctx.cums[path]
            for reverse, sample in enumerate((span["sample_start"], span["sample_end"])):
                adjacent = sample + (1 if reverse else -1)
                point = points[sample]
                if not 0 <= adjacent < len(points):
                    candidates = [entry for entry in arrivals[node(path, sample)] if entry[2] != path]
                    adjacent = None
                elif labels[path][adjacent] == ref:
                    candidates = [(node(path, adjacent), abs(float(arc[sample] - arc[adjacent])) / 2, path)]
                    point = (point + points[adjacent]) / 2
                else:
                    continue
                reachable = [(distances[vertex] + gap, index, vertex)
                             for vertex, gap, index in candidates if vertex in distances]
                if not reachable:
                    continue
                distance, ref_path, vertex = min(reachable, key=lambda row: row[:2])
                approach = approaches[vertex]
                reference_paths = [network[a][b]["path"] for a, b in zip(approach, approach[1:])]
                endpoint = node(path, sample)
                event = dict(event_id=f"rooted_reference:{path}:{sample}", group_name=row["group_name"],
                             kind="reference_path_boundary" if adjacent is not None else "reference_shared_node",
                             labels=[int(ref), target], point_mm=point.tolist(),
                             node_id=endpoint[2] if endpoint[1] == "node" else None,
                             boundary_ports=[{"path_index": i} for i in sorted({path, ref_path})])
                choice = self.selection(row, reverse=bool(reverse), event=event)
                if adjacent is not None:
                    choice["chain"][0]["entry_neighbour"] = adjacent
                choice.update(reference_labels=[reference], branch_entry_point_mm=point.tolist(),
                              branch_reference_distance_mm=float(distance),
                              branch_reference_paths=list(dict.fromkeys([*reference_paths, ref_path])),
                              branch_reference_origin_mm=positions[approach[0]].tolist())
                choices.append(choice)
        return choices

    def _proximal_intervals(self, entry, rows, minimum_mm):
        if len(entry["chain"]) != 1 or entry["branch_length_mm"] >= minimum_mm:
            return [entry]
        stem, = entry["chain"]
        path = stem["path_index"]
        reverse = stem["reverse"]
        if not stem["span"].get("touches_path_start" if reverse else "touches_path_end"):
            return []
        node = self.context.edges[path][not reverse]
        outlets = [row for row in rows if row["path_index"] != path and not row["closed"]
                   and row["flow_sign"] in (-1, 1) and row["nodes"][row["flow_sign"] == -1] == node
                   and row["length_mm"] >= minimum_mm]
        self.audit.append(dict(inlet_stem_path_index=path,
                               local_outlet_path_indices=[row["path_index"] for row in outlets]))
        return [
            {**entry, **self.selection(row, reverse=row["flow_sign"] == -1),
             "anchor_nodes": entry["anchor_nodes"], "boundary_path_indices": entry["boundary_path_indices"],
             "branch_entry_point_mm": entry.get("branch_entry_point_mm", entry["branch_start_point_mm"]),
             "branch_inlet_stem_path_index": path}
            for row in outlets
        ]

    def _proximal_sources(self, name, value, spec, query, options):
        references = query["references"]
        if options.get("reference_origin") == "lowest_fh":
            entries = self._rooted_reference_entries(self.rows(value), value, references[0])
        else:
            entries, _ = self.references(name, value, dict(spec, path_selection="all"), graph_only=True)
        yield "reference", entries

        if alternatives := options.get("fallback_references"):
            alternative_query = dict(query, references=alternatives, patterns=[])
            entries, _ = self.references(name, value, dict(spec, query=alternative_query, path_selection="all"),
                                         graph_only=True)
            yield "alternate_reference", entries

        if spec.get("connection_fallback") == "flow_endpoint":
            entries = self._flow_endpoint_choices(self.rows(value), True, {"fallback_endpoint": "flow_start"})
            yield "flow_inlet", entries

    @staticmethod
    def _proximal_rank(candidate, inlet_rank, source):
        chord = np.subtract(candidate["branch_end_point_mm"], candidate["branch_start_point_mm"])
        length = np.linalg.norm(chord)
        headward = round(float(chord[2] / length), 6) if length else -1.
        point = candidate.get("branch_entry_point_mm")
        if point is None:
            nodes = candidate["anchor_nodes"]
            point = nodes[0]["point_mm"] if nodes else candidate["branch_start_point_mm"]
        sign = -1 if inlet_rank == "x_high" else 1 if inlet_rank == "x_low" else 0
        tie_break = (-candidate["branch_length_mm"] if source == "flow_inlet"
                     else candidate.get("branch_reference_distance_mm", float("inf")))
        return -headward, round(sign * point[0], 5), round(tie_break, 6)

    def proximal_connection(self, name, value, spec, query, is_supported):
        options = query["proximal"]
        rows = self.rows(value)
        minimum_mm = options["min_length_voxels"] * float(self.context.trunk_spacing.min())
        if options.get("rank") is None:
            entries, reason = self.references(name, value, spec)
            results = []
            for entry in entries:
                local = self._proximal_intervals(entry, rows, minimum_mm)
                results.append(local[0] if len(local) == 1 else entry)
            return results, reason

        supported = is_supported if is_supported is not None else lambda candidate: True
        for source, entries in self._proximal_sources(name, value, spec, query, options):
            candidates = [local for entry in entries for local in self._proximal_intervals(entry, rows, minimum_mm)
                          if supported(local)]
            if not candidates:
                continue
            if options["rank"] == "anterior" and len(candidates) > 1:
                entries = [
                    (candidate.get("branch_inlet_stem_path_index", candidate["branch_path_index"]),
                     tuple(candidate.get("branch_entry_point_mm", candidate["branch_start_point_mm"])))
                    for candidate in candidates
                ]
                if len(set(entries)) > 1:
                    coordinates = [round(point[1], 5) for _, point in entries]
                    most_anterior = min(coordinates)
                    self.audit.append(dict(entry_source=source, anterior_candidates=[
                        dict(path_index=candidate["branch_path_index"], inlet_ap_mm=coordinate)
                        for candidate, coordinate in zip(candidates, coordinates)]))
                    candidates = [candidate for candidate, coordinate in zip(candidates, coordinates)
                                  if coordinate == most_anterior]
            ranked = [(self._proximal_rank(candidate, options.get("inlet_rank"), source), candidate)
                      for candidate in candidates]
            self.audit.append(dict(entry_source=source, headward_candidates=[
                dict(path_index=row["branch_path_index"], headward_alignment=-rank[0]) for rank, row in ranked]))
            best = min(rank for rank, _ in ranked)
            selected = [row for rank, row in ranked if rank == best]
            if len(selected) != 1:
                return [], "ambiguous_proximal_connection"
            if source != "reference":
                selected[0].update(connection_fallback=True, fallback_reason="no_supported_primary_reference")
            return selected, ""
        return [], "no_supported_proximal_connection"

    def _junction_options(self, roles, selected, kind):
        from pingu.algorithms.planes.anatomy import JunctionArms

        if "junction_arms" not in self.cache:
            self.cache["junction_arms"] = JunctionArms(self)
        junctions = self.cache["junction_arms"]
        values = [{int(self.context.labels[name]) for name in names if name in self.context.labels}
                  for names, _ in roles]
        matches = junctions.match([(labels, outward) for labels, (_, outward) in zip(values, roles)])
        options = []
        for node, arms in matches:
            choice = junctions.selection(node, arms, selected, kind)
            choice["path_selection"] = "anatomical_junction"
            self.audit.append(dict(junction=self.context.node_record(node), ports=[
                dict(label=arm["label"], path_index=arm["first_edge"], outgoing=arm["outgoing"])
                for arm in arms], selected_path=choice["branch_path_index"]))
            options.append((choice, arms))
        return options

    def _pattern_choices(self, alternatives_by_group, *, deduplicate=True):
        choices = []
        for alternatives in alternatives_by_group:
            for pattern in alternatives:
                roles = [(role["labels"], role["direction"] == "out") for role in pattern["roles"]]
                options = self._junction_options(roles, pattern["arm"], pattern.get("evidence", "matched_junction"))
                for choice, arms in options:
                    if "reference_role" in pattern:
                        index = pattern["reference_role"]
                        choice.update(reference_labels=list(roles[index][0]),
                                      branch_ica_connection_path_index=arms[index]["first_edge"])
                    choices.append(choice)
                if options:
                    break
        if not deduplicate:
            return choices
        return list({(c["branch_path_index"], c["branch_segment_index"], c["chain"][0]["reverse"]): c
                     for c in choices}.values())

    def _enclosed_reference(self, row, reverse, value, reference):
        index = row["path_index"]
        spans = [(span["sample_start"], span["sample_end"], label)
                 for label, span in self.cache["junction_arms"].spans[index]]
        target = row["span"]["sample_start"], row["span"]["sample_end"], value
        for left, island, right in zip(spans, spans[1:], spans[2:]):
            if island[2] in reference and left[2] == right[2] == value:
                contiguous = left[1] + 1 == island[0] and island[1] + 1 == right[0]
                if contiguous and (left if reverse else right) == target:
                    return True
        return False

    def connected_trunk(self, value, references):
        ctx = self.context
        daughter_labels = {ctx.labels[name] for name in references if name in ctx.labels}
        daughter_paths = set()
        daughter_samples, daughter_nodes = defaultdict(set), defaultdict(set)
        for (path, label), spans in ctx.spans.items():
            if label not in daughter_labels:
                continue
            daughter_paths.add(path)
            for span in spans:
                for end, side in enumerate(('start', 'end')):
                    sample = span['sample_' + side]
                    daughter_samples[path, end, sample].add((label, path))
                    if span['touches_path_' + side]:
                        daughter_nodes[ctx.edges[path][end]].add((label, path))

        rows = [row for row in self.rows(value) if not row['closed']]
        at_node = defaultdict(list)
        for index, row in enumerate(rows):
            for end, node in enumerate(row['nodes']):
                if node in ctx.graph:
                    at_node[node].append((index, end))

        choices = {}
        for index, row in enumerate(rows):
            path, span = row['path_index'], row['span']
            for end, node in enumerate(row['nodes']):
                sample = span['sample_end'] + 1 if end else span['sample_start'] - 1
                same_path = daughter_samples.get((path, 1 - end, sample), set())
                at_junction = {ref for ref in daughter_nodes.get(node, ()) if ref[1] != path}
                if not same_path and not at_junction:
                    continue

                trunks = []
                if same_path and not at_junction:
                    trunks = [(other, side) for other, side in at_node.get(row['nodes'][1 - end], ())
                              if rows[other]['path_index'] not in daughter_paths]
                for key in trunks or [(index, end)]:
                    choice = choices.setdefault(key, dict(refs=set(), separate=False, neighbour=None))
                    choice['refs'].update(same_path | at_junction)
                    choice['separate'] |= bool(trunks or (at_junction and path not in daughter_paths))
                    if same_path and key == (index, end):
                        choice['neighbour'] = sample

        if not choices:
            return [], 'mpa_daughter_connection_not_found'

        def rank(choice):
            return choice['separate'], len({label for label, _ in choice['refs']})

        best_rank = max(map(rank, choices.values()))
        best = [key for key, choice in choices.items() if rank(choice) == best_rank]
        self.audit.append(dict(pulmonary_trunk_candidates=[
            dict(path_index=rows[index]['path_index'], segment_index=rows[index]['span']['segment_index'],
                 connection_at_path_end=bool(end), separate_trunk=choice['separate'],
                 daughter_paths=sorted({path for _, path in choice['refs']}),
                 daughter_labels=sorted({label for label, _ in choice['refs']}))
            for (index, end), choice in choices.items()]))
        if len(best) != 1:
            return [], 'ambiguous_mpa_daughter_connection'

        index, end = best[0]
        row, choice = rows[index], choices[best[0]]
        path, segment = self.identity(row)
        kind = 'pulmonary_trunk_junction' if choice['separate'] else 'pulmonary_label_boundary'
        node = row['nodes'][end]
        event = dict(event_id=f'connected_trunk:{path}:{segment}:{end}', kind=kind,
                     group_name=row['group_name'], labels=sorted({value} | {label for label, _ in choice['refs']}),
                     node_id=node[2] if node[1] == 'node' else None,
                     point_mm=row['points'][-1 if end else 0].tolist(),
                     boundary_ports=[dict(path_index=i) for i in sorted({i for _, i in choice['refs']})])
        selection = self.selection(row, reverse=end, event=event)
        selection['reference_labels'] = list(references)
        if choice['neighbour'] is not None:
            selection['chain'][0]['entry_neighbour'] = choice['neighbour']
        return [selection], ''

    def confluence_arm(self, spec, query):
        trunk, inlets = query['trunk'], query['inlets']
        matches,reason = self.context.match_confluence([*inlets, trunk])
        reason = {'landmark_not_found':'portal_confluence_not_found',
                  'ambiguous_landmark':'ambiguous_portal_confluence'}.get(reason,reason)
        value = int(self.context.labels.get(trunk,0))
        by_id = {self.identity(row):row for row in self.rows(value)}
        choices = []
        for match in matches:
            if any(self.extent(int(self.context.labels[name]),[match['arms'][name]['span']]) <
                   2*float(self.context.trunk_spacing.min()) for name in inlets):
                reason = 'label_reference_too_short'
                continue
            arm = match['arms'][trunk]
            row = by_id[(arm['path_index'],arm['span']['segment_index'])]
            point = self.context.paths[arm['path_index']][-1 if arm['reverse'] else 0]
            event = dict(event_id='portal_confluence:'+repr(match['nodes']),kind='portal_confluence_branch',
                labels=sorted(int(self.context.labels[name]) for name in (*inlets, trunk)),
                group_name=row['group_name'],point_mm=np.asarray(point).tolist(),boundary_ports=[])
            selection = self.selection(row,reverse=arm['reverse'],event=event)
            selection['reference_labels'] = list(inlets)
            selection['matched_arms'] = {name:arm['path_index'] for name,arm in match['arms'].items()}
            choices.append(selection)
        return self.choose(choices,spec,reason or 'portal_confluence_not_found')

    def confluence_route(self, name, spec, query):
        from pingu.algorithms.planes.anatomy import ConfluenceRoutes

        trunk, inlets = query["trunk"], query["inlets"]
        names = (*inlets, trunk)
        is_trunk = query["part"] == "trunk"
        kind = "portal_common_trunk" if is_trunk else "portal_inlet"
        options = self._junction_options([((v,), v == trunk) for v in names], names.index(name), kind)
        if len(options) == 1:
            choice, arms = options[0]
            next_node = arms[-1]["end_node"]
            inlet_labels = {self.context.labels.get(v) for v in inlets}
            further_inlet = self.cache["junction_arms"].has_inlet(next_node, inlet_labels,
                exclude=arms[-1]["last_edge"])
            terminal = self.context.graph.degree(next_node) < 3
            fallback_enabled = spec.get("connection_fallback") == "flow_endpoint"
            if not further_inlet and (not is_trunk or not terminal or fallback_enabled):
                choice["branch_confluence_source"] = "skeleton_fork"
                choice["branch_portal_root_count"] = 1
                if is_trunk and terminal:
                    choice.update(connection_fallback=True, fallback_reason="pv_first_split_not_found",
                                  requested_anchor=spec["anchor"], fallback_endpoint="downstream_terminal")
                return [choice], ""
        cache_key = ('confluence_routes', trunk, tuple(inlets))
        if cache_key not in self.cache:
            self.cache[cache_key] = ConfluenceRoutes(self, trunk, inlets)
        routes = self.cache[cache_key]
        choices, reason = routes.resolve(name, allow_terminal_trunk=spec.get('connection_fallback') == 'flow_endpoint')
        self.audit.append(dict(portal_inlets={key: len(routes.inlets[value])
                                               for key, value in routes.values.items() if key != trunk},
                               portal_cyclic_blocks=len(routes.regions),
                               selected_routes=[choice['route_path_indices'] for choice in choices]))
        return choices, reason

    def _downstream_of_outlet(self, choice, trunk):
        from pingu.algorithms.planes import _sample_path_labels

        ctx = self.context
        pv = ctx.labels.get(trunk)
        if pv is None or ctx.trunk_segmentation is None:
            return False
        arm = choice['chain'][0]
        index = arm['path_index']
        points, arc = ctx.paths[index], ctx.cums[index]
        reverse = arm['reverse']
        end = arm['span']['sample_start' if reverse else 'sample_end']
        step = -1 if reverse else 1
        ahead = np.arange(end + step, -1 if reverse else len(points), step)
        ahead = ahead[np.abs(arc[ahead] - arc[end]) <= 2 * ctx.trunk_spacing.min()]
        labels = _sample_path_labels(points[ahead], ctx.trunk_segmentation,
                                     ctx.trunk_spacing, ctx.trunk_origin)
        first = next((label for label in labels if label > 0), None)
        return first == pv

    def _flow_endpoint_choices(self, rows, inlet, provenance):
        incoming, outgoing, uncertain = defaultdict(set), defaultdict(set), defaultdict(set)
        for index, row in enumerate(rows):
            if row['flow_sign'] in (-1, 1):
                u, v = row['nodes'][::row['flow_sign']]
                outgoing[u].add(index); incoming[v].add(index)
            else:
                for node in row['nodes']:
                    uncertain[node].add(index)
        choices = []
        for index, row in enumerate(rows):
            if row['flow_sign'] not in (-1, 1):
                continue
            reverse = row['flow_sign'] == -1
            endpoint = row['nodes'][int(reverse) if inlet else int(not reverse)]
            neighbours = incoming[endpoint] if inlet else outgoing[endpoint]
            if neighbours or uncertain[endpoint]-{index}:
                continue
            selection = self.selection(row, reverse=reverse)
            selection.update(provenance)
            choices.append(selection)
        return choices

    def _prefer_connected_outlets(self, choices, trunk):
        if len(choices) <= 1:
            return choices
        preferred = [choice for choice in choices if self._downstream_of_outlet(choice, trunk)]
        self.audit.append(dict(portal_outlet_candidates=len(choices),
                               outlet_candidates_leading_to_pv=len(preferred)))
        return preferred or choices

    def flow_endpoint_fallback(self, name, value, spec, missing_reason):
        query = placement_query(name, spec)
        confluence_inlet = query["kind"] == "confluence" and query.get("part") == "inlet"
        inlet = not confluence_inlet and query.get("fallback_direction") != "out"
        endpoint_name = 'flow_start' if inlet else 'flow_end'
        effective = {key: item for key, item in spec.items() if key not in {'connection_fallback', 'query'}}
        effective.update(path_selection='unique', anchor='flow_inlet_branch' if inlet else 'label_branch')
        if inlet:
            if effective['position'] in {'fractions', 'random'}:
                effective['fraction_reference'] = 'flow_start'
        elif confluence_inlet and spec['position'] == 'fractions':
            effective['fraction_reference'] = 'flow_end'
        else:
            effective['position'] = 'before_end'
        provenance = dict(placement_spec=effective, connection_fallback=True,
            requested_anchor=spec['anchor'], fallback_reason=missing_reason, fallback_endpoint=endpoint_name,
            branch_selection_anchor='flow_inlet_branch' if inlet else 'flow_outlet_branch')
        rows = self.rows(value)
        choices = self._flow_endpoint_choices(rows, inlet, provenance)
        if confluence_inlet:
            choices = self._prefer_connected_outlets(choices, query['trunk'])
        missing = ('flow_direction_unavailable' if rows and not any(row['flow_sign'] in (-1, 1) for row in rows)
                   else 'flow_endpoint_branch_not_found')
        chosen, reason = self.choose(choices, effective, missing)
        point_key = 'branch_start_point_mm' if inlet else 'branch_end_point_mm'
        self.audit.append(dict(connection_fallback='flow_endpoint', fallback_reason=missing_reason,
            endpoint=endpoint_name, candidate_count=len(choices), selected_count=len(chosen), reason=reason,
            endpoint_candidates=[dict(path_index=choice['branch_path_index'],
                segment_index=choice['branch_segment_index'], point_mm=choice[point_key]) for choice in choices]))
        return chosen, reason

    def resolve(self, name, spec, *, is_supported=None):
        self.audit = []
        value = int(self.context.labels.get(name,int(name) if str(name).isdigit() else 0))
        rows = self.rows(value)
        self.audit.append(dict(candidates=[dict(path_index=row['path_index'],segment_index=row['span']['segment_index'],
            length_mm=row['length_mm'],support_mm3=row['support_mm3'],closed=row['closed'],
            flow_sign=row['flow_sign']) for row in rows]))
        anchor = spec['anchor']
        query = placement_query(name, spec)
        kind = query["kind"]
        if kind == "connected_trunk":
            options = self._pattern_choices(query.get("patterns", ()), deduplicate=False)
            choices, reason = (options, "") if len(options) == 1 else self.connected_trunk(value, query["references"])
            if reason == 'mpa_daughter_connection_not_found' and spec.get('connection_fallback', 'flow_endpoint') == 'flow_endpoint':
                connection_audit = self.audit
                effective = dict(spec, anchor='flow_outlet_branch', scope='label',
                                 path_selection='unique', fraction_reference='flow_end')
                effective.pop('query', None)
                choices, outcome = self.resolve(name, effective)
                self.audit = connection_audit + [dict(connection_fallback='flow_outlet_branch',
                    fallback_reason=reason, selected_count=len(choices))] + self.audit
                for selection in choices:
                    selection.update(placement_spec=effective, requested_anchor=anchor,
                        connection_fallback=True, fallback_reason=reason, fallback_endpoint='flow_end')
                return choices, outcome
        elif kind == 'endpoint' and query.get('rank'):
            from pingu.algorithms.planes.anatomy import ranked_inlet

            choices, reason = ranked_inlet(self, value, spec, query['rank'])
        elif kind == 'confluence':
            if query['part'] == 'arm':
                choices, reason = self.confluence_arm(spec, query)
            else:
                choices, reason = self.confluence_route(name, spec, query)
        elif kind == 'connection':
            if "proximal" in query:
                choices, reason = self.proximal_connection(name, value, spec, query, is_supported)
            else:
                choices, reason = self.references(name, value, spec)
        elif kind == "interval" and query.get("patterns") and (options := self._pattern_choices(query["patterns"], deduplicate=False)):
            choices, reason = (options, "") if len(options) == 1 else ([], "ambiguous_label_branch")
        elif spec.get('path_selection') == 'lowest_fh_endpoint':
            endpoints = [(float(row['points'][end][2]), row, end)
                         for row in rows if not row['closed'] for end in (0, -1)]
            if endpoints:
                lowest = min(fh for fh, _, _ in endpoints)
                tied = [(row, end) for fh, row, end in endpoints if abs(fh - lowest) <= 1e-6]
                self.audit.append(dict(minimum_fh_mm=lowest, tied_endpoints=[
                    dict(path_index=row['path_index'], segment_index=row['span']['segment_index'], at_path_end=end == -1)
                    for row, end in tied]))
                choices = [self.selection(tied[0][0], reverse=tied[0][1] == -1)] if len(tied) == 1 else []
                reason = '' if choices else 'ambiguous_label_branch'
            else:
                choices, reason = [], 'no_label_branch'
        else:
            fractions = np.asarray(spec.get('fractions',[.5]))
            outlet = query.get('direction') == 'out'
            flow_endpoint = kind == 'endpoint'
            endpoint_selection = 'outlet_selection' if outlet else 'inlet_selection'
            directed = flow_endpoint or spec['position'] in {'before_end','after_start'} or bool(spec.get('fraction_reference')) or (
                not np.allclose(np.sort(fractions),np.sort(1-fractions),atol=.015,rtol=0))
            continuations, uncertain = defaultdict(set), defaultdict(set)
            label_degree = defaultdict(int)
            for index,row in enumerate(rows):
                for node in row['nodes']:
                    label_degree[node] += 1
                if row['flow_sign'] in (-1,1):
                    flow_start = int(row['flow_sign'] == -1)
                    continuation = flow_start if outlet else 1 - flow_start
                    continuations[row['nodes'][continuation]].add(index)
                else:
                    for node in row['nodes']:
                        uncertain[node].add(index)
            choices = []
            for index,row in enumerate(rows):
                if directed and row['flow_sign'] not in (-1,1) and spec.get("flow_direction_fallback") != "midpoint":
                    continue
                reverse = row['flow_sign']==-1
                flow_start = int(reverse)
                endpoint = row['nodes'][1 - flow_start if outlet else flow_start]
                if flow_endpoint and (continuations[endpoint] or uncertain[endpoint] - {index}):
                    continue
                if (spec.get(endpoint_selection) in {'terminal', 'lowest_z', 'highest_fh', 'leftmost', 'rightmost', 'anterior'} or
                        query.get('terminal')):
                    if label_degree[endpoint] != 1:
                        continue
                    if endpoint not in self.context.graph:
                        from pingu.algorithms.planes import _sample_path_labels
                        side = 1 - flow_start if outlet else flow_start
                        sample = row['span']['sample_end' if side else 'sample_start'] + (1 if side else -1)
                        points = self.context.paths[row['path_index']]
                        if self.context.trunk_segmentation is None or not 0 <= sample < len(points):
                            continue
                        neighbour = int(_sample_path_labels(points[sample:sample+1],
                            self.context.trunk_segmentation, self.context.trunk_spacing,
                            self.context.trunk_origin)[0])
                        if neighbour <= 0 or neighbour == value:
                            continue
                choices.append(self.selection(row,reverse=reverse))
            missing = ('flow_direction_unavailable' if directed and not any(row['flow_sign'] in (-1,1) for row in rows) else
                f'{anchor}_not_found' if flow_endpoint else 'no_label_branch')
            if spec.get('scope','label')=='component':
                by_component = defaultdict(list)
                for selection in choices:
                    index = selection['branch_path_index']
                    by_component[self.context.components[self.context.edges[index][0]]].append(selection)
                chosen,reasons = [],[]
                for options in by_component.values():
                    kept,why = self.choose(options,spec,missing)
                    chosen.extend(kept)
                    if why:
                        reasons.append(why)
                choices,reason = chosen,reasons[0] if reasons else '' if chosen else missing
            else:
                choices,reason = self.choose(choices,spec,missing)
        if (not choices and spec.get('connection_fallback') == 'flow_endpoint' and reason in {
                'portal_confluence_not_found', 'pv_first_split_not_found',
                'portal_inlet_not_found', 'label_reference_not_found', 'label_reference_too_short',
                'mca_exit_not_found'}):
            choices, reason = self.flow_endpoint_fallback(name, value, spec, reason)
        for selection in choices:
            for field in ('inlet_selection', 'outlet_selection'):
                if field in spec:
                    selection[f'branch_{field}'] = spec[field]
            selection.update(selection_source='single_label_branch',
                path_selection=selection.get('path_selection', spec.get('path_selection','unique')),
                branch_selection_anchor=selection.get('branch_selection_anchor',anchor),selection_scope=spec.get('scope','label'),connection_fallback=bool(selection.get('connection_fallback')))
        self.audit.append(dict(reason=reason,selected_count=len(choices)))
        return choices,reason
