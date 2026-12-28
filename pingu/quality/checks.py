import hashlib
import json

import networkx as nx
import numpy as np

from pingu.algorithms.planes.landmarks import placement_warning_codes


RETENTION_REASONS = {
    'preserve_component': 'Removal would split a surviving component or remove a protected attachment.',
    'preserve_component_or_endpoint': 'Removal would disconnect a physical component or lose an original endpoint.',
    'preserve_positive_label_coverage': 'Removal would erase all retained graph support for a positive label.',
    'flow_C_at_or_above_threshold': 'C is at or above the threshold; only strictly lower C is eligible.',
    'preserve_label_component_or_interface': 'Low C, but removal would violate protected component, endpoint or label-interface connectivity.',
    'cross_label_edge': 'Historical report: the old filter protected positive cross-label edges; regenerate the graph for the current policy.',
    'unknown_label_edge': 'An endpoint has no positive source label; this edge is outside cleanup.',
    'edge_crosses_label_boundary': 'The edge crosses another label/background between its endpoints and is protected.',
    'flow_signal_unavailable': 'No valid nonzero flow was available for the cleanup unit.',
    'cleanup_audit_unavailable': 'The saved cleanup audit does not explain this edge; regenerate the graph for a decision record.',
}


def _edge_key(left, right):
    return tuple(sorted((tuple(np.round(left, 9)), tuple(np.round(right, 9)))))


def _cleanup_evidence(workspace):
    groups = {str(row.get('group_name', '')): row.get('cycle_cleanup', {})
              for row in (getattr(workspace, 'graph_hierarchy', {}) or {}).get('groups', [])}
    for name, state in (getattr(workspace, 'multilabel_groups', {}) or {}).items():
        if state.get('cycle_cleanup'):
            groups[str(name)] = state['cycle_cleanup']
    indexed = {}
    for group, report in groups.items():
        records = list(report.get('path_evaluations', []))
        if not records:
            records = [dict(row, decision='retained') for row in report.get('rejected_paths', [])]
        records += list(report.get('protected_edges', []))
        for index, record in enumerate(records):
            if record.get('decision') in {'removed', 'superseded'}:
                continue
            curve = np.asarray(record.get('points_mm', []), dtype=float).reshape(-1, 3)
            identifier = str(record.get('audit_id') or hashlib.sha256(
                json.dumps((group, record.get('reason'), sorted(map(tuple, curve.tolist())))).encode()).hexdigest()[:16])
            score = record.get('flow_C', record.get('direction_confidence'))
            item = dict(unit_id=identifier, group_name=group, label_id=record.get('label'),
                node_labels=record.get('node_labels'),
                C=None if record.get('reason') == 'flow_signal_unavailable' else score,
                raw_C=record.get('direction_confidence') if record.get('reason') == 'flow_signal_unavailable' else None,
                signed_alignment=record.get('flow_alignment'),
                threshold=record.get('flow_threshold', report.get('flow_threshold')),
                reason=record.get('reason', 'cleanup_audit_unavailable'),
                decision=record.get('decision', 'retained'), stage=report.get('stage', 'before_terminal_pruning'),
                evidence_source='saved_cleanup_decision')
            item['explanation'] = RETENTION_REASONS.get(item['reason'], item['reason'])
            for left, right in zip(curve, curve[1:]):
                indexed.setdefault((group, _edge_key(left, right)), {})[identifier] = item
    return indexed


def _retention_units(points, closed, groups, indexed, edge_paths):
    units, missing = {}, 0
    for a, b in zip(closed, closed[1:]):
        evidence = {}
        key = _edge_key(points[a], points[b])
        for group in groups:
            evidence.update(indexed.get((group, key), {}))
        if not evidence:
            missing += 1
            continue
        for identifier, item in evidence.items():
            if identifier not in units:
                units[identifier] = dict(item, shared_cycle_edge_count=0, path_indices=set())
            units[identifier]['shared_cycle_edge_count'] += 1
            units[identifier]['path_indices'].update(edge_paths.get(tuple(sorted((a, b))), set()))
    if missing:
        units['unavailable'] = dict(unit_id='unavailable', C=None, threshold=None,
            reason='cleanup_audit_unavailable', explanation=RETENTION_REASONS['cleanup_audit_unavailable'],
            shared_cycle_edge_count=missing, path_indices=set(), evidence_source='unavailable')
    for item in units.values():
        item['path_indices'] = sorted(item['path_indices'])
    return sorted(units.values(), key=lambda item: (item['reason'], item['unit_id']))


