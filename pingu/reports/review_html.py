import base64
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re
import struct

from pingu.reports.brand import penguin_uri
from pingu.reports.overview import alert_markup, case_overview, measurement_rows, processing_facts
from pingu.reports.review_evidence import encode_json


_GROUPS = {
    "aorta_systemic_branches": ("A", "Aorta & systemic branches"),
    "pulmonary_arteries": ("P", "Pulmonary arteries"),
    "portal_splenic_venous": ("V", "Portal & splenic veins"),
}
_COLORS = ("#81c8ff", "#5de2b4", "#d2a1ff", "#f6d478", "#e7a384", "#9ab6b8")
_MEASUREMENTS = (
    ("Flow", "mL/s", "q"), ("Area", "mm²", "area"), ("Mean velocity", "cm/s", "meanVelocity"),
    ("Peak velocity", "cm/s", "peakVelocity"), ("Mean WSS", "Pa", "wss_wall_mean_Pa_t"),
    ("Peak WSS", "Pa", "wss_wall_peak_Pa_t"), ("Mean TKE", "J/m³", "tke_mean_J_m3_t"),
    ("Peak TKE", "J/m³", "tke_peak_J_m3_t"), ("Relative pressure", "Pa", "relative_pressure_mean_Pa_t"),
    ("Pressure gradient", "Pa/m", "pressure_gradient_mag_mean_Pa_m_t"),
)


@lru_cache(maxsize=2)
def _asset(name):
    return (Path(__file__).with_name("assets") / name).read_text(encoding="utf-8")


def _group_order(graphs, steps):
    order = []
    for names in ([*group.get("stages", {})] for group in graphs.values()):
        for i, name in enumerate(names):
            if name in order:
                continue
            anchor = next((later for later in names[i + 1:] if later in order), None)
            if anchor is None:
                order.append(name)
            else:
                order.insert(order.index(anchor), name)
    for step in steps:
        if step["name"] not in order and step.get("records"):
            order.append(step["name"])
    return order


def _stage_data(snapshot, model, sections):
    graphs = snapshot.get("graph_review_outputs", {}) if "images" in sections else {}
    steps = snapshot.get("processing_steps", []) if "qc" in sections else []
    records = {step["name"]: [dict(row) for row in step.get("records", [])] for step in steps}
    missing = {step["name"]: step.get("missing", []) for step in steps}
    checks = {check["id"]: check for check in model["checks"]}
    for marker in model["spatial"]["markers"] if "qc" in sections and "images" in sections else []:
        if marker["locationMethod"] != "flow_segment_midpoint":
            continue
        check = next((checks[key] for key in marker["issueIds"] if key in checks), {})
        parts = check.get("title", "").split(" · ")
        group = parts[1] if len(parts) > 2 else ""
        row = {"id": marker["id"], "group": group, "action": "retained", "reason": marker["summary"],
               "points": [marker["point"]], "issueIds": marker["issueIds"]}
        records.setdefault("Flow-C filtering", []).append(row)
    groups, node_ids = [], {}
    all_groups = dict.fromkeys([*graphs, *(row["group"] for rows in records.values() for row in rows)])
    for i, key in enumerate(all_groups):
        prefix, name = _GROUPS.get(key, (f"G{i + 1}", key.replace("_", " ").capitalize() or "Unassigned"))
        native = graphs.get(key, {})
        geometry = native.get("geometry", [])
        stages = native.get("stages", {})
        nodes = {}
        for raw in geometry.values() if isinstance(geometry, dict) else geometry:
            for node in struct.iter_unpack("<fff", base64.b64decode(raw["points"])):
                location = tuple(round(value, 3) for value in node)
                if location not in nodes:
                    nodes[location] = f"{prefix}-N{len(nodes) + 1:03}"
        node_ids[key] = nodes
        groups.append({"key": key, "name": name, "prefix": prefix, "color": _COLORS[i % len(_COLORS)],
                       "stages": stages, "geometry": geometry})
    lookup = {group["key"]: group for group in groups}
    order = _group_order(graphs, [{"name": name, "records": rows} for name, rows in records.items()])
    counters = dict.fromkeys(all_groups, 0)
    for name in order:
        for row in records.get(name, []):
            key = row["group"]
            group = lookup[key]
            counters[key] += 1
            points = row.get("points") or []
            row["code"] = f"{group['prefix']}-{'E' if len(points) == 2 else 'S'}{counters[key]:03}"
            row["groupName"] = group["name"]
            anchors = {}
            for point in points[:1] + points[-1:]:
                label = node_ids[key].get(tuple(round(value, 3) for value in point))
                if label:
                    anchors[label] = point
            row["nodes"] = list(anchors)
            row["nodeAnchors"] = list(anchors.items())
    return groups, order, records, missing


