import math

import numpy as np

from pingu.core.models import StepId
from pingu.core.plane_state import metric_validity, selected_metric, stale_metric_families
from pingu.core.preprocessing import missing_background_correction


def _finite(value):
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def valid_samples(metric, phase_count):
    if not metric or metric.get("validity") in {"stale", "missing"}:
        return [False] * phase_count
    flags = metric.get("sample_valid_t")
    area = metric.get("effective_area_mm2", metric.get("area_mm2"))
    flow = metric.get("flowrate_mL_s", metric.get("flowrate_signed_mL_s"))
    velocity = metric.get("meanv_cm_s_t", metric.get("meanv_signed_cm_s_t"))
    signed = [metric[key] for key in ("flowrate_signed_mL_s", "meanv_signed_cm_s_t") if key in metric]

    def present(values, t):
        return isinstance(values, (list, tuple, np.ndarray)) and getattr(values, "ndim", 1) == 1 and t < len(values)

    return [
        (flags is None or (present(flags, t) and _finite(flags[t]) and bool(flags[t] == 1)))
        and present(area, t) and _finite(area[t]) and float(area[t]) > 0
        and present(flow, t) and _finite(flow[t])
        and (velocity is None or (present(velocity, t) and _finite(velocity[t])))
        and all(present(v, t) and _finite(v[t]) for v in signed)
        for t in range(phase_count)
    ]


def export_metric(metric, phase_count):
    if not metric or not any(k in metric for k in ("sample_valid_t", "flowrate_mL_s", "flowrate_signed_mL_s")):
        return metric
    valid = valid_samples(metric, phase_count)
    if all(valid):
        return metric
    row = dict(metric, sample_valid_t=valid, sampling_status="partial" if any(valid) else "not_assessable")
    for field in ("flowrate_mL_s", "flowrate_forward_mL_s", "flowrate_reverse_mL_s", "flowrate_signed_mL_s",
                  "meanv_cm_s_t", "meanv_forward_cm_s_t", "meanv_reverse_cm_s_t", "meanv_signed_cm_s_t",
                  "peakv_cm_s_t", "peakv_forward_cm_s_t", "peakv_reverse_cm_s_t"):
        if field in row:
            series = row[field]
            row[field] = [series[t] if ok and series is not None and t < len(series) else None
                          for t, ok in enumerate(valid)]
    for field in ("netflow_mL_beat", "net_netflow_signed_mL_beat", "netflow_forward_mL_beat", "netflow_reverse_mL_beat",
                  "meanv_cm_s", "meanv_signed_cm_s", "meanv_forward_cm_s", "meanv_reverse_cm_s",
                  "peakv_cm_s", "peakv_forward_cm_s", "peakv_reverse_cm_s", "reflux_fraction",
                  "path_ic", "segmentation_label_ic"):
        if field in row:
            row[field] = None
    return row


def _plan_gaps(layout, placed):
    errors = {r.get("label_name", "global"): r for r in layout.get("errors", [])}
    gaps = []
    labels = layout.get("labels", [])
    for row in labels:
        label = row.get("label_name", "Vessel")
        if row.get("status") in {"not_configured", "disabled", "label_absent"} and label not in errors:
            continue
        want = int(row.get("requested_plane_count", 0))
        got = int(row.get("actual_plane_count", 0))
        error = errors.pop(label, None)
        if got < want or error:
            reason = (error or {}).get("reasons") or row.get("excluded_plane_counts") or {}
            message = ", ".join(str(key).replace("_", " ") for key in reason)
            gaps.append((label, max(0, want-got), message or "Requested location unavailable"))
    for label, error in errors.items():
        detail = ", ".join(str(key).replace("_", " ") for key in error.get("reasons", {}))
        gaps.append((label, max(0, error.get("requested", 0)-error.get("actual", 0)),
                     detail or error.get("message", "Placement unavailable")))
    if not labels and not gaps:
        for row in layout.get("paths", []):
            if row.get("path_status") == "not_selected":
                continue
            missing = int(row.get("dropped_plane_count", 0))
            if layout.get("plane_mode") == "count":
                missing = max(missing, int(row.get("requested_plane_count", 0))-int(row.get("actual_plane_count", 0)))
            if missing > 0:
                gaps.append((f"Path {row['path_index']}", missing, "No supported section at the planned position"))
        if layout.get("skipped_count"):
            gaps.append(("Imported planes", layout["skipped_count"], "Some positions could not be imported"))
    if layout.get("plane_mode") in ("by_label", "count", None) and not layout.get("paths"):
        short = int(layout.get("requested_plane_count", 0))-placed-sum(gap[1] for gap in gaps)
        if short > 0 and not labels:
            gaps.append(("Plane plan", short, "Requested locations unavailable"))
    return gaps


