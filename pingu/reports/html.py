from __future__ import annotations

import base64
import hashlib
import html
import json
import math
from collections import OrderedDict

from pingu.quality.completeness import valid_samples


_DEFAULT_SECTIONS = {"metrics", "curves", "images", "qc", "methods", "videos"}
_RANK = {"error": 4, "warning": 3, "unavailable": 2, "pass": 1, "recorded": 1}
_LABELS = {"error": "Failed", "warning": "Recorded", "unavailable": "Unavailable", "pass": "Recorded", "recorded": "Recorded"}


def _dict(value):
    return value if isinstance(value, dict) else {}


def _list(value):
    return value if isinstance(value, (list, tuple)) else []


def _text(value):
    return "" if value is None else str(value)


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def _first_number(*values):
    return next((value for value in values if _number(value) is not None), None)


def _unique(values):
    return list(dict.fromkeys(values))


def _ids(values):
    result = []
    for value in _list(values):
        if isinstance(value, bool) or value is None:
            continue
        try:
            integer = int(value)
        except (ValueError, TypeError, OverflowError):
            continue
        if integer >= 0 and integer == value:
            result.append(integer)
    return _unique(result)


def _point(value):
    values = _list(value)
    return list(values) if len(values) == 3 and all(_number(v) is not None for v in values) else None


def _safe(value):
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    return str(value)