def _surface(spatial):
    vertices, triangles, labels = [], [], []
    for part in spatial["surfaces"]:
        offset = len(vertices)
        vertices.extend(part["vertices"])
        triangles.extend([v + offset for v in face] for face in part["triangles"])
        labels.extend(part["faceLabels"] or [part["labelId"]] * len(part["triangles"]))
    return [vertices, triangles, labels]


def _plane(plane, metric_keys):
    metric = plane["reviewMetric"]
    series = {**plane["series"], **plane["extras"]}
    slices = [None if not row else {
        "source": row.get("source", "Cut plane"), "windowed": bool(row.get("windowed")),
        "size": row["size"], "fov": row["fov_mm"], "graySize": row["size"],
        "g": row.get("gray"), "m": row["mask"],
    } for row in plane["reviewSlices"]]
    label_name = re.sub(r" \[ID \d+\]$", "", plane["labelName"])
    name = plane["name"] or label_name
    return {"id": plane["id"], "index": plane["index"], "name": name,
            "p": plane["center"], "normal": plane["normal"], "pathId": plane["pathId"], "labelId": plane["labelId"],
            "series": [series.get(key) or [] for key in metric_keys], "slices": slices,
            "summary": [plane["summary"]["cycleVolume"], metric.get("netflow_forward_mL_beat"),
                        metric.get("netflow_reverse_mL_beat")],
            "wssWallCounts": metric.get("wss_wall_valid_sample_count_t") or [],
            "signedCycleVolume": plane["summary"]["cycleVolumeSigned"],
            "validity": plane["stateLabel"], "placement": plane["placement"]}


def _pattern_script(identifier, content, mime="application/octet-stream"):
    return f'<script id="{identifier}" type="{mime}">{content}</script>'