def _requested_families(ws, context):
    if context.get("segmentation_only"):
        return set()
    flags = context.get("requested_metrics")
    if flags is not None:
        requested = (k for k, v in flags.items() if v) if isinstance(flags, dict) else flags
        return {"pressure" if key == "pg" else key for key in requested}
    families = set()
    if ws.pipeline.is_done(StepId.COMPUTE_DERIVED_METRICS):
        families.update(ws.derived_params.selected_families)
    if ws.pipeline.is_done(StepId.COMPUTE_PWV) or ws.derived.pwv_results:
        families.add("pwv")
    return families


def pwv_available(result):
    return (result.get("status") == "ok" and result.get("validity", "current") == "current"
            and _finite(result.get("pwv_m_s")))


def _metric_gaps(ws, context, families):
    computed = context.get("metric_output_status") or {}
    d = ws.derived
    available = {
        "wss": d.wss_volume is not None and np.size(d.wss_volume) > 0,
        "pressure": d.pressure_gradient_array is not None and np.size(d.pressure_gradient_array) > 0,
        "vortex": d.q_criterion_array is not None and np.size(d.q_criterion_array) > 0,
        "tke": d.tke_array is not None or d.tke_volume is not None,
        "dissipation": _finite(d.dissipation_cycle_energy_mj),
    }
    stale = set(stale_metric_families(ws)) if families else set()
    for key in sorted(families):
        if key == "pwv":
            if not d.pwv_results:
                yield "PWV", "No pulse wave velocity result"
            for row in d.pwv_results:
                if row.get("validity") == "stale":
                    yield row.get("name") or "PWV", "Previous PWV result needs recalculation"
                elif not pwv_available(row):
                    yield row.get("name") or "PWV", row.get("message") or "PWV unavailable"
            continue
        state = computed.get("pg" if key == "pressure" else key)
        if key in stale:
            state = "stale"
        elif state is None:
            state = "complete" if available.get(key) else "unavailable"
        if state != "complete":
            yield {"pressure": "Pressure gradient", "vortex": "Vortex", "dissipation": "Dissipation"}.get(
                key, key.upper()), str(state).replace("_", " ")


