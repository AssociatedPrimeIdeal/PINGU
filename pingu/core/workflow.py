import time

from pingu.runtime.tasks import check_cancelled, task_scope
from .models import StepId
from .preprocessing import missing_background_correction, supports_joint_model


STAGE_STEPS = {
    "centerline": (
        StepId.GENERATE_SKELETON,
        StepId.GENERATE_GRAPH,
        StepId.GENERATE_PLANES,
    ),
    "hemodynamics": (
        StepId.COMPUTE_PLANE_METRICS,
        StepId.COMPUTE_DERIVED_METRICS,
    ),
    "correction": (StepId.SEGMENT_AND_BGC, StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC, StepId.REMOVE_NOISE, StepId.GENERATE_PCMRA),
}


def stage_steps(stage_key, workspace=None):
    steps = list(STAGE_STEPS.get(str(stage_key), ()))
    if workspace is None or not workspace.uses_dual_venc_reconstruction():
        steps = [step for step in steps if step != StepId.RECONSTRUCT_DUAL_VENC]
    return steps


def _skip_reason(step, stage, ws, available):
    if not available.has_input:
        return "Load a case first"
    if stage != "correction" and available.needs_dual_venc_reconstruction:
        return "Run Prepare Case first"
    if stage == "centerline" and not available.has_segmentation:
        params = ws.plane_gen_params
        if step != StepId.GENERATE_PLANES or not params.positions_file:
            return "Import or generate a segmentation first"
        if params.import_mode == "path_relative" and not (ws.centerline_paths_smooth or ws.centerline_paths):
            return "Generate target centerlines first"
    if step == StepId.UNWRAP_PHASE:
        config = ws.phase_unwrap_params
        disabled = str(config.method or "").lower() in {"", "none", "disabled"}
        disabled |= ws.uses_dual_venc_reconstruction() and str(config.dv_target).lower() == "none"
        if disabled and not (ws.phase_unwrap_result or {}).get("active"):
            return "Unwrapping is off"
        if not available.has_wrapped_phase:
            return "Wrapped phase is unavailable"
    if step == StepId.COMPUTE_PLANE_METRICS and not ws.planes:
        return "Build, add, or import measurement planes first"
    if step == StepId.COMPUTE_DERIVED_METRICS:
        selected = set(ws.derived_params.selected_families)
        if not selected:
            return "No advanced metric families selected"
        if not available.has_segmentation:
            return "Import or generate a segmentation first"
        if selected == {"tke"} and not available.has_tke:
            return "TKE is unavailable for this input"
    return ""


def stage_plan(stage, ws, *, rerun=False):
    available = ws.availability
    applicable = stage_steps(stage, ws)
    pending_upstream = False
    errors = getattr(ws.pipeline, "errors", {})
    plan = []
    for step in STAGE_STEPS.get(stage, ()):
        reason = _skip_reason(step, stage, ws, available)
        if not reason and step not in applicable:
            reason = "DV input only"
        if reason:
            plan.append((step, "Skip", reason))
            continue
        if step == StepId.SEGMENT_AND_BGC:
            missing_correction = missing_background_correction(ws)
            missing_segmentation = not available.has_segmentation
            if missing_segmentation and supports_joint_model(ws):
                reason = ("Generate segmentation and background correction" if missing_correction
                          else "Generate segmentation; reuse background correction")
                plan.append((step, "Run", reason))
                pending_upstream = missing_correction
            elif missing_correction:
                reason = ("Apply background correction; import a segmentation" if missing_segmentation
                          else "Apply background correction; reuse segmentation")
                plan.append((step, "Run", reason))
                pending_upstream = True
            elif not missing_segmentation:
                plan.append((step, "Reuse", "Segmentation and correction are available"))
            else:
                plan.append((step, "Skip", "Correction is available; import a segmentation"))
            continue
        if rerun or pending_upstream or not ws.pipeline.is_done(step) or step.value in errors:
            plan.append((step, "Run", ""))
            pending_upstream = stage in {"correction", "centerline"}
        else:
            plan.append((step, "Reuse", "Result is current"))
    return plan


def execution_order(steps):
    ordered = list(steps)
    for i in range(len(ordered) - 1):
        if ordered[i:i+2] == [StepId.COMPUTE_PLANE_METRICS, StepId.COMPUTE_DERIVED_METRICS]:
            ordered[i], ordered[i+1] = ordered[i+1], ordered[i]
    return ordered


def run_steps(engine, workspace, steps, *, options=None, progress=None, isolate=False,
              completed=None, log=None):
    steps = execution_order(steps)
    total = len(steps)
    results = []
    emit = progress if progress is not None else lambda data: None
    logger = log if log is not None else lambda message: None
    for index, step in enumerate(steps):
        check_cancelled()
        emit(dict(stage="start", current=index, total=total, step=step, message=f"Running {step.label}..."))
        started = time.perf_counter()

        def detail(payload):
            check_cancelled()
            data = dict(payload) if isinstance(payload, dict) else {"message": str(payload or "")}
            if data.get("stage") in {None, "start", "done"}:
                data["stage"] = "detail"
            data.setdefault("detail_current", data.get("current", 0))
            data.setdefault("detail_total", data.get("total", 0))
            data.update(step=step, current=index, total=total)
            emit(data)

        candidate = workspace.copy_for_task() if isolate else workspace
        kwargs = dict((options or {}).get(step, {}))
        if step == StepId.BACKGROUND_CORRECTION:
            kwargs.setdefault("force_recompute_corr", True)
        if (step == StepId.COMPUTE_DERIVED_METRICS and index + 1 < total
                and steps[index + 1] == StepId.COMPUTE_PLANE_METRICS):
            kwargs["update_planes"] = False
        selected = candidate.derived_params.selected_families
        try:
            if "selected_families" in kwargs:
                candidate.derived_params.selected_families = kwargs.pop("selected_families")
            callback = detail if progress is not None else None
            with task_scope(progress=callback):
                result = engine.run_step(candidate, step, logger, progress_callback=callback, **kwargs)
        finally:
            candidate.derived_params.selected_families = selected
        check_cancelled()
        if not result.success:
            raise RuntimeError(f"{step.label}: {result.message}")
        if isolate:
            workspace.__dict__.update(vars(candidate))
        elapsed = time.perf_counter() - started
        results.append((step, result, elapsed))
        if completed is not None:
            completed.append(step)
        emit(dict(stage="done", current=index + 1, total=total, step=step,
                  message=f"{step.label} completed", elapsed_sec=elapsed, result_message=str(result.message)))
    return results