def render_review_document(snapshot, model, sections, evidence):
    spatial = model["spatial"]
    groups, order, decisions, missing = _stage_data(snapshot, model, sections)
    overview = case_overview(snapshot, model)
    curves, metrics_on = "curves" in sections, "metrics" in sections
    has_results = overview["requested"] and (curves or metrics_on)
    spatial_on = "images" in sections
    metrics = [row for row in _MEASUREMENTS if row[2] in {"q", "area", "meanVelocity", "peakVelocity"}
               or any(row[2] in plane["extras"] for plane in model["planes"])]
    planes = [_plane(plane, [row[2] for row in metrics]) for plane in model["planes"]]
    for plane in planes:
        if not spatial_on:
            plane["slices"] = []
            plane["p"] = plane["normal"] = None
        if not has_results:
            plane["wssWallCounts"] = []
            plane["series"] = [[] for _ in metrics]
            plane["summary"] = []
    assets = snapshot.get("review_assets", {}) if spatial_on else {}
    meta = assets.get("meta", {})
    pcmra = meta.get("prep", {}).get("pcmra", {})
    bounds = spatial["bounds"] if spatial_on else None
    if not bounds and pcmra.get("shape"):
        bounds = [[0, 0, 0], [(n - 1) * step for n, step in zip(pcmra["shape"], pcmra["resolution"])]]
    scene = spatial_on and (spatial["available"] or any(plane["p"] and plane["normal"] for plane in planes)
                            or any(layer.get("available") for layer in meta.values()))
    status = snapshot.get("metric_output_status", {})
    packed = {"phaseCount": max(1, model["phaseCount"]), "rr": model["rrMs"], "planes": planes,
              "bounds": bounds or [[0, 0, 0], [1, 1, 1]],
              "paths": spatial["paths"] if spatial_on else [],
              "extractedPaths": snapshot.get("extracted_paths", []) if spatial_on else [],
              "planeRules": snapshot.get("plane_rule_outcomes", []) if "qc" in sections else [],
              "labelNames": {row["id"]: row["name"] for row in model["labelDefinitions"]},
              "surface": _surface(spatial) if spatial_on else [[], [], []],
              "boundary": spatial["segmentation"]["points"] if spatial_on else [],
              "skeleton": spatial["skeleton"] if spatial_on else [],
              "groups": groups, "order": order, "decisions": decisions, "missing": missing,
              "issues": overview["issues"], "target": overview["target"], "hasResults": has_results, "status": status, "metrics": [row[:2] for row in metrics],
              "correction": snapshot.get("source_metadata", {}).get("background_phase_correction", {}),
              "segmentation": snapshot.get("segmentation_source", ""),
              "spatial": scene, "includeMetrics": has_results and metrics_on,
              "includeCurves": has_results and curves}
    template = _asset("review.html")
    if overview["coverage"].get("rr_measured") is False:
        template = template.replace("Net volume (mL/beat)", "Net volume (mL/beat, assumed RR)")
    count = model["phaseCount"]
    if not overview["requested"]:
        message = ("Plane measurements were not requested." if overview["status"] != "unknown"
                   else "No measurement request was recorded in this snapshot.")
    elif not (curves or metrics_on):
        message = "Plane measurements and curves were omitted from this export."
    else:
        message = "No measurement planes are available."
    values = {
        "{{CASE_TITLE}}": escape(model["title"]),
        "{{STATUS}}": escape(overview["status"]),
        "{{STATE}}": escape(overview["label"]),
        "{{COUNTS}}": overview["counts"],
        "{{ALERT}}": alert_markup(overview["issues"], scene or has_results, "qc" in sections),
        "{{PHASES}}": str(count),
        "{{PHASE_LABEL}}": "phase" if count == 1 else "phases",
        "{{SHOW_GRID}}": "" if has_results and planes else "hidden",
        "{{COLUMNS}}": "both" if metrics_on and curves else "metrics" if metrics_on else "curves",
        "{{EMPTY}}": "" if has_results and planes else '<p class="card pad">'+message+'</p>',
        "{{ROWS}}": measurement_rows(planes, count, metrics_on, curves) if has_results else "",
        "{{FACTS}}": processing_facts(snapshot, model, overview, "qc" in sections),
        "{{MEDIA}}": "" if scene else "hidden",
        "{{SOURCE_EVIDENCE}}": evidence,
        "{{PENGUIN_URI}}": penguin_uri(),
    }
    template = re.sub(r"\{\{[A-Z_]+\}\}", lambda match: values[match[0]], template)
    resources = assets.get("resources", {})
    script = [_pattern_script("caseData", encode_json(packed)),
              _pattern_script("resources", json.dumps(meta).replace("<", "\\u003c"),
                              "application/json")]
    audit = snapshot.get("processing_audit") if {"qc", "images"} <= set(sections) else None
    if audit:
        script.append(_pattern_script("processingAudit", encode_json(audit)))
    for key, value in resources.items():
        if re.fullmatch(r"(?:wss|stream|path|tke|corr)Frame\d+|maskFrames", key):
            script.append(_pattern_script(key, value))
    return template + "".join(script) + "<script>\n" + _asset("review.js") + "\n</script></body></html>"
