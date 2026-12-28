from itertools import product

import networkx as nx
import numpy as np

from pingu.algorithms.planes import _build_plane, _sample_path_labels
from pingu.core.plane_rules import placement_count, placement_query


class ConnectionGraph:
    def __init__(self, paths, candidates, infos, label_map, *, segmentation_labels=None,
                 spacing=(1, 1, 1), origin=(0, 0, 0), radius_contexts=None):
        self.paths, self.infos, self.labels = paths, list(infos or []), dict(label_map or {})
        self.graph, self.edges, self.spans = nx.MultiGraph(), {}, {}
        self.cums = [np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] for p in paths]
        for label, rows in candidates.items():
            for row in rows:
                self.spans.setdefault((row["path_index"], int(label)), []).append(row)
        for index, points in enumerate(paths):
            if len(points) < 2:
                continue
            info = self.infos[index] if index < len(self.infos) else {}
            group = str(info.get("group_name", ""))
            endpoints = []
            for side, point in (("start", points[0]), ("end", points[-1])):
                node = int(info.get(side + "_node", -1))
                endpoints.append((group, "node", node) if node >= 0 else (group, "point", *np.round(point, 6)))
            u, v = endpoints
            self.edges[index] = (u, v)
            self.graph.add_edge(u, v, key=index, path_index=index, weight=float(self.cums[index][-1]))
        self.components = {}
        for component, nodes in enumerate(nx.connected_components(self.graph)):
            for node in nodes:
                self.components[node] = component
        self.cache = {}
        self.trunk_spacing = np.asarray(spacing, dtype=float)
        self.trunk_radius_contexts = radius_contexts
        self.trunk_segmentation = segmentation_labels
        self.trunk_origin = origin
        self._trunk_radius_context = None

    def trunk_radii(self, index, points):
        context = (self.trunk_radius_contexts[index] if self.trunk_radius_contexts is not None
                   and index < len(self.trunk_radius_contexts) else None)
        if context is None and self.trunk_segmentation is not None:
            if self._trunk_radius_context is None:
                from pingu.algorithms.centerline.paths import PathSmoothingContext
                self._trunk_radius_context = PathSmoothingContext(np.asarray(self.trunk_segmentation)>0,
                    self.trunk_spacing, self.trunk_origin)
            context = self._trunk_radius_context
        return np.ones(len(points)) if context is None else context.radii(points)

    def observed_connections(self):
        if "observed_connections" not in self.cache:
            from pingu.algorithms.planes.anatomy import build_observed_connections
            candidates = {}
            for (index, value), spans in self.spans.items():
                candidates.setdefault(value, []).extend(spans)
            self.cache["observed_connections"] = build_observed_connections(self.paths, candidates, self.infos)
        return self.cache["observed_connections"]

    def connection_choices(self, name, spec):
        value = int(self.labels.get(name, int(name) if str(name).isdigit() else 0))
        selections = []
        for event in self.observed_connections()[0]:
            for span, reverse in event["selected"].get(value, []):
                selections.append({"chain": [{"path_index": span["path_index"], "span": span, "reverse": reverse}],
                    "anchor_nodes": [{"group_name": event["group_name"], "node_id": event["node_id"],
                                      "point_mm": event["point_mm"]}],
                    "boundary_path_indices": sorted({row["path_index"] for row in event["boundary_ports"]}),
                    "connection_id": event["event_id"], "connection_kind": event["kind"],
                    "connected_labels": event["labels"], "connection_side": bool(reverse)})
        return selections, "" if selections else "label_connection_not_found"

    def boundary(self, nodes):
        nodes = set(nodes)
        result = []
        for index, (u, v) in self.edges.items():
            if (u in nodes) != (v in nodes):
                result.append((index, u if u in nodes else v))
        return result

    def intervals(self, index, name):
        return self.spans.get((index, int(self.labels.get(name, 0))), [])

    def arm(self, index, node, name):
        rows = self.intervals(index, name)
        if not rows:
            return None
        start = self.edges[index][0] == node
        length = self.cums[index][-1]
        distance = lambda row: row["start_distance_mm"] if start else length - row["end_distance_mm"]
        row = min(rows, key=distance)
        return {"path_index": index, "node": node, "span": row,
                "reverse": not start, "distance_to_label_mm": float(distance(row))}

    @staticmethod
    def node_record(node):
        return {"group_name": node[0], "node_id": int(node[2]) if node[1] == "node" else None,
                "point_mm": list(node[2:]) if node[1] == "point" else None}

    def match_confluence(self, labels):
        key = ("confluence_arm", tuple(labels))
        if key in self.cache:
            return self.cache[key]
        junctions = {node for node in self.graph if self.graph.degree(node) >= 3}
        regions = [(node,) for node in junctions]
        for index, (u, v) in self.edges.items():
            if u != v and u in junctions and v in junctions and any(self.intervals(index, name) for name in labels):
                regions.append((u, v))
        matches = []
        for region in regions:
            boundary = self.boundary(region)
            if len(boundary) < len(labels):
                continue
            options = [[arm for index, node in boundary
                        if (arm := self.arm(index, node, label)) is not None]
                       for label in labels]
            if any(not choices for choices in options):
                continue
            assignments = {}
            for combination in product(*options):
                indices = [arm["path_index"] for arm in combination]
                if len(set(indices)) != len(indices):
                    continue
                cost = sum(arm["distance_to_label_mm"] for arm in combination)
                assignments.setdefault(tuple(indices), (cost, dict(zip(labels, combination))))
            if not assignments:
                continue
            best = sorted(assignments.values(), key=lambda row: row[0])
            ambiguous = len(best) > 1 and abs(best[0][0] - best[1][0]) < 1e-6
            internal = sum(self.cums[i][-1] for i, (u, v) in self.edges.items() if u in region and v in region)
            matches.append({"nodes": region, "arms": best[0][1], "boundary": boundary,
                            "score": (len(region), float(internal), best[0][0]), "ambiguous": ambiguous,
                            "component": self.components[region[0]]})
        selected, ambiguous = [], False
        for component in sorted({row["component"] for row in matches}):
            rows = sorted((row for row in matches if row["component"] == component), key=lambda row: row["score"])
            best = rows[0]
            tied = len(rows) > 1 and np.allclose(best["score"], rows[1]["score"], rtol=0, atol=1e-6)
            if best["ambiguous"] or tied:
                ambiguous = True
            else:
                selected.append(best)
        result = selected, ("ambiguous_landmark" if ambiguous else "landmark_not_found" if not selected else "")
        self.cache[key] = result
        return result

    def resolve(self, name, spec, *, is_supported=None):
        query = placement_query(name, spec)
        if query.get("connection_policy") == "observed":
            return self.connection_choices(name, spec)
        return self.branches().resolve(name, spec, is_supported=is_supported)

    def branches(self):
        from pingu.algorithms.planes.branches import LabelBranches

        if "label_branches" not in self.cache:
            self.cache["label_branches"] = LabelBranches(self)
        return self.cache["label_branches"]