def _encoded(value):
    return base64.b64encode(json.dumps(_safe(value), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")).decode("ascii")


def _digest(value):
    return hashlib.sha256(json.dumps(_safe(value), sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


def _esc(value):
    return html.escape(_text(value), quote=True)


def _fmt(value, digits=3):
    number = _number(value)
    return "—" if number is None else f"{number:,.{digits}f}".rstrip("0").rstrip(".") if digits else f"{number:,.0f}"


def _status(raw, signature=""):
    validity = _text(raw.get("validity")).lower()
    own_signature = _text(raw.get("dependency_signature"))
    if validity in {"stale", "missing", "partial", "unsupported", "not_assessable", "unavailable"}:
        return "unavailable"
    if own_signature and signature and own_signature != signature:
        return "unavailable"
    from pingu.quality.locations import qc_status
    return {"fail": "error", "error": "error", "failed": "error", "warn": "warning", "warning": "warning", "pass": "pass", "recorded": "recorded"}.get(qc_status(raw), "unavailable")


def _worst(states):
    return max(states, key=lambda state: _RANK.get(state, 2), default="unavailable")


def _state_label(state, validity=""):
    if validity == "stale":
        return "Previous result / needs recalculation"
    return {"current": "Current measurements", "unverified": "Validity not recorded", "missing": "Missing / not calculated", "partial": "Incomplete acquired cycle", "not_run": "Not assessed", "unsupported": "Unsupported input", "not_assessable": "Not assessable"}.get(validity, _LABELS.get(state, "Unavailable"))


def _label_definitions(spatial):
    result = {}
    for raw in _list(spatial.get("label_definitions")):
        raw = _dict(raw)
        label = _first_number(raw.get("label_id"), raw.get("global_id"), raw.get("id"))
        if label is None:
            continue
        name = _text(raw.get("name") or raw.get("source_token"))
        result[label] = {"id": label, "name": name, "nameSource": _text(raw.get("name_source") or raw.get("source")), "aliases": _safe(raw.get("aliases", [])), "verified": raw.get("verified") is True}
    return result


def _label_title(label, definitions):
    record = definitions.get(label, {})
    name = record.get("name")
    return f"{name} [ID {label}]" if name else f"Label {label}"


def _normalise_plane(raw, index, phase_count, definitions, coverage=None):
    raw = _dict(raw)
    metric = _dict(raw.get("metrics"))
    validity = _text(raw.get("validity") or ("unverified" if metric else "missing"))
    plane_id = _text(raw.get("plane_id") or f"legacy-plane-{index}")
    plane_index = _first_number(raw.get("index"), raw.get("plane_index"), index)
    path_index = _first_number(raw.get("path_index"), metric.get("path_index"), -1)
    label = _first_number(raw.get("segmentation_label"), raw.get("label"), metric.get("segmentation_label"), metric.get("label"))
    supplied_name = _text(raw.get("label_name") or metric.get("label_name"))
    label_name = _label_title(label, definitions) if label is not None else supplied_name or _text(raw.get("group")) or "Unlabelled plane"
    if label is not None and label not in definitions and supplied_name:
        label_name = f"{supplied_name} [ID {label}]"
    q_key = "flowrate_signed_mL_s" if "flowrate_signed_mL_s" in metric else "flowrate_mL_s"
    sources = {"q": _list(metric.get(q_key)), "area": _list(metric.get("area_mm2")), "meanVelocity": _list(metric.get("meanv_signed_cm_s_t", metric.get("meanv_cm_s_t"))), "peakVelocity": _list(metric.get("peakv_cm_s_t"))}
    count = phase_count or max(len(v) for v in sources.values())
    coverage = _dict(coverage)
    supplied = _list(coverage.get("sample_valid_t")) or valid_samples(metric, count)
    gaps = set(_ids(coverage.get("missing_phases")))
    if coverage.get("validity") in {"stale", "missing"}:
        validity = coverage["validity"]
    if metric.get("validity") == "stale":
        validity = "stale"
    current = validity in {"current", "partial", "unverified"} and bool(metric)
    series = {key: [_number(values[t]) if current and t < len(values) else None for t in range(count)]
              for key, values in sources.items()}
    sample_valid = []
    for t in range(count):
        area = series["area"][t]
        if area is not None and area <= 0:
            series["area"][t] = None
        valid = (current and t+1 not in gaps and series["q"][t] is not None
                 and t < len(supplied) and supplied[t] is True)
        sample_valid.append(valid)
        if not valid:
            for key in ("q", "meanVelocity", "peakVelocity"):
                series[key][t] = None
    full_cycle = bool(count) and all(sample_valid)
    if current and count and not full_cycle:
        validity = "partial"
    if not metric and validity != "stale":
        validity = "missing"
    aggregate = current and full_cycle and validity != "partial"
    volume_key = "net_netflow_signed_mL_beat" if "net_netflow_signed_mL_beat" in metric else "netflow_mL_beat"
    scalar = lambda key: _number(metric.get(key)) if aggregate else None
    cycle_volume = scalar(volume_key)
    if aggregate and "net_volume_mL_beat" in coverage and coverage.get("sample_valid_t"):
        cycle_volume = _number(coverage["net_volume_mL_beat"])
    areas = [v for v in series["area"] if v is not None]
    summary = {"meanArea": sum(areas)/len(areas) if aggregate and len(areas) == count else None, "cycleVolume": cycle_volume, "cycleVolumeSigned": volume_key == "net_netflow_signed_mL_beat", "peakNormalVelocity": scalar("peakv_cm_s"), "meanNormalVelocity": scalar("meanv_signed_cm_s" if "meanv_signed_cm_s" in metric else "meanv_cm_s"), "refluxFraction": scalar("reflux_fraction")}
    extra_keys = [key for key in metric if any(token in key.lower() for token in ("wss", "pressure", "tke", "vortic", "swirl", "q_criterion"))]
    extras = {key: _safe(metric[key]) for key in extra_keys}
    if not current:
        extras = {key: None for key in extra_keys}
    review_metric = {key: value for key, value in metric.items() if key in {
        "roi_area_mm2", "effective_area_mm2", "netflow_forward_mL_beat", "netflow_reverse_mL_beat",
        "net_netflow_signed_mL_beat"} or key.startswith(("wss_wall_", "tke_", "relative_pressure_", "pressure_gradient_"))} if current else {}
    for family, flag in _dict(metric.get("field_validity")).items():
        if flag == "stale":
            from pingu.core.plane_state import metric_family
            review_metric = {k: v for k, v in review_metric.items() if metric_family(k) != family}
            extras = {k: v for k, v in extras.items() if metric_family(k) != family}
    if not aggregate:
        for key in ("netflow_forward_mL_beat", "netflow_reverse_mL_beat", "net_netflow_signed_mL_beat"):
            review_metric.pop(key, None)
    return {"reviewMetric": review_metric, "placement": _safe(raw.get("placement")), "reviewSlices": _list(raw.get("review_slices")) if current else [], "id": plane_id, "index": plane_index, "pathId": path_index, "labelId": label, "name": _text(raw.get("name")), "labelName": label_name, "labelDefinition": definitions.get(label), "group": _text(raw.get("group") or raw.get("group_name")), "center": _point(raw.get("center_mm") or raw.get("center")), "normal": _point(raw.get("normal")), "validity": validity, "stateLabel": _state_label("pass" if validity == "current" else "unavailable", validity), "geometryRevision": raw.get("geometry_revision"), "roiRevision": raw.get("roi_revision"), "phaseCount": count, "series": series, "sampleValid": sample_valid, "invalidReasons": _list(metric.get("sample_invalid_reason_t")), "summary": summary, "qConvention": "Signed flow" if q_key == "flowrate_signed_mL_s" else "Plane-normal flow", "extras": extras, "fieldValidity": _dict(metric.get("field_validity")), "staleReason": _text(raw.get("stale_reason") or metric.get("stale_reason"))}


def _normalise_check(raw, parents, signature, planes, definitions):
    raw = _dict(raw)
    identity = _text(raw.get("issue_id") or raw.get("id") or "check-"+_digest(raw))
    status = _status(raw, signature)
    validity = _text(raw.get("validity") or "current")
    if raw.get("dependency_signature") and signature and raw.get("dependency_signature") != signature:
        validity = "stale"
    plane_ids = _unique([_text(v) for v in _list(raw.get("plane_ids"))])
    path_ids = _ids(raw.get("path_ids"))
    path_ids = _unique(path_ids + [p["pathId"] for p in planes if p["id"] in plane_ids and p["pathId"] >= 0])
    label_ids = _ids(raw.get("label_ids"))
    association_source = "Typed source scope"
    chain = [raw, *reversed(parents)]
    if not label_ids:
        labelled = next((r for r in chain if _ids([_dict(r.get("observed", r.get("value"))).get("label")])), None)
        if labelled:
            label_ids = _ids([_dict(labelled.get("observed", labelled.get("value"))).get("label")])
            association_source = "Structured observed.label" if labelled is raw else "Structured parent observed.label"
    phase_indices = _ids(raw.get("phase_indices"))
    if not phase_indices:
        for node in chain:
            phase = _first_number(node.get("phase_index"), _dict(node.get("observed", node.get("value"))).get("phase_index"))
            if phase is not None and phase >= 0 and int(phase) == phase:
                phase_indices = [int(phase)]
                break
    source_scope = _text(raw.get("scope_kind") or "global")
    scope = "label" if label_ids and not path_ids and not plane_ids else source_scope
    rule = _text(raw.get("rule_id") or _text(raw.get("id")).split(":")[0])
    title = _text(raw.get("title") or raw.get("id") or "QC check")
    source_phase_scope = _text(raw.get("phase_scope") or "whole_cycle")
    return {"id": identity, "ruleId": rule, "ruleTitle": _text(parents[0].get("title")) if parents else title, "title": title, "status": status, "sourceStatus": _text(raw.get("status") or "not_run"), "validity": validity, "statusLabel": _state_label(status, validity if validity != "current" else _text(raw.get("status")) if status == "unavailable" else ""), "summary": _text(raw.get("summary") or raw.get("message")), "threshold": _safe(raw.get("threshold")), "observed": _safe(raw.get("observed", raw.get("value"))), "unit": _text(raw.get("unit")), "action": _text(raw.get("action") or "Review the supplied evidence before changing this result."), "stage": _text(raw.get("stage")), "scope": scope, "sourceScope": source_scope, "phaseScope": source_phase_scope, "phaseIndices": phase_indices, "planeIds": plane_ids, "pathIds": path_ids, "labelIds": label_ids, "labelNames": [_label_title(label, definitions) for label in label_ids], "associationSource": association_source, "locationMethod": _text(raw.get("location_method") or "none"), "signature": _text(raw.get("dependency_signature") or signature), "sourceIssueIds": [identity], "records": [], "required": raw.get("required") is not False}


def _collect_checks(snapshot, planes, definitions):
    signature = _text(snapshot.get("dependency_signature"))
    all_checks = OrderedDict()
    selected = []

    def visit(raw, parents):
        check = _normalise_check(raw, parents, signature, planes, definitions)
        all_checks.setdefault(check["id"], check)
        children = []
        for child in _list(raw.get("details")):
            if isinstance(child, dict):
                children.extend(visit(child, [*parents, raw]))
        if check["status"] in {"pass", "recorded"}:
            return children
        if children:
            if _RANK[check["status"]] > max(_RANK[c["status"]] for c in children):
                return [check, *children]
            return children
        return [check]

    for raw in _list(_dict(snapshot.get("quality")).get("checks")):
        if isinstance(raw, dict):
            selected.extend(visit(raw, []))
    spatial = _dict(snapshot.get("spatial_context"))
    for raw in _list(spatial.get("unlocated_checks")):
        if isinstance(raw, dict):
            check = _normalise_check(raw, [], signature, planes, definitions)
            is_new = check["id"] not in all_checks
            all_checks.setdefault(check["id"], check)
            if is_new and check["status"] not in {"pass", "recorded"}:
                selected.append(all_checks[check["id"]])
    for marker in _list(spatial.get("markers")):
        marker = _dict(marker)
        for raw in _list(marker.get("checks")):
            if not isinstance(raw, dict):
                continue
            raw = {**{key: marker[key] for key in ("scope_kind", "plane_ids", "path_ids", "label_ids", "phase_scope", "phase_indices", "location_method") if key in marker}, **raw}
            check = _normalise_check(raw, [], signature, planes, definitions)
            is_new = check["id"] not in all_checks
            all_checks.setdefault(check["id"], check)
            if is_new and check["status"] not in {"pass", "recorded"}:
                selected.append(all_checks[check["id"]])
    selected = list(OrderedDict((c["id"], c) for c in selected).values())
    buckets = OrderedDict()
    for check in selected:
        key = _digest({k: check[k] for k in ("ruleId", "planeIds", "pathIds", "labelIds", "scope", "validity", "signature", "threshold")}) if check["phaseIndices"] and (check["planeIds"] or check["pathIds"] or check["labelIds"]) else check["id"]
        buckets.setdefault(key, []).append(check)
    groups = []
    for key, records in buckets.items():
        if len(records) == 1:
            groups.append(records[0])
            continue
        worst = max(records, key=lambda c: _RANK[c["status"]])
        phases = sorted(_unique([t for c in records for t in c["phaseIndices"]]))
        location = " / ".join(worst["labelNames"] or [f"Path {v}" for v in worst["pathIds"]]) or "Linked planes"
        groups.append({**worst, "id": "group-"+key, "title": f"{location} · {worst['ruleTitle']} · {len(phases)} phases", "summary": f"{len(records)} original records for this rule and location. Expand the individual phase evidence below.", "sourceIssueIds": [c["id"] for c in records], "phaseIndices": phases, "records": sorted(records, key=lambda c: min(c["phaseIndices"] or [-1]))})
    groups.sort(key=lambda c: (-_RANK[c["status"]], c["title"]))
    return list(all_checks.values()), groups


def _normalise_spatial(raw, checks, groups):
    raw = _dict(raw)
    check_map = {c["id"]: c for c in checks}
    group_by_source = {source_id: group["id"] for group in groups for source_id in group["sourceIssueIds"]}
    paths = []
    for index, source in enumerate(_list(raw.get("paths"))):
        source = _dict(source)
        points = [_point(v) for v in _list(source.get("points_mm"))]
        points = [v for v in points if v is not None]
        if points:
            paths.append({"id": _first_number(source.get("path_id"), index), "points": points, "labelIds": _ids(source.get("label_ids")), "group": _text(source.get("group_name")), "sampled": bool(source.get("display_sampled")), "source": _text(source.get("source"))})
    segmentation = _dict(raw.get("segmentation"))
    points, labels = [], []
    raw_labels = _list(segmentation.get("label_ids"))
    for index, point in enumerate(_list(segmentation.get("points_mm"))):
        point = _point(point)
        if point is not None:
            points.append(point)
            labels.append(raw_labels[index] if index < len(raw_labels) and _number(raw_labels[index]) is not None else None)
    skeleton = [_point(p) for p in _list(_dict(raw.get("skeleton")).get("points_mm"))]
    skeleton = [p for p in skeleton if p is not None]
    markers = []
    for index, source in enumerate(_list(raw.get("markers"))):
        source = _dict(source)
        point = _point(source.get("point_mm")) or _point(source.get("position_mm"))
        if point is None:
            continue
        issue_ids = _unique([_text(v) for v in _list(source.get("issue_ids"))] + [_text(v.get("issue_id") or v.get("id")) for v in _list(source.get("checks")) if isinstance(v, dict)])
        resolved = [check_map[uid] for uid in issue_ids if uid in check_map]
        state = _worst([c["status"] for c in resolved])
        if _text(source.get("status")) in {"stale", "missing", "not_run", "unavailable"}:
            state = "unavailable"
        if not resolved:
            state = "unavailable"
        markers.append({"id": _text(source.get("marker_id") or f"marker-{index}"), "point": point, "status": state, "sourceStatus": _text(source.get("status")), "title": _text(source.get("title") or (resolved[0]["title"] if resolved else "Unassessed location")), "summary": _text(source.get("summary") or (resolved[0]["summary"] if resolved else "No explicit check evidence was supplied for this location.")), "issueIds": issue_ids, "groupIds": _unique([group_by_source[uid] for uid in issue_ids if uid in group_by_source]), "planeIds": _unique([_text(v) for v in _list(source.get("plane_ids"))] + [uid for c in resolved for uid in c["planeIds"]]), "pathIds": _unique(_ids(source.get("path_ids")) + [uid for c in resolved for uid in c["pathIds"]]), "labelIds": _unique(_ids(source.get("label_ids")) + [uid for c in resolved for uid in c["labelIds"]]), "scope": _text(source.get("scope_kind") or "unknown"), "phaseScope": _text(source.get("phase_scope") or "whole_cycle"), "phaseIndices": _unique(_ids(source.get("phase_indices")) + [phase for c in resolved for phase in c["phaseIndices"]]), "locationMethod": _text(source.get("location_method") or "source coordinate")})
    surfaces = []
    for source in _list(raw.get("surfaces")):
        source = _dict(source)
        vertices = [_point(v) for v in _list(source.get("vertices_mm"))]
        if not vertices or any(v is None for v in vertices):
            continue
        triangles = [list(tri) for tri in _list(source.get("triangles")) if len(_list(tri)) == 3 and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(vertices) for i in tri)]
        if triangles:
            colors = _list(source.get("face_labels"))
            surfaces.append({"vertices": vertices, "triangles": triangles, "labelId": source.get("label_id"),
                             "faceLabels": colors if len(colors) == len(triangles) == len(source["triangles"]) else []})
    bounds = _list(raw.get("bounds_mm"))
    bounds = [_point(bounds[0]), _point(bounds[1])] if len(bounds) == 2 else []
    if len(bounds) != 2 or any(v is None for v in bounds):
        all_points = [*points, *skeleton, *[p for path in paths for p in path["points"]], *[m["point"] for m in markers]]
        bounds = [[min(p[a] for p in all_points) for a in range(3)], [max(p[a] for p in all_points) for a in range(3)]] if all_points else [[-1, -1, -1], [1, 1, 1]]
    return {"available": bool(paths or points or skeleton or surfaces or markers), "coordinateSystem": _text(raw.get("coordinate_system") or "local_mm"), "originMm": _point(raw.get("origin_mm")), "bounds": bounds, "paths": paths, "skeleton": skeleton, "segmentation": {"points": points, "labels": labels, "representation": _text(segmentation.get("representation") or "unavailable"), "source": _text(segmentation.get("source")), "phaseScope": _text(segmentation.get("phase_scope") or "not supplied"), "sampled": bool(segmentation.get("display_sampled")), "originalCount": segmentation.get("original_count")}, "surfaces": surfaces, "markers": markers, "notes": [_text(v) for v in _list(raw.get("notes"))], "globalIssueIds": [_text(v) for v in _list(raw.get("global_issue_ids"))], "unlocatedIssueIds": [_text(v) for v in _list(raw.get("unlocated_issue_ids"))]}


def _build_model(snapshot, sections):
    spatial_raw = _dict(snapshot.get("spatial_context"))
    definitions = _label_definitions(spatial_raw)
    phase_count = max(0, int(_first_number(snapshot.get("phase_count"), 0)))
    coverage = _dict(_dict(snapshot.get("quality")).get("completeness"))
    coverage_rows = _list(coverage.get("planes"))
    by_id = {row["plane_id"]: row for row in coverage_rows if row.get("plane_id")}
    by_index = {row["plane_index"]: row for row in coverage_rows if "plane_index" in row and not row.get("plane_id")}
    planes = []
    for i, raw in enumerate(_list(snapshot.get("planes"))):
        key = raw.get("index", raw.get("plane_index", i))
        row = by_id.get(raw.get("plane_id")) or by_index.get(key)
        planes.append(_normalise_plane(raw, i, phase_count, definitions, row))
    phase_count = max([phase_count, *[p["phaseCount"] for p in planes]])
    checks, groups = _collect_checks(snapshot, planes, definitions)
    spatial = _normalise_spatial(spatial_raw, checks, groups)
    located_ids = {uid for marker in spatial["markers"] for uid in marker["issueIds"]}
    for group in groups:
        group["located"] = any(uid in located_ids for uid in group["sourceIssueIds"])
        group["global"] = not group["planeIds"] and not group["pathIds"] and not group["labelIds"]
    quality = _dict(snapshot.get("quality"))
    images = []
    for source in _list(snapshot.get("images")):
        source = _dict(source)
        if source.get("mime") != "image/png" or source.get("dependency_signature") != snapshot.get("dependency_signature"):
            continue
        try:
            data = base64.b64decode(source.get("data_base64", ""), validate=True)
        except (ValueError, TypeError):
            continue
        if len(data) < 33 or not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
            continue
        images.append({"data": base64.b64encode(data).decode("ascii"), "caption": _text(source.get("caption")), "planeId": source.get("plane_id"), "phase": _number(source.get("phase"))})
    source = _text(snapshot.get("source"))
    source_name = source.replace("\\", "/").rsplit("/", 1)[-1] or "Untitled case"
    return {"schema": "pingu.html-view.v1", "title": source_name, "source": source, "createdAt": _text(snapshot.get("created_at")), "revision": snapshot.get("analysis_revision"), "snapshotId": _text(snapshot.get("snapshot_id")), "signature": _text(snapshot.get("dependency_signature")), "overallStatus": _text(quality.get("overall_status") or "not_recorded"), "interpretation": _text(quality.get("interpretation") or "Automated checks support review; they do not identify a clinical diagnosis."), "sections": sorted(sections), "phaseCount": phase_count, "rrMs": _number(snapshot.get("rr_ms")), "planes": planes, "checks": checks, "groups": groups, "spatial": spatial, "images": images, "labelDefinitions": list(definitions.values()), "pwv": _safe(_list(snapshot.get("pwv")))}


def _badge(state, label=None):
    return f'<span class="badge {_esc(state)}">{_esc(label or _LABELS.get(state, "Unavailable"))}</span>'


def _evidence_markup(check):
    observed = json.dumps(check["observed"], ensure_ascii=False, indent=2) if isinstance(check["observed"], (dict, list)) else _text(check["observed"])
    threshold = json.dumps(check["threshold"], ensure_ascii=False) if isinstance(check["threshold"], (dict, list)) else _text(check["threshold"])
    location = " · ".join([*([f"Path {v}" for v in check["pathIds"]]), *check["labelNames"]]) or ("Global / no spatial anchor" if check.get("global") else check["scope"])
    rows = [("Message", check["summary"] or "No additional message supplied."), ("Scope", location), ("Phases", ", ".join(map(str, check["phaseIndices"])) if check["phaseIndices"] else check["phaseScope"].replace("_", " ")), ("Threshold", threshold or "Not supplied"), ("Next action", check["action"]), ("Source issue ID", ", ".join(check["sourceIssueIds"]))]
    output = '<dl class="evidence-grid">'+"".join(f"<dt>{_esc(label)}</dt><dd>{_esc(value)}</dd>" for label, value in rows)+"</dl>"
    if observed:
        output += '<details class="source-values" data-print-open><summary>Recorded evidence</summary><pre>'+_esc(observed)+"</pre></details>"
    if check["records"]:
        output += '<details class="phase-records" data-print-open><summary>'+str(len(check["records"]))+' original phase records</summary><div class="table-wrap"><table><thead><tr><th>Phase</th><th>Result</th><th>Message and recorded values</th><th>Source ID</th></tr></thead><tbody>'
        for record in check["records"]:
            output += "<tr><td>"+_esc(", ".join(map(str, record["phaseIndices"])))+"</td><td>"+_badge(record["status"])+"</td><td>"+_esc(record["summary"])+"<pre>"+_esc(json.dumps(record["observed"], ensure_ascii=False, indent=2))+"</pre></td><td class=mono>"+_esc(record["id"])+"</td></tr>"
        output += "</tbody></table></div></details>"
    return output


def _required_markup(model):
    groups = [g for g in model["groups"] if g["status"] == "error" or g["validity"] == "stale"]
    rows = []
    for index, check in enumerate(groups):
        location = "Global" if check["global"] else "Located" if check["located"] else "No spatial anchor"
        rows.append(f'<details class="finding {check["status"]}" id="finding-{index}" data-issue-id="{_esc(check["id"])}" data-print-open><summary>{_badge(check["status"], check["statusLabel"])}<span><strong>{_esc(check["title"])}</strong><small>{_esc(check["summary"])} · {_esc(location)}</small></span></summary><div class="finding-body">'+_evidence_markup(check)+"</div></details>")
    if not rows:
        return ""
    return '<section class="panel" id="required"><h2>Unavailable results</h2>' + "".join(rows) + '</section>'



def _measurement_markup(model):
    rows = []
    for plane in model["planes"]:
        summary = plane["summary"]
        row_state = "pass" if plane["validity"] == "current" else "unavailable"
        rows.append('<tr data-measurement-plane="'+_esc(plane["id"])+'"><td><button class="link" type="button" data-select-plane="'+_esc(plane["id"])+'">'+_esc(plane["name"] or plane["labelName"])+"</button><small>"+_esc(f"Path {plane['pathId']}" if plane["pathId"] >= 0 else "No path association")+"</small></td><td>"+_esc(plane["index"])+"</td><td>"+_badge(row_state, plane["stateLabel"])+"<small>"+str(sum(plane["sampleValid"]))+" / "+str(plane["phaseCount"])+" samples</small></td>"+"".join('<td class="num">'+_fmt(value)+"</td>" for value in (summary["meanArea"], summary["cycleVolume"], summary["peakNormalVelocity"], summary["meanNormalVelocity"], summary["refluxFraction"]*100 if summary["refluxFraction"] is not None else None))+"</tr>")
    table = '<div class="table-wrap"><table class="metrics-table"><thead><tr><th>Vessel / path</th><th>Plane</th><th>Result</th><th>Mean area<br>mm²</th><th>Net flow volume<br>mL/cycle</th><th>Peak |normal v|<br>cm/s</th><th>Mean normal v<br>cm/s</th><th>Reflux<br>%</th></tr></thead><tbody>'+"".join(rows)+"</tbody></table></div>" if rows else '<p class="empty">No plane measurements were supplied.</p>'
    return '<section class="panel" id="measurements"><div class="panel-heading"><div><h2>Core plane measurements</h2><p>Signed cycle volume is preferred. Legacy files may provide only unsigned volumes. Incomplete cycles have no complete-cycle summary.</p></div></div>'+table+"</section>"


def _video_markup(model):
    rows = model.get("videos", [])
    result = ['<section class="panel" id="videos"><div class="panel-heading"><div><h2>Rotation and playback videos</h2><p>Each video belongs to this case and result version. Camera rotation and cardiac-phase playback are recorded separately. Missing or stale videos are never shown as current evidence.</p></div></div><div class="panel-body">']
    if not rows:
        result.append('<p>No report videos are available. In the GUI, choose Review &amp; Export &gt; Generate QC Videos to render the available computed families.</p>')
    for row in rows:
        state = _text(row.get('validity', 'missing'))
        result.append('<details><summary>'+_esc(row.get('title') or row.get('family'))+' · '+_esc(state)+'</summary>')
        url = _text(row.get('url'))
        safe_url = bool(url) and not url.startswith(('/', '\\')) and ':' not in url.split('/')[0]
        if state == 'current' and safe_url:
            result.append('<video controls loop playsinline preload="metadata" style="width:100%;max-width:1100px"><source src="'+_esc(url)+'" type="'+_esc(row.get('mime', 'video/mp4'))+'">Video playback is unavailable. Open the exported video in a compatible player.</video>')
            result.append('<p><a href="'+_esc(url)+'">Open video file</a></p>')
        else:
            result.append('<p>Needs generation or refresh. A completed metric does not imply that its video was generated.</p>')
        if row.get('browser_error'):
            result.append('<p>Browser playback preparation failed: '+_esc(row['browser_error'])+'</p>')
        result.append('<p>Camera: '+_esc(row.get('camera_behavior', 'not recorded'))+' · Phases: '+_esc(row.get('phase_behavior', 'not recorded'))+'</p></details>')
    return ''.join(result)+'</div></section>'


def _source_evidence(snapshot, model, sections):
    body = ['<details class="card source-evidence" id="source-records"><summary>Source records</summary>',
            f'<div class="pad"><p>{_esc(model["interpretation"])}</p>', _required_markup(model)]
    if "metrics" in sections:
        if _dict(_dict(snapshot.get("quality")).get("completeness")).get("request_measurements", True) and model["planes"]:
            body.append(_measurement_markup(model))
        if model["pwv"]:
            body.append('<section class="panel"><div class="panel-heading"><h2>PWV analysis groups</h2></div>'
                        '<div class="table-wrap"><table><thead><tr><th>Group</th><th>Result</th><th>PWV (m/s)</th>'
                        '<th>R²</th><th>Acquired interval (ms)</th><th>Effective span (mm)</th><th>Message</th>'
                        '</tr></thead><tbody>')
            for result in model["pwv"]:
                current = result.get("status") == "ok" and result.get("validity") != "stale"
                fields = (result.get("name"), "Current" if current else result.get("validity") or "Not assessable",
                          _fmt(result.get("pwv_m_s")) if current else "—",
                          _fmt(result.get("fit_r2")) if current else "—",
                          _fmt(result.get("original_sample_interval_ms")),
                          _fmt(result.get("effective_span_mm")), result.get("message"))
                body.append("<tr>" + "".join(f"<td>{_esc(field)}</td>" for field in fields) + "</tr>")
            body.append("</tbody></table></div></section>")
    if "qc" in sections:
        body.append('<details class="panel"><summary>All source checks</summary><div class="table-wrap">'
                    '<table><thead><tr><th>Check</th><th>Status</th><th>Message</th><th>Scope</th>'
                    '</tr></thead><tbody>')
        for check in model["checks"]:
            body.append(f'<tr><td>{_esc(check["title"])}<small>{_esc(check["id"])}</small></td>'
                        f'<td>{_badge(check["status"], check["statusLabel"])}</td>'
                        f'<td>{_esc(check["summary"])}</td><td>{_esc(check["scope"])}</td></tr>')
        body.append("</tbody></table></div></details>")
    if "videos" in sections:
        body.append(_video_markup(model))
    if "images" in sections:
        for image in model["images"]:
            caption = _esc(image["caption"])
            body.append(f'<figure><img loading="lazy" src="data:image/png;base64,{image["data"]}" '
                        f'alt="{caption}"><figcaption>{caption}</figcaption></figure>')
    if "methods" in sections:
        methods = {key: snapshot.get(key) for key in ("parameters", "parameters_sha256", "source_metadata",
                   "segmentation_source", "segmentation_provenance", "spacing_mm", "origin_mm", "rr_ms",
                   "artifact_signatures")}
        methods["source_metadata"] = {k: v for k, v in _dict(methods["source_metadata"]).items()
                                      if k != "quality_reviews"}
        methods.update(label_definitions=model["labelDefinitions"], spatial_notes=model["spatial"]["notes"])
        body.append(f'<details class="panel"><summary>Methods and provenance</summary>'
                    f'<p class="mono">Snapshot {_esc(model["snapshotId"])}</p>'
                    f'<pre>{_esc(json.dumps(methods, ensure_ascii=False, indent=2))}</pre></details>')
    machine = {key: value for key, value in snapshot.items() if key != "review_assets"}
    body.append('<details class="panel"><summary>Machine-readable snapshot (base64 JSON)</summary>'
                '<pre id="snapshot">' + _encoded(machine) + "</pre></details></div></details>")
    return "".join(body)


def render_report_html(snapshot, *, sections=None, video_urls=None):
    from pingu.reports.review_html import render_review_document

    snapshot = _safe(_dict(snapshot))
    sections = _DEFAULT_SECTIONS.copy() if sections is None else set(sections) & _DEFAULT_SECTIONS
    model = _build_model(snapshot, sections)
    model["videos"] = _safe(list(video_urls if video_urls is not None else snapshot.get("videos", [])))
    return render_review_document(snapshot, model, sections, _source_evidence(snapshot, model, sections))