def build_cycle_check(workspace, make_check):
    graph = getattr(workspace, 'graph', None)
    points = np.asarray(getattr(graph, 'points', []), dtype=float).reshape(-1, 3)
    edges = np.asarray(getattr(graph, 'edges', []), dtype=int).reshape(-1, 2)
    if not len(points):
        return make_check('centerline.cycles', 'Centerline & Planes', "unavailable",
            'Residual graph cycles', 'Generate Graph has not produced a graph.')
    finite = np.all(np.isfinite(points), axis=1)
    network = nx.Graph()
    network.add_nodes_from(np.flatnonzero(finite).tolist())
    network.add_edges_from((int(a), int(b)) for a, b in edges
        if 0 <= a < len(points) and 0 <= b < len(points) and a != b and finite[a] and finite[b])
    labels = getattr(workspace, 'segmentation_analysis_labels_3d', None)
    spacing = np.ones(3)
    if labels is None:
        labels = getattr(workspace, 'segmask_labels_3d', None)
        spacing = np.asarray(workspace.resolution, dtype=float)
    sampled = np.zeros(len(points), dtype=np.int64)
    if labels is not None:
        from pingu.algorithms.centerline.graph import _sample_graph_labels
        sampled[finite] = _sample_graph_labels(points[finite], labels, spacing, np.zeros(3))
    names = {int(value): str(name) for name, value in workspace.skeleton_params.label_map.items()}
    names.update({int(value): str(name) for value, name in workspace.segmentation.label_names.items()})
    edge_paths = {}
    for path_id, nodes in enumerate(getattr(workspace, 'centerline_node_paths', []) or []):
        for left, right in zip(nodes, nodes[1:]):
            edge_paths.setdefault(tuple(sorted((int(left), int(right)))), set()).add(path_id)
    indexed = _cleanup_evidence(workspace)
    cycles = []
    for nodes in nx.cycle_basis(network):
        closed = nodes + nodes[:1]
        curve = points[closed]
        geometry = sorted(tuple(row) for row in points[nodes].tolist())
        cycle_id = hashlib.sha256(json.dumps(geometry).encode()).hexdigest()[:16]
        label_ids = sorted({int(value) for value in sampled[nodes] if int(value) > 0})
        path_ids = sorted(set().union(*(edge_paths.get(tuple(sorted((a, b))), set())
            for a, b in zip(closed, closed[1:]))))
        groups = sorted({str(workspace.path_info[index].get('group_name', '')) for index in path_ids
            if index < len(workspace.path_info) and workspace.path_info[index].get('group_name')})
        units = _retention_units(points, closed, groups, indexed, edge_paths)
        reasons = sorted({row['reason'] for row in units})
        context_C = None
        flow = getattr(workspace, 'flow_raw', None)
        if flow is not None and np.asarray(flow).ndim in (4, 5) and np.asarray(flow).shape[-1] == 3:
            from pingu.algorithms.planes.labels import _flow_direction
            from pingu.algorithms.centerline.paths import inter_points
            state = (getattr(workspace, 'multilabel_groups', {}) or {}).get(groups[0], {}) if len(groups) == 1 else {}
            direction = _flow_direction(inter_points(curve, time=3), workspace.flow_raw,
                state.get('segmask_binary'), workspace.resolution, np.zeros(3))
            context_C = direction.get('flow_confidence')
        cycles.append(dict(cycle_id=cycle_id, node_indices=list(map(int, nodes)),
            edge_count=len(nodes), length_mm=float(np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()),
            center_local_mm=points[nodes].mean(axis=0).tolist(), points_local_mm=curve.tolist(),
            path_indices=path_ids, label_ids=label_ids,
            label_names=[names.get(value, f'Label {value}') for value in label_ids], group_names=groups,
            cycle_C_context_only=context_C, cleanup_units=units, retention_reasons=reasons,
            cleanup_decision_scope='Per chain in the evaluated graph. A retained edge uses the latest active chain decision.',
            label_scope='single_label' if len(label_ids) == 1 and np.all(sampled[nodes] > 0)
                else 'cross_label' if len(label_ids) > 1 else 'unknown'))
    cycles.sort(key=lambda row: row['cycle_id'])
    value = dict(cycle_rank=len(cycles), cycle_basis_count=len(cycles), cycles=cycles,
        detection='undirected_cycle_basis_of_current_graph', stage='after_graph_cleanup_and_terminal_pruning',
        single_label_count=sum(row['label_scope'] == 'single_label' for row in cycles),
        cross_label_count=sum(row['label_scope'] == 'cross_label' for row in cycles),
        unknown_label_count=sum(row['label_scope'] == 'unknown' for row in cycles),
        interpretation='Count of independent basis cycles. '
            'A flow-oriented split/rejoin DAG can still contain an undirected cycle. '
            'An anatomical ring can contain a cycle.')
    check = make_check('centerline.cycles', 'Centerline & Planes', "recorded",
        'Residual graph cycles', f'{len(cycles)} independent undirected cycle(s) remain in the current graph.',
        value=value)
    check['details'] = [make_check('centerline.cycles:'+row['cycle_id'], 'Centerline & Planes', "recorded",
        'Graph cycle · '+(', '.join(row['label_names']) or 'unknown label'),
        f"{row['length_mm']:.2f} mm; {row['edge_count']} edges; paths {row['path_indices']}; {row['label_scope']}; "
        f"retained: {', '.join(row['retention_reasons'])}.",
        value=row) for row in cycles]
    return check


