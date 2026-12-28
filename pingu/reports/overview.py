from html import escape


def _coverage(snapshot, model):
    quality = snapshot.get("quality") or {}
    recorded = quality.get("completeness")
    if recorded:
        return recorded

    planes = model["planes"]
    measured = any(p["validity"] in {"current", "partial", "stale"} for p in planes)
    expected = len(planes) * model["phaseCount"] if measured else 0
    valid = sum(sum(p["sampleValid"]) for p in planes)
    issues = [{"status": "failed", "title": check["title"], "summary": check["summary"]}
              for check in model["checks"] if check["ruleId"].startswith("execution.")]
    complete = sum(p["summary"]["cycleVolume"] is not None for p in planes)
    return {
        "status": "failed" if issues else "missing" if measured and complete < len(planes) else "complete" if measured else "unknown",
        "planes_placed": len(planes), "planes_requested": len(planes),
        "valid_samples": valid, "expected_samples": expected,
        "complete_planes": complete, "issues": issues,
    }


def case_overview(snapshot, model):
    coverage = _coverage(snapshot, model)
    planes = model["planes"]
    expected = coverage["expected_samples"]
    status = coverage["status"]
    issues = list(coverage.get("issues") or [])
    mentioned = {row.get("plane_index") for row in issues}
    if expected and status == "missing" and not issues:
        for p in planes:
            missing = [i+1 for i, valid in enumerate(p["sampleValid"]) if not valid]
            if not missing or p["index"] in mentioned:
                continue
            stale = p["validity"] == "stale"
            issues.append({"title": "Measurements need recalculation" if stale else "Missing samples",
                           "plane_index": p["index"], "phases": missing,
                           "action": "Check the contour and rerun Basic metrics."})
    by_index = {p["index"]: p for p in planes}
    alerts, target = [], None
    for issue in issues:
        p = by_index.get(issue.get("plane_index"))
        phases = [n for n in issue.get("phases") or [] if isinstance(n, int) and 1 <= n <= model["phaseCount"]]
        title = issue.get("title") or "Requested result unavailable"
        if p and p["name"] and p["name"] not in title:
            title = p["name"] + " · " + title
        detail = " ".join(str(issue[k]) for k in ("summary", "action") if issue.get(k))
        link = {}
        if p:
            link = {"plane": p["index"], "phase": phases[0]-1 if phases else 0}
            if not target or (phases and not target.get("phases")):
                target = {"index": p["index"], "phases": phases}
        elif issue.get("stage") == "Centerline & Planes" and snapshot.get("plane_rule_outcomes"):
            link = {"stage": "Plane Placement"}
        if len(phases) > 1:
            detail += " Missing phases " + ", ".join(map(str, phases)) + "."
        alerts.append({"title": title, "detail": detail, "link": link, "phases": phases})
    if not alerts and status in {"failed", "missing"}:
        alerts.append({"title": "Processing failed" if status == "failed" else "Requested results are missing",
                       "detail": "Inspect the processing details and rerun the affected steps.", "link": {}, "phases": []})
    label = {"complete": "Complete", "failed": "Failed", "missing": f"{len(alerts)} missing"}.get(status, "Scope unavailable")
    if expected:
        count = coverage["complete_planes"]
        caption = "complete planes" if count != coverage["planes_requested"] else "planes"
        counts = (f'<b>{count} / {coverage["planes_requested"]}</b> {caption} <span></span>'
                  f'<b>{coverage["valid_samples"]} / {expected}</b> valid samples')
    elif coverage["planes_requested"] or coverage["planes_placed"]:
        counts = f'<b>{coverage["planes_placed"]} / {coverage["planes_requested"]}</b> planes placed'
    else:
        counts = ""
    if coverage["planes_placed"] > len(planes):
        counts += f' <span></span> {len(planes)} planes shown'
    return {"status": status, "label": label, "counts": counts, "issues": alerts, "target": target,
            "requested": coverage.get("request_measurements", bool(expected)), "coverage": coverage}


def _wave(series, low, high):
    marks, path = [], []
    step = 146 / max(1, len(series) - 1)
    y = lambda value: 29 - 26 * (value-low) / (high-low)
    for i, value in enumerate(series):
        x = 2 + i * step
        if value is None:
            width = min(step, 12)
            marks.append(f'<rect x="{x-width/2:.2f}" width="{width:.2f}" height="32" fill="#e9a955" opacity=".75"/>')
            continue
        start = i == 0 or series[i-1] is None
        if start and (i+1 == len(series) or series[i+1] is None):
            marks.append(f'<circle cx="{x:.2f}" cy="{y(value):.2f}" r="1.8" fill="currentColor"/>')
        path.append(f'{"M" if start else "L"}{x:.2f} {y(value):.2f}')
    return ('<svg aria-hidden="true" viewBox="0 0 150 32" preserveAspectRatio="none">'
            f'<path d="M2 {y(0):.2f}H148" stroke="#d5e2ed"/>{"".join(marks)}'
            '<path class="qCursor" d="M0 1V31" stroke="#85adcd" stroke-dasharray="2 2" opacity="0"/>'
            f'<path d="{" ".join(path)}" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>')