def _placement_trace(selection, requested, spec, condition, spans, arm, smooth_paths, nominal, target, total, short):
    from_end = spec["position"] == "before_end" or spec.get("fraction_reference") == "flow_end"
    anchor_arm = spans[-1] if from_end else spans[0]
    from_path_end = bool(anchor_arm["reverse"]) != from_end
    anchor_arc = anchor_arm["end"] if from_path_end else anchor_arm["start"]
    path = anchor_arm["path_index"]
    point = [float(np.interp(anchor_arc, anchor_arm["cumulative"], smooth_paths[path][:, i]))
             for i in range(3)]
    by_flow = spec.get("fraction_reference") or spec["position"] == "after_start" or spec["anchor"] == "flow_inlet_branch"
    direction = "B" if from_end else "A" if by_flow else "C"
    distance = total - nominal if from_end else nominal
    return {
        "path_selection": {
            "policy": ("shortest_ba_route" if requested["anchor"] == "ba_pca_shortest_entry"
                       else selection.get("path_selection") or requested.get("path_selection", "unique")),
            "path_index": arm["path_index"], "label_interval_index": arm["span"]["segment_index"],
            "interval_path_arc_mm": [arm["start"], arm["end"]],
            "measurement_path_indices": [part["path_index"] for part in spans],
            "reference_path_indices": selection.get("branch_reference_paths", selection["boundary_path_indices"]),
            "selection_distance_mm": selection.get("branch_reference_distance_mm"),
            "selection_origin_mm": selection.get("branch_reference_origin_mm"),
        },
        "start": {
            "requested_anchor": requested["anchor"], "effective_anchor": spec["anchor"],
            "connection": selection.get("connection_kind"), "reference_labels": selection.get("reference_labels", []),
            "path_index": path, "path_arc_mm": float(anchor_arc), "point_mm": point, "direction": direction,
            "condition": condition, "fallback_reason": selection.get("fallback_reason"),
        },
        "position": {
            "method": spec["position"], "interval_length_mm": float(total), "distance_mm": float(distance),
            "fraction": float(distance / total) if spec["position"] == "fractions" else None,
            "requested_offset_mm": (float(distance) if spec["position"] == "fixed_spacing" else
                                    float(spec.get("offset_mm", 5.)) if spec["position"] != "fractions" else None),
            "midpoint_for_short_interval": bool(short), "plane_path_arc_mm": float(target),
        },
    }