def _percent(value):
    return "N/A" if value is None else f"{float(value):.1%}"


def _detail(title, summary, *, stage="", value=None, details=()):
    return {"title": str(title), "summary": str(summary), "status": "recorded",
            "stage": stage, "value": value, "details": list(details)}


def _label_summary(label):
    return {key: value for key, value in label.items() if key != "phases"}


def build_exclusion_checks(workspace, make_check):
    preprocessing = dict(getattr(workspace, "segmentation_preprocess_qc", {}) or {})
    plane_qc = dict(getattr(getattr(workspace, "derived", None), "plane_qc", {}) or {})
    layout = dict(plane_qc.get("plane_layout", plane_qc if "paths" in plane_qc else {}) or {})
    payload = {"segmentation_preprocess": preprocessing, "plane_layout": layout}
    checks = []
    labels = list(preprocessing.get("labels", []))
    if preprocessing.get("status") == "not_generated":
        checks.append(make_check("segmentation.preprocess_qc", "Segmentation", "unavailable",
            "Segmentation exclusion QC", "Full label/phase evidence has not been generated."))
    if preprocessing and preprocessing.get("status") != "not_generated":
        geometry = dict(preprocessing.get("skeleton_geometry", {}) or {})
        if geometry:
            spacing = " / ".join(f"{float(v):g}" for v in geometry.get("spacing_mm", []))
            checks.append(make_check("segmentation.geometry_grid", "Segmentation",
                "recorded", "Skeleton geometry grid",
                f"spacing={spacing} mm; source={geometry.get('source', 'unknown')}; "
                f"cache accepted={bool(geometry.get('cache_hit', False))}; velocity stays native",
                value=geometry))
        voting_details, component_details, cleanup_details, morphology_details, temporal_details = [], [], [], [], []
        for label in labels:
            title = f"{label['label_name']} ({label['label']})"
            stage = ", ".join(label.get("group_names", [])) or "Segmentation"
            phases, cleanup_phases, temporal_phases = [], [], []
            for phase in label.get("phases", []):
                lost = phase["vote_removed_voxels"]
                count = phase["vote_input_voxels"]
                destinations = ", ".join(f"{item['label_name']}={item['voxel_count']}" for item in phase.get("vote_destinations", []))
                summary = (f"input={count}; overlap={phase['vote_overlap_voxels']}; "
                           f"lost={lost}/{count} ({_percent(phase['vote_removed_fraction'])}); "
                           f"added={phase['vote_added_voxels']}")
                if destinations:
                    summary += f"; lost to {destinations}"
                phases.append(_detail(f"Phase {phase['phase_index'] + 1}", summary, stage=stage, value=phase))
                cleanup_phases.append(_detail(f"Phase {phase['phase_index'] + 1}",
                    f"before cleanup={phase['input_voxels']}; removed={phase['cleanup_removed_voxels']} "
                    f"({_percent(phase['cleanup_removed_fraction'])}); vote input={count}", stage=stage, value=phase))
                if phase.get("temporal_group_removed_voxels") is not None:
                    removed = int(phase["temporal_group_removed_voxels"])
                    temporal_phases.append(_detail(f"Phase {phase['phase_index'] + 1}",
                        f"phase input={count}; removed={removed}/{count} ({_percent(phase['temporal_group_removed_fraction'])}); "
                        f"retained={phase['temporal_group_retained_voxels']}", stage=stage,
                        value={key: phase[key] for key in ("phase_index", "vote_input_voxels", "temporal_group_removed_voxels",
                                                         "temporal_group_removed_fraction", "temporal_group_retained_voxels")}))
            voting_details.append(_detail(title,
                f"union={label['vote_input_union_voxels']}; voted={label['voted_voxels']}; "
                f"union loss={label['vote_removed_union_voxels']} ({_percent(label['vote_removed_union_fraction'])}); "
                f"status={label['status']}", stage=stage, value=_label_summary(label), details=phases))
            if label["voted_voxels"]:
                component_details.append(_detail(title,
                    f"voted={label['voted_voxels']}; removed={label['component_removed_voxels']} "
                    f"({_percent(label['component_removed_fraction'])}); retained={label['retained_group_voxels']}", stage=stage, value=_label_summary(label)))
            if any(phase["cleanup_removed_voxels"] for phase in label.get("phases", [])):
                cleanup_details.append(_detail(title, "Per-phase cleanup losses before voting", stage=stage,
                    value=_label_summary(label), details=cleanup_phases))
            if label["morphology_removed_voxels"]:
                morphology_details.append(_detail(title,
                    f"group-retained={label['retained_group_voxels']}; removed={label['morphology_removed_voxels']} "
                    f"({_percent(label['morphology_removed_fraction'])}); native preprocessed input={label['skeleton_input_voxels']}", stage=stage, value=_label_summary(label)))
            if any(phase.get("temporal_group_removed_voxels") for phase in label.get("phases", [])):
                reason = "label unavailable after voting" if not label["voted_voxels"] else "per-phase merged-group component filtering"
                temporal_details.append(_detail(title, reason,
                    stage=stage, value=_label_summary(label), details=temporal_phases))
        fully_lost = [item["label_name"] for item in labels if item["status"] == "removed_by_majority_vote"]
        partial = sum(bool(item["voted_voxels"] and item["vote_removed_union_voxels"]) for item in labels)
        check = make_check("segmentation.majority_vote", "Segmentation",
            "recorded",
            "Temporal label voting",
            f"labels={len(labels)}; fully lost={', '.join(fully_lost) or 'none'}; partial union loss={partial}",
            value={"provenance_path": "exclusions.segmentation_preprocess", "label_count": len(labels),
                   "fully_lost_labels": fully_lost, "partial_union_loss_label_count": partial})
        check["details"] = voting_details
        checks.append(check)
        for check_id, title, details in (
            ("segmentation.group_components", "Merged-group component filtering", component_details),
            ("segmentation.temporal_group_components", "Per-phase group-mask exclusions", temporal_details),
            ("segmentation.cleanup_4d", "4D component cleanup before voting", cleanup_details),
            ("segmentation.skeleton_preprocessing", "Native-grid mask preprocessing" if geometry else "Skeleton-mask preprocessing", morphology_details),
        ):
            if details:
                check = make_check(check_id, "Segmentation",
                    "recorded", title,
                    f"labels reported={len(details)}",
                    value={"provenance_path": "exclusions.segmentation_preprocess", "labels_reported": len(details)})
                check["details"] = details
                checks.append(check)
    if layout:
        details, records = [], list(layout.get("planes", []))
        labels_by_id = {int(item["segmentation_label"]): item for item in layout.get("labels", [])}
        for item in records:
            value = int(item.get("segmentation_label", 0))
            if value not in labels_by_id:
                labels_by_id[value] = {"label_name": f"label_{value}" if value else "Unlabelled planes",
                                       "segmentation_label": value, "status": "generated"}
        for value, label in labels_by_id.items():
            plane_details = []
            for item in records:
                if int(item.get("segmentation_label", 0)) != value:
                    continue
                valid = bool(item.get("valid", True))
                fov = dict(item.get("fov_boundary", {}) or {})
                summary = "Kept" if valid else f"Excluded: {item.get('reason', 'unknown')}"
                if fov.get("contact_fraction") is not None:
                    faces = ",".join(face["face"] for face in fov.get("faces", [])) or "none"
                    summary += (f"; FOV={fov['contact_length_mm']:.3f}/{fov['perimeter_mm']:.3f} mm "
                                f"({_percent(fov['contact_fraction'])}); threshold={_percent(fov['max_fraction'])}; faces={faces}")
                elif fov.get("enabled"):
                    summary += f"; FOV check={fov.get('status', 'unavailable')}"
                fov_status = fov.get("status")
                if valid and fov_status == "warning":
                    summary += "; measurements use the visible ROI"
                plane_details.append(_detail(f"Candidate {item.get('plane_index_source', item.get('plane_index'))}",
                    summary, stage=f"{item.get('group_name', '')} / path {item.get('path_index', -1)}", value=item))
            for item in label.get("omitted_positions", []):
                title = f"Anchor {item['anchor']}" if item.get("anchor") else f"Position {_percent(item.get('fraction'))}"
                plane_details.append(_detail(title,
                    f"Excluded: {item.get('reason', 'unknown')}; center={item.get('center_local_mm')}", stage=f"path {item.get('path_index', -1)}", value=item))
            label_status = str(label.get("status", ""))
            reason = str(label.get("reason", ""))
            for main in label.get("selected_main_paths", []):
                if label.get("main_path") == "landmark":
                    placement = main.get("placement", {})
                    plane_details.append(_detail(f"Placement {main['main_path_index']}",
                        f"anchor={placement.get('anchor', main.get('selection_reason'))}; "
                        f"interval={placement.get('label_interval_mm')}; shift={placement.get('search_shift_mm')} mm; "
                        f"planes={main['actual_plane_count']}/{main['requested_plane_count']}",
                        stage=f"path {main['path_index']}", value=main))
                    continue
                confidence = main.get("flow_confidence")
                confidence_text = "unavailable" if confidence is None else f"{confidence:.3f}"
                plane_details.append(_detail(f"Main path {main['main_path_index']}",
                    f"{label.get('main_path')}; {main.get('selection_reason')}; "
                    f"segment={main['segment_index']}; length={main['length_mm']:.2f} mm; "
                    f"direction={main.get('flow_direction_status')}; confidence={confidence_text}; "
                    f"planes={main['actual_plane_count']}/{main['requested_plane_count']}",
                    stage=f"path {main['path_index']}", value=main))
            for candidate in label.get("topology_candidates", []):
                if candidate.get("selected_main_path"):
                    continue
                plane_details.append(_detail(f"Unselected segment {candidate['segment_index']}",
                    f"{candidate.get('selection_reason')}; length={candidate['length_mm']:.2f} mm; "
                    f"direction={candidate.get('flow_direction_status')}; "
                    f"upstream={candidate.get('upstream_segments', [])}; "
                    f"downstream={candidate.get('downstream_segments', [])}",
                    stage=f"path {candidate['path_index']}", value=candidate))
            summary = f"{label_status}; reason={reason or 'none'}"
            if "requested_plane_count" in label:
                summary += f"; requested={label['requested_plane_count']}; retained={label['actual_plane_count']}"
            if label.get("excluded_plane_counts"):
                summary += f"; exclusions={label['excluded_plane_counts']}"
            if "main_path_count" in label:
                summary += (f"; selected placement intervals={label['main_path_count']}" if label.get("main_path") == "landmark"
                            else f"; {label.get('main_path')} main paths={label['main_path_count']}")
            if label.get("selection_warnings"):
                summary += f"; placement records={','.join(label['selection_warnings'])}"
            details.append(_detail(f"{label['label_name']} ({value})", summary, value=label, details=plane_details))
        excluded = sum(not bool(item.get("valid", True)) for item in records)
        excluded += sum(len(item.get("omitted_positions", [])) for item in layout.get("labels", []))
        fov_warnings = sum(bool(item.get("valid", True)) and item.get("fov_boundary", {}).get("status") == "warning"
                           for item in records)
        check = make_check("planes.exclusions", "Centerline & Planes",
            "recorded", "Plane selection and exclusions",
            f"retained={layout.get('actual_plane_count', len(getattr(workspace, 'planes', [])))}; "
            f"planned={layout.get('requested_plane_count', 0)}; excluded candidates={excluded}; FOV contacts above the configured limit={fov_warnings}",
            value={"provenance_path": "exclusions.plane_layout", "excluded_candidate_count": excluded,
                   "fov_warning_count": fov_warnings,
                   "fov_boundary_max_fraction": layout.get("fov_boundary_max_fraction")})
        check["details"] = details
        checks.append(check)
    return checks, payload