def measurement_rows(planes, count, metrics, curves):
    values = [v for p in planes for v in p["series"][0] if v is not None]
    low = min([0, *values])
    high = max([0, *values])
    if high == low:
        high = 1
    rows = []
    for slot, p in enumerate(planes):
        q = p["series"][0]
        n = sum(v is not None for v in q)
        volume = p["summary"][0]
        wave = _wave(q, low, high) if curves else ""
        volume_text = f"{volume:.2f}" if metrics and volume is not None else "—"
        cl = "qrow gap" if n < count else "qrow"
        rows.append(f'<button class="{cl}" data-index="{slot}" type="button" aria-pressed="false">'
                    f'<span>{escape(p["name"])}</span><span>{n} / {count}</span>'
                    f'<span>{wave}</span><span>{volume_text}</span></button>')
    return "".join(rows)


def alert_markup(issues, can_inspect, show_rules):
    result = []
    jump = True
    for i, item in enumerate(issues):
        link = ""
        phases = item["phases"]
        if item["link"].get("stage") == "Plane Placement" and show_rules:
            link = f'<button class="action" data-issue="{i}">Inspect placement →</button>'
        elif can_inspect and "plane" in item["link"]:
            label = f"Inspect phase {phases[0]}" if phases else "Inspect plane"
            anchor = ' id="jumpGap"' if jump else ""
            link = f'<button class="action"{anchor} data-issue="{i}">{label} →</button>'
            jump = False
        result.append(f'<div class="qalert"><div><b>{escape(item["title"])}</b>{escape(item["detail"])}</div>{link}</div>')
    if len(result) > 3:
        return result[0]+f'<details class="more-issues"><summary>{len(result)-1} more items</summary>{"".join(result[1:])}</details>'
    return "".join(result)


def processing_facts(snapshot, model, summary, detailed):
    checks = {row["id"]: row.get("value") or {} for row in (snapshot.get("quality") or {}).get("checks", [])}
    facts = []
    phases = model["phaseCount"]
    acquisition = [f'{phases} cardiac phase{"s" if phases != 1 else ""}'] if phases else []
    rr = model["rrMs"]
    if rr and rr > 0:
        source = " (assumed)" if summary["coverage"].get("rr_measured") is False else ""
        acquisition.append(f"RR interval {rr:,.0f} ms{source}")
    spacing = snapshot.get("spacing_mm") or []
    if len(spacing) == 3 and all(isinstance(x, (float, int)) and x > 0 for x in spacing):
        size = f"{spacing[0]:g} mm isotropic" if len(set(spacing)) == 1 else " × ".join(f"{x:g}" for x in spacing)+" mm"
        acquisition.append(size+" voxels")
    if acquisition:
        facts.append(("Acquisition", " · ".join(acquisition)))
    if detailed:
        prep = []
        if checks.get("input.background_phase", {}).get("applied"):
            prep.append("Background phase correction applied")
        labels = checks.get("segmentation.availability", {}).get("labels")
        if labels is not None:
            prep.append(f"{len(labels)} segmentation labels")
        cv = checks.get("segmentation.temporal_stability", {}).get("volume_cv")
        if cv is not None:
            prep.append(f"Foreground volume CV {cv:.2%}")
        if prep:
            facts.append(("Preprocessing", " · ".join(prep)))
        topology = checks.get("centerline.topology", {})
        paths = ((snapshot.get("quality") or {}).get("graph_hierarchy") or {}).get("paths", [])
        graph = [f"{topology[key]} {name}" for key, name in (("components", "connected components"), ("cycle_rank", "cycles"))
                 if topology.get(key) is not None]
        if paths:
            graph.append(f"{len(paths)} paths")
        if graph:
            facts.append(("Centerlines", " · ".join(graph)))
        for key, value in checks.items():
            if key.startswith("centerline.flow_guard:") and value.get("C") is not None:
                why = "label coverage" if value.get("reason") == "preserve_positive_label_coverage" else "connectivity"
                facts.append(("Branch retention", f'A segment with Flow-C of {value["C"]:.3f} was retained to preserve {why}.'))
        placement = summary["coverage"]
        placed = []
        if placement["planes_requested"]:
            placed.append(f'{placement["planes_placed"]} of {placement["planes_requested"]} planned planes placed.')
        by_index = {p["index"]: p["name"] for p in model["planes"]}
        for e in checks.get("planes.placement_rules", {}).get("events", []):
            label = by_index.get(e.get("plane_index")) or e.get("label_name", "")
            requested, used = e.get("requested_anchor"), e.get("effective_anchor")
            if requested and used and requested != used:
                placed.append(f"{label} used {used.replace('_', ' ')} instead of {requested.replace('_', ' ')}.")
            elif e.get("explanation"):
                placed.append(f'{label} · {e["explanation"]}')
        if placed:
            facts.append(("Plane placement", " ".join(placed)))
        if summary["requested"]:
            facts.append(("Sampling", "One sample per plane and cardiac phase. A current sample needs positive effective area and finite flow and velocity."))
            minimum = checks.get("hemodynamics.flow_consistency", {}).get("minimum_ic")
            if minimum is not None:
                facts.append(("Flow consistency", f"Minimum recorded path or bifurcation consistency index {minimum:.3f}"))
    return "".join(f"<b>{escape(k)}</b><div>{escape(v)}</div>" for k, v in facts)