def build_completeness(ws, context):
    issues = []
    flags = ws.pipeline
    errors = getattr(flags, "errors", {})
    metadata = ws.input_state.metadata
    derived = ws.derived
    phase_count = ws.time_count()
    request_metrics = context.get("request_measurements")
    if request_metrics is None:
        request_metrics = (flags.is_done(StepId.COMPUTE_PLANE_METRICS)
                           or any(derived.plane_metrics) or any(p.metrics for p in ws.planes))
    if context.get("segmentation_only") or context.get("skip_plane_metrics"):
        request_metrics = False
    request_planes = context.get("request_planes", bool(ws.planes) or flags.is_done(StepId.GENERATE_PLANES))
    request_planes = bool(request_metrics or (request_planes and not context.get("segmentation_only")))
    request_seg = context.get("request_segmentation", flags.is_done(StepId.SEGMENT_AND_BGC)
                              or flags.is_done(StepId.GENERATE_SKELETON) or bool(context.get("segmentation_only")))
    families = _requested_families(ws, context)
    plane_stage = "Centerline & Planes"

    def add(stage, title, summary, action, *, status="missing", **location):
        issues.append(dict(stage=stage, status=status, title=title, summary=summary, action=action, **location))

    labels = {step.value: step.label.replace("&&", "&") for step in StepId}
    for name, error in errors.items():
        action = "Retry this export." if name.startswith("export.") else "Resolve the error and rerun this step."
        add("Execution", error.get("label") or labels.get(name, name), error.get("message") or "Step failed.",
            action, status="failed", step=name)
    for key, prefix in (("video_errors", "Video"), ("export_errors", "Export"),
                        ("video_skips", "Video"), ("missing_outputs", "Output")):
        for name, reason in (context.get(key) or {}).items():
            add("Execution", f"{prefix} · {name}", str(reason).replace("_", " ") if key == "video_skips" else str(reason),
                "Check the source and destination, then export again.",
                status="failed" if key.endswith("_errors") else "missing", output=name)

    for field, values, sizes in (("Voxel spacing", ws.resolution, {3}), ("VENC", ws.venc, {1, 3}),
                                  ("RR interval", ws.rr, {1})):
        values = np.asarray(values, dtype=float)
        if values.size not in sizes or not np.all(np.isfinite(values) & (values > 0)):
            add("Input & QC", field, "A finite positive calibration is required.", "Check the input metadata.")
    flow_shape = np.shape(ws.flow_raw)
    if len(flow_shape) != 5 or min(flow_shape) <= 0 or flow_shape[-1] != 3:
        add("Input & QC", "Velocity data", "The three-component velocity field is missing or incomplete.",
            "Load a supported 4D Flow H5 or DICOM case.")
    elif ws.mag_raw is None or tuple(ws.mag_raw.shape[:4]) != flow_shape[:4]:
        add("Input & QC", "Magnitude data", "Magnitude and velocity grids or phases do not match.",
            "Check the magnitude image and its phase count.")

    no_mask = False
    if request_seg and StepId.SEGMENT_AND_BGC.value not in errors:
        seg = ws.segmask_raw if ws.segmask_raw is not None else ws.segmask_binary
        if seg is None or not np.any(seg):
            no_mask = True
            add("Segmentation", "Segmentation", "No foreground is available.", "Import or generate a vessel mask.")
    correction_requested = flags.is_done(StepId.BACKGROUND_CORRECTION) or flags.is_done(StepId.SEGMENT_AND_BGC)
    if (context.get("request_correction", correction_requested) and missing_background_correction(ws)
            and not {StepId.SEGMENT_AND_BGC.value, StepId.BACKGROUND_CORRECTION.value}.intersection(errors)):
        add("Preprocessing", "Background correction", "The requested correction was not applied.", "Run background correction.")
    if context.get("request_unwrap", flags.is_done(StepId.UNWRAP_PHASE) and (ws.phase_unwrap_result or {}).get("reason") != "disabled"):
        if not ws.phase_unwrap_result or ws.phase_unwrap_result.get("skipped"):
            add("Preprocessing", "Phase unwrapping", "No unwrapped result is available.", "Check phase data and mask support.")
    if ws.needs_dual_venc_reconstruction() and (request_planes or context.get("request_reconstruction")):
        add("Preprocessing", "Dual-VENC reconstruction", "The selected velocity field is unavailable.", "Reconstruct the velocity field.")
    layout = (derived.plane_qc or {}).get("plane_layout", derived.plane_qc or {})
    automatic = layout.get("plane_mode") not in {"manual", "imported", "restored"}
    needs_paths = context.get("request_paths", flags.is_done(StepId.GENERATE_GRAPH) and automatic)
    no_path = needs_paths and not (ws.centerline_paths_smooth or ws.centerline_paths)
    if no_path and not no_mask and StepId.GENERATE_GRAPH.value not in errors:
        add(plane_stage, "Centerlines", "No usable path was generated.", "Check the mask and build the centerlines again.")

    support = {"wss": ("wss_wall_valid_sample_count_t", "WSS"),
               "pressure": ("pressure_gradient_valid_cell_count_t", "Pressure gradient")}
    planes = []
    placed = len(ws.planes) if request_planes else 0
    expected = placed
    if request_planes:
        gaps = _plan_gaps(layout, placed)
        for vessel, n, reason in gaps:
            expected += n
            title = f"{vessel} · {n} missing" if n else f"{vessel} · Placement unavailable"
            add(plane_stage, title, reason, "Check the planned positions and available mask support.")
        if not (placed or gaps or no_path or no_mask) and StepId.GENERATE_PLANES.value not in errors:
            add(plane_stage, "Measurement planes", "No plane is available.", "Place or import the requested planes.")

        from pingu.io.planes import plane_names
        names = plane_names(ws)
        for i, p in enumerate(ws.planes):
            name = names[i][0]
            metric = selected_metric(ws, i, current_only=False)
            state = metric_validity(p, metric) if request_metrics else "current"
            location = dict(plane_index=i, plane_id=p.plane_id, plane=name)
            if (not np.isfinite(p.center).all() or not np.isfinite(p.normal).all()
                    or np.linalg.norm(p.normal) <= 1e-12):
                state = "missing"
                add(plane_stage, name, "Invalid center or plane normal.", "Adjust the plane geometry.", **location)
            elif request_metrics and state != "current":
                add("Hemodynamics", name, "Measurement is out of date." if state == "stale" else "No current measurement.",
                    "Run Basic metrics.", **location)
            valid = valid_samples(metric if state == "current" else None, phase_count) if request_metrics else []
            missing = [t+1 for t, ok in enumerate(valid) if not ok]
            net = (metric or {}).get("net_netflow_signed_mL_beat", (metric or {}).get("netflow_mL_beat"))
            if request_metrics and state == "current":
                if missing:
                    what = "Phase " + str(missing[0]) if len(missing) == 1 else f"{len(missing)} phases"
                    add("Hemodynamics", f"{name} · {what}", "Missing sample. Net volume is unavailable.",
                        "Check the contour and rerun Basic metrics.", phases=missing, **location)
                elif not _finite(net):
                    add("Hemodynamics", name, "Net volume is unavailable.", "Check timing and rerun Basic metrics.", **location)
                for key in sorted(families & support.keys()):
                    field, label = support[key]
                    counts = metric.get(field)
                    if counts is not None and not any(_finite(n) and n > 0 for n in counts):
                        add("Hemodynamics", f"{name} · {label}", "No supported samples on this plane.",
                            "Check the plane and metric support.", metric=key, **location)
            planes.append(dict(**location, validity=state, valid_phases=sum(valid), missing_phases=missing,
                               sample_valid_t=valid, net_volume_mL_beat=float(net) if valid and not missing and _finite(net) else None))

    for title, reason in _metric_gaps(ws, context, families):
        add("Hemodynamics", title, reason, "Check the required inputs and recalculate this metric.")
    complete_planes = sum(r["net_volume_mL_beat"] is not None for r in planes) if request_metrics else placed
    issues.sort(key=lambda item: item["status"] != "failed")
    return dict(status=issues[0]["status"] if issues else "complete", issues=issues,
                request_planes=request_planes, request_measurements=bool(request_metrics),
                request_segmentation=bool(request_seg), requested_metrics=sorted(families),
                planes_requested=expected, planes_placed=placed, phase_count=phase_count,
                complete_planes=complete_planes,
                valid_samples=sum(r["valid_phases"] for r in planes),
                expected_samples=phase_count*expected if request_metrics else 0,
                phase_numbering="1-based", planes=planes,
                rr_measured=metadata.get("rr_measured"), calibration_overrides=metadata.get("input_parameter_overrides", {}))