EXPLANATIONS = {
    'plane_mode_fallback': 'The requested by-label plan could not use a label map or numeric label rules; global per-path fixed-step placement was used.',
    'connection_anchor_fallback': 'No observed connection was usable in this component; the configured alternate anchor was used.',
    'short_interval_midpoint': 'The requested offset exceeds the interval length, so the plane uses its midpoint.',
    'flow_direction_midpoint': 'Flow direction is unavailable on the selected branch, so the plane uses its midpoint.',
    'placement_search_shift': 'The nominal position failed geometry/support checks; the plane moved within the same label interval.',
    'conditional_level_fallback': 'The requested neighbouring labels were not connected; the configured alternate label level was used.',
    'multiple_connection_anchors': 'One label rule expanded onto several observed connections; confirm that all locations are intended.',
}


def build_plane_placement_checks(workspace, make_check):
    raw = dict(getattr(getattr(workspace, 'derived', None), 'plane_qc', {}) or {})
    layout = dict(raw.get('plane_layout', raw) or {})
    planes = list(getattr(workspace, 'planes', []) or [])
    events, seen = [], set()

    def append(code, label, path, placement, plane_index=None):
        event = dict(code=code, explanation=EXPLANATIONS.get(code, code), label_name=label,
            path_index=path, plane_index=plane_index, requested_anchor=placement.get('requested_anchor', placement.get('anchor')),
            effective_anchor=placement.get('anchor'), requested_offset_mm=placement.get('requested_offset_mm'),
            effective_distance_in_interval_mm=placement.get('distance_in_interval_mm'),
            nominal_distance_in_interval_mm=placement.get('nominal_distance_in_interval_mm'),
            search_shift_mm=placement.get('search_shift_mm'), label_interval_mm=placement.get('label_interval_mm'),
            label_level=placement.get('label_level'), requested_label_level=placement.get('requested_label_level'),
            missing_connected_labels=placement.get('missing_connected_labels', []),
            connection_id=placement.get('connection_id'), scope='plane' if plane_index is not None else 'label_rule')
        signature = (code, label, path, plane_index, placement.get('placement_index'), placement.get('connection_id'))
        if signature not in seen:
            seen.add(signature);events.append(event)

    for code in layout.get('layout_warnings', []):
        append(code, 'global', None, dict(requested_anchor=layout.get('requested_plane_mode'), anchor=layout.get('plane_mode')))
    label_names = {int(value): str(name) for name, value in workspace.skeleton_params.label_map.items()}
    for index, plane in enumerate(planes):
        placement = dict(getattr(plane, 'placement', {}) or {})
        for code in placement_warning_codes(placement):
            append(code, label_names.get(int(plane.segmentation_label), str(plane.segmentation_label)),
                   int(plane.path_index), placement, index)
    for label in layout.get('labels', []):
        name = str(label.get('label_name', 'unknown'))
        for item in label.get('placements', []):
            if name not in {'LRA','RRA'} and item.get('spec', {}).get('anchor') == 'label_connections' and int(item.get('resolved_count', 0)) > 1:
                append('multiple_connection_anchors', name, None, dict(item.get('spec', {}),
                    placement_index=item.get('placement_index')))
                events[-1]['resolved_anchor_count'] = int(item['resolved_count'])
        if not planes:
            for selected in label.get('selected_main_paths', []):
                placement = dict(selected.get('placement', {}) or {})
                for code in placement_warning_codes(placement):
                    append(code, name, selected.get('path_index'), placement)
        present_codes = {event['code'] for event in events if event['label_name'] == name}
        for code in label.get('placement_warnings', []):
            if code not in present_codes:
                append(code, name, None, {})
        for warning in label.get('selection_warnings', []):
            append(str(warning), name, None, {})
    errors = list(layout.get('errors', []))
    status = "recorded" if layout or planes else "unavailable"
    check = make_check('planes.placement_rules', 'Centerline & Planes', status,
        'Plane placement',
        f'{len(events)} placement event(s) recorded.',
        value=dict(events=events, event_count=len(events)))
    check['details'] = [make_check(f'planes.placement_rules:{index}', 'Centerline & Planes', "recorded",
        f"{event['label_name']} · {event['code']}",
        f"{event['explanation']} Path={event['path_index']}; plane={event['plane_index']}; "
        f"anchor={event['requested_anchor']} → {event['effective_anchor']}; "
        f"offset={event['requested_offset_mm']} mm; effective distance={event['effective_distance_in_interval_mm']} mm; "
        f"shift={event['search_shift_mm']} mm.", value=event) for index, event in enumerate(events)]
    if errors:
        check['summary'] = 'Unavailable plane positions: ' + '; '.join(e.get('label_name','global') + ': ' + ', '.join(e.get('reasons',{})) for e in errors)
        check['value'] = dict(errors=errors, historical_events=events)
        check['action'] = 'Inspect plane_qc.json and correct the missing candidate, orientation, interval length or image support. No replacement position was used.'
        error_details = []
        for error in errors:
            label = str(error.get('label_name', 'global'))
            reasons = dict(error.get('reasons', {}))
            detail = make_check('planes.placement_rules:error:' + label, 'Centerline & Planes', "recorded",
                label + ' · Unavailable plane positions',
                '; '.join(str(reason) + ' (' + str(count) + ')' for reason, count in reasons.items()),
                value=error)
            error_details.append(detail)
        check['details'] = error_details + check['details']

    checks = [check]

    mpa = next((row for row in layout.get('labels', []) if row.get('label_name') == 'MPA'), None)
    if not mpa or mpa.get('status') in ('disabled', 'not_configured', 'label_absent'):
        return checks
    specs = mpa.get('rule', {}).get('placements', [])
    if specs and all(spec.get('anchor') != 'label_connections' for spec in specs):
        return checks
    mpa_value = int(mpa.get('segmentation_label') or workspace.skeleton_params.label_map.get('MPA', 0))
    hierarchy = (getattr(workspace, 'graph_hierarchy', {}) or {}).get('paths', [])
    pure = [row for row in hierarchy if row.get('group_name') == 'pulmonary_arteries' and
            set(row.get('label_names', [])) == {'MPA'}]
    inlet = [row for row in pure if row.get('is_inlet')]
    pool = inlet if len(inlet) == 1 else pure
    pool = sorted(pool, key=lambda row: (-float(row.get('length_mm', 0.)), int(row['path_index'])))
    candidates = pool[:1] if len(pool) < 2 or float(pool[0]['length_mm']) > float(pool[1]['length_mm']) + 1e-6 else pool[:2]
    candidate_ids = [int(row['path_index']) for row in candidates]
    if planes:
        actual = [int(plane.path_index) for plane in planes if int(plane.segmentation_label) == mpa_value]
    else:
        actual = [int(row['path_index']) for row in mpa.get('selected_main_paths', []) if row.get('actual_plane_count')]
    covered = len(candidate_ids) == 1 and candidate_ids[0] in actual
    check = make_check('planes.pulmonary_trunk', 'Centerline & Planes', "recorded",
        'MPA trunk plane coverage',
        f'MPA trunk candidate paths={candidate_ids}; actual MPA plane paths={actual}; '
        + ('the trunk candidate has a plane.' if covered else 'the trunk candidate is unmeasured or ambiguous; inspect the connection-based rule.'),
        value=dict(candidate_path_indices=candidate_ids, actual_mpa_plane_path_indices=actual,
            candidate_lengths_mm=[row.get('length_mm') for row in candidates],
            candidate_method='unique pure-MPA inlet, otherwise unique longest pure-MPA path',
            interpretation='A review heuristic, not an anatomical ground truth or an automatic repositioning rule.'))
    checks.append(check)
    return checks