def _route_spans(selection, smooth_paths):
    spans = []
    for arm in selection["chain"]:
        index, source = arm["path_index"], arm["span"]
        smooth = smooth_paths[index]
        cum = np.r_[0., np.cumsum(np.linalg.norm(np.diff(smooth, axis=0), axis=1))]
        lo, hi = source["sample_start"], source["sample_end"]
        if hi >= len(smooth) or hi <= lo:
            continue
        start, end = float(cum[lo]), float(cum[hi])
        if "entry_neighbour" in arm:
            adjacent = cum[arm["entry_neighbour"]]
            if arm["reverse"]:
                end = (end + adjacent) / 2
            else:
                start = (start + adjacent) / 2
        if "exit_neighbour" in arm:
            adjacent = cum[arm["exit_neighbour"]]
            if arm["reverse"]:
                start = (start + adjacent) / 2
            else:
                end = (end + adjacent) / 2
        spans.append(dict(arm, cumulative=cum, start=start, end=end, length=end - start))
    return spans


def _locate_route(spans, distance):
    for arm in spans[:-1]:
        if distance <= arm["length"] + 1e-8:
            return arm, distance
        distance -= arm["length"]
    return spans[-1], distance


def generate_landmark_label_planes(context, name, value, rule, smooth_paths, segmentation_labels, spacing,
                                   qc, path_qc, *, origin=(0, 0, 0), mask4d=None, branch_labels=None, filter_defaults=None,
                                   support_cache=None, fov_probe=None):
    output, seen = [], set()
    queries = [placement_query(name, spec) for spec in rule["placements"]]
    source = ("observed_label_connections" if any(query.get("connection_policy") == "observed" for query in queries)
              else "single_label_branches")
    qc.update(status="selected", selection_source=source, selection_warnings=[], placement_warnings=[],
              main_path="landmark", selected_main_paths=[], main_path_count=0, placements=[])
    filter_defaults = dict(filter_defaults or {})
    support_cache = {} if support_cache is None else support_cache
    def plane_at_target(arm, target):
        index = arm["path_index"]
        plane = _build_plane(smooth_paths[index], arm["cumulative"], target, index)
        sampled_label = int(_sample_path_labels(np.asarray([plane.center]), segmentation_labels, spacing, origin)[0])
        if sampled_label != value:
            return plane, "center_outside_label", {"sampled_label": sampled_label}, None
        plane.segmentation_label = value
        hierarchy = context.infos[index].get("hierarchy", {}) if index < len(context.infos) else {}
        if hierarchy.get("flow_sign") == -1:
            plane.normal = -plane.normal
        if mask4d is None:
            return plane, "", {}, None
        from pingu.algorithms.metrics.sampling import filter_planes_by_branch_support

        enabled = rule.get("fov_boundary_filter")
        enabled = filter_defaults.get("fov_boundary_filter", True) if enabled is None else enabled
        fraction = rule.get("fov_boundary_max_fraction")
        fraction = filter_defaults.get("fov_boundary_max_fraction", .25) if fraction is None else fraction
        check = rule.get("segmentation_filter")
        check = filter_defaults.get("segmentation_filter", True) if check is None else check
        kept, reports = filter_planes_by_branch_support([plane], mask4d, spacing, origin,
            branch_labels_3d=branch_labels, segmentation_labels_3d=segmentation_labels,
            support_cache=support_cache, check_branch_support=check,
            fov_boundary_max_fraction=fraction if enabled else None, fov_probe=fov_probe,
            voxel_centered=bool(filter_defaults.get("voxel_centered", False)))
        report = reports[0]
        if not kept or (check and report.get("max_cell_count", 1) == 0):
            evidence = {key: report[key] for key in (
                "supported_phase_count", "phase_count", "max_cell_count", "fov_boundary") if key in report}
            return plane, report.get("reason") or "no_label_section", evidence, None
        return plane, "", {}, report.get("fov_boundary")

    for placement_index, (declared_spec, query) in enumerate(zip(rule["placements"], queries, strict=True)):
        spec = declared_spec
        observed_connection = query.get("connection_policy") == "observed"
        random_range = None
        if spec["position"] == "random":
            random_range = list(spec.get("fraction_range", [0.1, 0.9]))
            spec = dict(spec, position="fractions", fractions=[.1, .5, .9])
        if query.get("proximal", {}).get("rank") == "headward":
            def is_supported(selection):
                spans = _route_spans(selection, smooth_paths)
                total = sum(arm["length"] for arm in spans)
                if total <= 1e-8:
                    return False
                for fraction in spec["fractions"]:
                    distance = total * (1 - fraction if spec.get("fraction_reference") == "flow_end" else fraction)
                    arm, local = _locate_route(spans, distance)
                    target = arm["end"] - local if arm["reverse"] else arm["start"] + local
                    _, reason, _, _ = plane_at_target(arm, target)
                    if reason:
                        return False
                return True

            selections, reason = context.resolve(name, spec, is_supported=is_supported)
        else:
            selections, reason = context.resolve(name, spec)
        count = placement_count(declared_spec)
        placement_qc = {"placement_index": placement_index, "spec": declared_spec, "status": "resolved" if selections else "omitted",
                        "reason": reason, "resolved_count": len(selections)}
        if not observed_connection:
            placement_qc["branch_selection"] = list(context.cache['label_branches'].audit)
            if reason and selections:
                missing = sum(row.get('failed_origins',0) for row in placement_qc['branch_selection']) or 1
                qc["requested_plane_count"] += count*missing
                qc.setdefault("omitted_positions", []).append({"reason":reason,"placement_index":placement_index})
        qc["placements"].append(placement_qc)
        if not selections:
            qc["requested_plane_count"] += count
        if reason:
            qc["selection_warnings"].append(reason)
        if not selections:
            qc.setdefault("omitted_positions", []).append({"reason": reason, "placement_index": placement_index,
                "anchor": spec["anchor"], "requested_plane_count": count})
            continue
        requested_spec = spec
        for selection in selections:
            if selection.get("connection_fallback"):
                qc["placement_warnings"].append("connection_anchor_fallback")
            spec = selection.get("placement_spec", requested_spec)
            if random_range is not None:
                sampled_fraction = float(np.random.default_rng().uniform(*random_range))
                placement_qc.setdefault("sampled_fractions", []).append(sampled_fraction)
                placement_qc["sampled_fraction"] = sampled_fraction
                spec = dict(spec, position="fractions", fractions=[sampled_fraction])
                if selection.get("fallback_endpoint") == "flow_end":
                    spec["fraction_reference"] = "flow_end"
            count = placement_count(spec)
            qc["requested_plane_count"] += count
            spans = _route_spans(selection, smooth_paths)
            total = sum(arm["length"] for arm in spans)
            if not spans or total <= 1e-8:
                qc.setdefault("omitted_positions", []).append({"reason": "empty_landmark_interval", "placement_index": placement_index})
                continue
            requires_flow = spec["position"] in {"before_end", "after_start"} or spec.get("fraction_reference")
            flow_unavailable = requires_flow and any(
                arm["path_index"] >= len(context.infos) or
                context.infos[arm["path_index"]].get("hierarchy", {}).get("flow_sign") not in (-1, 1)
                for arm in spans
            )
            flow_midpoint = flow_unavailable and spec.get("flow_direction_fallback") == "midpoint"
            if flow_unavailable and not flow_midpoint:
                qc.setdefault("omitted_positions", []).append({"reason":"flow_direction_unavailable",
                    "placement_index":placement_index,"anchor":spec["anchor"]})
                continue
            offset = float(spec.get("offset_mm", 5.))
            short = spec["position"] in {"near", "before_end", "after_start"} and offset > total
            if flow_midpoint or short:
                distances = [total / 2]
            elif spec["position"] == "fixed_spacing":
                distances = (spec["spacing_mm"] * (index + 1) for index in range(count))
            elif spec["position"] == "fractions":
                distances = [total * (1 - fraction if spec.get("fraction_reference") == "flow_end" else fraction)
                             for fraction in spec["fractions"]]
            else:
                distances = [total - offset if spec["position"] == "before_end" else offset]
            for nominal in distances:
                if nominal > total + 1e-8:
                    qc.setdefault("omitted_positions", []).append({
                        "reason": "fixed_spacing_outside_interval", "placement_index": placement_index,
                        "anchor": spec["anchor"], "requested_offset_mm": float(nominal),
                        "interval_length_mm": float(total)})
                    continue
                arm, local = _locate_route(spans, nominal)
                index = arm["path_index"]
                arm["span"].update(selected_main_path=True, selection_reason=spec["anchor"])
                main_index = len(qc["selected_main_paths"])
                record = dict(arm["span"], main_path_index=main_index, requested_plane_count=1, actual_plane_count=0,
                              selection_reason=spec["anchor"])
                qc["selected_main_paths"].append(record)
                path_qc[index]["requested_plane_count"] += 1
                path_qc[index]["label_rules"].append({"label_name": name, "segmentation_label": value,
                    "main_path_index": main_index, "placement_index": placement_index, "anchor": spec["anchor"]})
                step = .5 * float(np.min(spacing))
                target = arm["end"] - local if arm["reverse"] else arm["start"] + local
                trace = _placement_trace(selection, requested_spec, spec, qc.get("label_presence_condition"),
                                         spans, arm, smooth_paths, nominal, target, total, short)
                if flow_midpoint:
                    trace["start"].update(direction="C", fallback_reason="flow_direction_unavailable")
                    trace["position"]["midpoint_for_uncertain_flow"] = True
                trials = [local]
                accepted, failure, support_evidence = None, "center_outside_label", {}
                for distance in trials:
                    plane, failure, support_evidence, fov = plane_at_target(arm, target)
                    if failure:
                        continue
                    hierarchy = context.infos[index].get("hierarchy", {}) if index < len(context.infos) else {}
                    signature = (index, round(float(target), 6))
                    duplicate = signature in seen
                    if observed_connection:
                        duplicate = any(old_index == index and abs(old_distance - target) < step
                                        for old_index, old_distance in seen)
                    if duplicate:
                        failure = "duplicate_landmark_position"
                        break
                    seen.add(signature)
                    plane.placement = {"schema": "pingu.landmark_placement.v1", "anchor": spec["anchor"],
                        "placement_index": placement_index, "position": spec["position"], "rule_trace": trace,
                        "anchor_nodes": selection["anchor_nodes"], "boundary_path_indices": selection["boundary_path_indices"],
                        "matched_arms": selection.get("matched_arms", {}), "route_path_indices": selection.get("route_path_indices", []),
                        "label_interval_mm": [float(arm["start"]), float(arm["end"])],
                        "nominal_distance_in_interval_mm": float(local), "distance_in_interval_mm": float(distance),
                        "search_shift_mm": float(distance - local), "short_interval_midpoint": bool(short),
                        **({"trunk_placement_length_mm":float(total),"trunk_target_distance_mm":float(nominal)}
                           if selection.get('trunk_route_schema') else {}),
                        "direction_status": hierarchy.get("direction_status", "unavailable"),
                        "label_level": selection.get("label_level"),
                        "selection_scope":selection.get("selection_scope", "component"),
                        "conditional_level_fallback": bool(selection.get("conditional_level_fallback")),
                        "requested_label_level": selection.get("requested_label_level"),
                        "missing_connected_labels": selection.get("missing_connected_labels", [])}
                    if flow_midpoint:
                        plane.placement["flow_direction_midpoint"] = True
                    if spec["position"] in {"near","before_end","after_start"}:
                        plane.placement.update(requested_offset_mm=float(spec.get("offset_mm",5.)),
                            offset_reference=("flow_end" if spec["position"]=="before_end" else
                                              "flow_start" if spec["position"]=="after_start" else "anchor_side"))
                    if spec["position"] == "fixed_spacing":
                        plane.placement.update(requested_offset_mm=float(nominal), offset_reference="anchor_side",
                                               spacing_mm=float(spec["spacing_mm"]))
                    if "path_selection" in selection:
                        plane.placement.update(path_selection=selection["path_selection"],
                                               paths_at_level=selection.get("paths_at_level", []))
                    if selection.get('trunk_route_schema'):
                        plane.placement.update({key: value for key, value in selection.items()
                            if key.startswith('trunk_') or key in {'reference_labels', 'connected_labels',
                                'connection_id', 'connection_kind', 'selection_source', 'reference_component_extent_mm'}})
                    if selection.get('branch_route_schema'):
                        plane.placement.update({key:value for key,value in selection.items()
                            if key.startswith('branch_') or key in {'connection_id','connection_kind','connected_labels',
                                'selection_source','matched_arms','reference_labels','requested_anchor',
                                'connection_fallback','fallback_reason','fallback_endpoint'}})
                        plane.placement.update(branch_placement_length_mm=float(total),
                            branch_target_distance_mm=float(nominal))
                    if requested_spec["anchor"] == "label_connections" or requested_spec.get("when_connected_to"):
                        plane.placement.update(schema="pingu.label_connection_placement.v1",
                            requested_anchor=requested_spec["anchor"], connection_fallback=bool(selection.get("connection_fallback")),
                            connection_id=selection.get("connection_id"), connection_kind=selection.get("connection_kind"),
                            connected_labels=selection.get("connected_labels", []), near_end=bool(arm["reverse"]))
                    if spec["position"] == "fractions":
                        plane.placement["fraction"] = float(1 - nominal / total if
                            spec.get("fraction_reference") == "flow_end" else nominal / total)
                        if spec.get("fraction_reference"):
                            plane.placement["fraction_reference"] = spec["fraction_reference"]
                    if random_range is not None:
                        plane.placement.update(position="random", fraction_range=random_range,
                                               fraction=sampled_fraction)
                    if fov and fov["status"] == "warning":
                        plane.placement["fov_boundary"] = fov
                    plane.placement["warnings"] = placement_warning_codes(plane.placement)
                    qc["placement_warnings"].extend(plane.placement["warnings"])
                    plane._label_plane_rule, plane._main_path_index = rule, main_index
                    plane._main_path_fraction = float(distance / arm["length"])
                    accepted = plane
                    break
                if accepted is None:
                    qc.setdefault("omitted_positions", []).append({"reason": failure, "placement_index": placement_index,
                        "path_index": index, "main_path_index": main_index, "anchor": spec["anchor"], "rule_trace": trace,
                        "center_mm": np.asarray(plane.center).tolist(), "normal": np.asarray(plane.normal).tolist(),
                        **support_evidence})
                else:
                    output.append(accepted)
                    record["actual_plane_count"] = 1
                    record["placement"] = accepted.placement
    qc["main_path_count"] = len(qc["selected_main_paths"])
    qc["actual_plane_count"] = len(output)
    if len(output) != qc["requested_plane_count"]:
        qc["status"] = "error"
    qc["selection_warnings"] = sorted(set(qc["selection_warnings"]))
    qc["placement_warnings"] = sorted(set(qc["placement_warnings"]))
    return output


def placement_warning_codes(placement):
    placement = dict(placement or {})
    warnings = []
    if placement.get('connection_fallback'):
        warnings.append('connection_anchor_fallback')
    if placement.get('short_interval_midpoint'):
        warnings.append('short_interval_midpoint')
    if placement.get('flow_direction_midpoint'):
        warnings.append('flow_direction_midpoint')
    if abs(float(placement.get('search_shift_mm') or 0.)) > 1e-8:
        warnings.append('placement_search_shift')
    if placement.get('conditional_level_fallback'):
        warnings.append('conditional_level_fallback')
    return warnings
