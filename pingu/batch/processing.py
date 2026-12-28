from collections import Counter
from pathlib import Path
import copy
import os
import time
import traceback

import numpy as np
from pingu.batch.status import completion_status, output_exists
from pingu.gradient_config import active_spatial_gradient

from pingu.algorithms import collect_input_cases, resolve_input_case
from pingu.algorithms.data import inspect_h5_input_case
from pingu.core.models import StepId, Workspace
from pingu.core.pipeline import PipelineEngine
from pingu.core.preprocessing import supports_joint_model
from pingu.core.workflow import run_steps, stage_steps
from pingu.io.case_output import atomic_json_write, case_output_id, save_volume_h5
from pingu.io.planes import named_plane_metrics, resolve_reuse_plane_file, save_plane_positions
from pingu.quality import build_quality_report, save_quality_report
from pingu.quality.completeness import pwv_available
from pingu.rendering import (
    render_plane_rotation_video,
    render_pressure_gradient_video,
    render_relative_pressure_video,
    render_streamlines_video,
    render_tke_video,
    render_wss_video,
)
from pingu.reporting import load_metrics_from_output, print_metrics_summary, print_qc_summary
from pingu.rendering.jobs import video_jobs, video_outputs
from pingu.runtime.tasks import TaskCancelled


def case_status(summary):
    if (summary.get("video_errors") or summary.get("export_errors") or summary.get("analysis_report_status") == "failed"
            or summary.get("output_status") in {"incomplete", "partial"}):
        return "partial"
    return "ok"


def checkpoint_batch(results, output_dir, total_cases):
    output = Path(output_dir)
    atomic_json_write(output / "batch_report.json", results)
    html_error = None
    try:
        from pingu.reports.batch_html import save_batch_report_html
        save_batch_report_html(results, output / "batch_report.html")
    except Exception as exc:
        from pingu.runtime.tasks import TaskCancelled
        if isinstance(exc, TaskCancelled):
            raise
        html_error = f"{type(exc).__name__}: {exc}"
        print(f"[REPORT ERROR] Batch HTML export failed; JSON results preserved: {html_error}")
    counts = Counter(str(item.get("status", "error")) for item in results)
    completion = Counter(completion_status(row) for row in results)
    atomic_json_write(output / "batch_progress.json", {
        "schema": "pingu.batch_progress.v1",
        "total_cases": int(total_cases),
        "completed_cases": len(results),
        "remaining_cases": max(0, int(total_cases) - len(results)),
        "status_counts": dict(counts),
        "completeness_counts": {key: completion[key] for key in ("complete", "missing", "failed")},
        "all_requests_complete": (not html_error and len(results) == int(total_cases)
                                  and counts.get("ok", 0) == completion["complete"] == len(results)),
        "source_of_truth": "batch_report.json",
        "batch_html_status": "failed" if html_error else "complete",
        "batch_html_error": html_error,
    })


def record_batch_result(results, result, output_dir, total_cases):
    pending = [*results, result]
    checkpoint_batch(pending, output_dir, total_cases)
    results.append(result)


DERIVED_METRIC_KEYS = ("pwv", "wss", "tke", "pg", "vortex", "dissipation")
VIDEO_KEYS = ("plane", "wss", "tke", "pg", "streamlines")


def _normalize_requested_items(items, valid_items, *, default=()):
    valid = tuple(str(item) for item in valid_items)
    valid_set = set(valid)
    if items is None:
        return tuple(str(item) for item in default)
    if isinstance(items, str):
        raw_items = [part.strip() for part in items.split(",")]
    else:
        raw_items = []
        for item in list(items):
            raw_items.extend(str(item).split(","))
    normalized = []
    seen = set()
    for item in raw_items:
        token = str(item).strip().lower()
        if not token:
            continue
        if token not in valid_set:
            raise ValueError(f"unsupported item: {item}; valid options: {', '.join(valid)}")
        if token in seen:
            continue
        normalized.append(token)
        seen.add(token)
    return tuple(normalized)


def _requested_metric_flags(requested_metrics, *, skip_derived=False, skip_wss=False, skip_tke=False, skip_pressure_gradient=False):
    selected = set(_normalize_requested_items(requested_metrics, DERIVED_METRIC_KEYS, default=()))
    if skip_derived:
        selected.difference_update({"wss", "tke", "pg", "vortex", "dissipation"})
    if skip_wss:
        selected.discard("wss")
    if skip_tke:
        selected.discard("tke")
    if skip_pressure_gradient:
        selected.discard("pg")
    return {
        "pwv": "pwv" in selected,
        "wss": "wss" in selected,
        "tke": "tke" in selected,
        "pg": "pg" in selected,
        "vortex": "vortex" in selected,
        "dissipation": "dissipation" in selected,
    }


def _requested_video_flags(requested_videos):
    selected = set(_normalize_requested_items(requested_videos, VIDEO_KEYS, default=()))
    return {
        "plane": "plane" in selected,
        "wss": "wss" in selected,
        "tke": "tke" in selected,
        "pg": "pg" in selected,
        "streamlines": "streamlines" in selected,
    }


def _record_timing(mapping, name, elapsed):
    mapping[str(name)] = float(elapsed)


def _timing_payload(mapping):
    return {str(name): float(seconds) for name, seconds in mapping.items()}


def _dissipation_summary(derived):
    energy = derived.dissipation_cycle_energy_mj
    power = derived.dissipation_power_mw
    return {
        "cycle_energy_mj": float(energy) if energy is not None and np.isfinite(energy) else None,
        "power_mw": None if power is None else [float(x) if np.isfinite(x) else None for x in power],
        "support_fraction": None if power is None else derived.dissipation_support_fraction.tolist(),
        "direct_fraction": None if derived.dissipation_direct_fraction is None else derived.dissipation_direct_fraction.tolist(),
    }


def _format_timing_parts(parts):
    return " ".join(f"{name}={seconds:.2f}s" for name, seconds in parts if seconds is not None)


def _case_config(ws, parameters, run):
    def serializable(value):
        if isinstance(value, os.PathLike):
            return os.fspath(value)
        if isinstance(value, dict):
            return {str(key): serializable(v) for key, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [serializable(v) for v in value]
        if isinstance(value, (np.ndarray, np.generic)):
            return serializable(value.tolist())
        if isinstance(value, float) and not np.isfinite(value):
            return None
        return value

    settings = {
        name: getattr(ws, name + "_params").to_dict()
        for name in ("loader", "phase_unwrap", "noise_removal", "measurement_noise", "preprocess",
                     "skeleton", "label", "plane_gen", "derived", "pwv", "streamline")
    }
    seg = ws.segmentation
    settings["segmentation"] = {key: getattr(seg, key) for key in (
        "mode", "input_source", "import_path", "auto_device", "joint_inference_engine",
        "joint_input_buffer", "force_recompute_auto_cache", "write_auto_cache",
        "transient_island_mode", "transient_island_max_volume_mm3", "cleanup_4d_components",
        "cleanup_4d_mode", "cleanup_4d_min_volume_mm3", "surface_grid_3d")}
    return serializable({"schema": "pingu.case_config.v1", "parameters": parameters or {},
                        "resolved": settings, "run": run})


def _export_phase_unwrap(ws, out_dir):
    result = ws.phase_unwrap_result
    if not result:
        return {}, ""
    target = result.get("target", "selected")
    summary = {key: result.get(key) for key in ("method", "mask_source", "device", "elapsed_sec")}
    summary.update(target=target, diagnostic_scope=result.get("diagnostic_scope", "latest_masked_run"),
                   statistics=result.get("statistics", {}), skipped=bool(result.get("skipped")),
                   reason=result.get("reason", ""), error=result.get("error", ""))
    if "velocity_revision" in result:
        summary["velocity_revision"] = result["velocity_revision"]
    if "encodings" in result:
        summary["encodings"] = result["encodings"]
    if "flow_unwrapped" not in result or not result.get("active", True) or not ws.phase_unwrap_params.write_output:
        return summary, ""

    payload = {"target": target}
    for side in (("lv", "hv") if target == "both" else (target,)):
        prefix = side + "_" if target == "both" else ""
        suffix = "_lv" if target == "both" and side == "lv" else ""
        for key, dtype in (("phase_wrapped", np.float32), ("phase_unwrapped", np.float32),
                           ("flow_unwrapped", np.float32), ("venc_cm_s", np.float32),
                           ("wrap_count", np.int16), ("wrap_mask", np.uint8), ("mask_used", np.uint8)):
            payload[prefix + key] = np.asarray(result[key + suffix], dtype=dtype)
    path = save_volume_h5(Path(out_dir) / "phase_unwrap.h5", payload, workspace=ws)
    return summary, path


def _make_cli_autoseg_progress_handler():
    state = {"last_key": None}

    def _handler(payload):
        if not isinstance(payload, dict):
            message = str(payload or "").strip()
            if message:
                print(f"  [autoseg] {message}")
            return
        stage = str(payload.get("stage", "") or "")
        message = str(payload.get("message", "") or stage or "auto segmentation")
        fallback_reason = str(payload.get("fallback_reason", "") or "").strip()
        if fallback_reason:
            message = f"{message} ({fallback_reason[-400:]})"
        elapsed_sec = payload.get("elapsed_sec")
        if elapsed_sec is not None:
            message = f"{message} | elapsed={float(elapsed_sec):.2f}s"
        key = (stage, payload.get("current"), payload.get("detail_current"), message)
        if key == state["last_key"]:
            return
        state["last_key"] = key
        print(f"  [autoseg] {message}")

    return _handler


def process_single(
    input_source,
    out_dir,
    workspace=None,
    skip_derived=False,
    skip_wss=False,
    skip_tke=False,
    skip_pressure_gradient=False,
    skip_plane_metrics=False,
    use_multithread=False,
    reuse_planes_path="",
    plane_import_mode="world",
    export_planes_path="",
    autoseg=False,
    autoseg_device="auto",
    segmentation_only=False,
    phase_unwrap_enabled=False,
    phase_unwrap_method="none",
    phase_unwrap_mask="auto",
    phase_unwrap_device="auto",
    phase_unwrap_tfc=True,
    phase_unwrap_lap4d_ts=2.0,
    phase_unwrap_nprs_upsampling_factor=2,
    phase_unwrap_nprs_pi_unwrap=True,
    phase_unwrap_nprs_auto_crop=True,
    requested_metrics=None,
    requested_videos=None,
    fps=24,
    plane_rotation_frames=180,
    rotate_dynamic_video=False,
    dynamic_rotation_frames=180,
    dynamic_rotation_elevation_deg=None,
    make_plane_video=False,
    make_wss_video=False,
    make_pressure_gradient_video=False,
    make_streamlines_video=False,
    make_tke_video=False,
    camera_view="iso",
    camera_distance_scale=1.0,
    add_plane_idx=True,
    add_path_idx=False,
    plane_video_cfg=None,
    window_size=None,
    wss_clim=None,
    wss_show_scalar_bar=True,
    wss_bar_cfg=None,
    tke_clim=None,
    tke_show_scalar_bar=True,
    tke_bar_cfg=None,
    pressure_gradient_clim=None,
    pressure_gradient_show_scalar_bar=True,
    pressure_gradient_bar_cfg=None,
    relative_pressure_clim=None,
    relative_pressure_show_scalar_bar=True,
    relative_pressure_bar_cfg=None,
    streamline_clim=None,
    streamline_show_scalar_bar=True,
    streamline_bar_cfg=None,
    dynamic_time_repeat=1,
    shared_colorbar_show=True,
    shared_colorbar_bar_cfg=None,
    phase_unwrap_backend_params=None,
    correction_all=False,
    noise_removal=True,
    noise_removal_method="magnitude_local_velocity",
    noise_magnitude_fraction=0.025,
    noise_velocity_std_max=0.80,
    noise_local_magnitude_ratio=0.75,
    noise_local_sigma_mm=2.0,
    noise_velocity_gate_enabled=True,
    noise_velocity_percentile=90.0,
    noise_velocity_threshold=0.1,
    generate_pcmra=False,
    render_background_color=None,
    manual_planes=(),
    manual_plane_coordinates="local",
    plane_metric_worker_limit=None,
    joint_inference_engine=None,
    joint_input_buffer=None,
    on_complete=None,
    dual_venc_method=None,
    dual_venc_temporal_difference=None,
    case_parameters=None,
):
    if len(manual_planes) and segmentation_only:
        raise ValueError("Explicit plane placement requires running beyond segmentation.")
    loader = getattr(workspace, "loader_params", None)
    case = resolve_input_case(input_source, getattr(loader, "dicom_backend", "dicom2h5"), getattr(loader, "dicom_h5_dir", ""))
    input_label = case.display_name or case.input_path

    metric_flags = _requested_metric_flags(
        requested_metrics,
        skip_derived=skip_derived,
        skip_wss=skip_wss,
        skip_tke=skip_tke,
        skip_pressure_gradient=skip_pressure_gradient,
    )
    video_flags = _requested_video_flags(requested_videos)
    if requested_videos is None:
        video_flags = {
            "plane": bool(make_plane_video),
            "wss": bool(make_wss_video),
            "tke": bool(make_tke_video),
            "pg": bool(make_pressure_gradient_video),
            "streamlines": bool(make_streamlines_video),
        }

    if segmentation_only:
        metric_flags = {}
        video_flags = {}
    elif skip_plane_metrics:
        metric_flags["pwv"] = False

    print(f"\n{'=' * 60}")
    print(f"Processing: {input_label}")
    print(f"Output dir: {out_dir}")
    print(f"With metrics: {', '.join(name for name, enabled in metric_flags.items() if enabled) or 'plane-only'}")
    print(f"With videos: {', '.join(name for name, enabled in video_flags.items() if enabled) or 'none'}")
    print(f"{'=' * 60}")

    os.makedirs(out_dir, exist_ok=True)
    ws = copy.deepcopy(workspace) if workspace is not None else Workspace()
    from pingu.config import BACKGROUND_COLOR
    ws.render_settings.update({
        "render_background_color": render_background_color or ws.render_settings.get("render_background_color", BACKGROUND_COLOR),
        "shared_colorbar_show": bool(shared_colorbar_show),
        "wss_clim": wss_clim, "tke_clim": tke_clim,
        "pressure_gradient_clim": pressure_gradient_clim,
        "relative_pressure_clim": relative_pressure_clim, "streamline_clim": streamline_clim,
    })
    if shared_colorbar_bar_cfg is not None:
        ws.render_settings["shared_colorbar_bar_cfg"] = dict(shared_colorbar_bar_cfg)
    ws.paths.segmask_path = case.input_path
    ws.paths.flow_path = case.input_path
    ws.paths.output_dir = out_dir
    ws.derived_params.use_multithread = use_multithread
    if plane_metric_worker_limit is not None:
        ws.derived_params.plane_metric_worker_limit = max(0, int(plane_metric_worker_limit))
    ws.phase_unwrap_params.enabled = bool(phase_unwrap_enabled)
    ws.phase_unwrap_params.method = str(phase_unwrap_method or "none")
    ws.phase_unwrap_params.mask_source = str(phase_unwrap_mask or "auto")
    from pingu.case_types import NoiseRemovalConfig, normalize_dual_venc_settings
    from pingu.algorithms.phase import resolve_mask_source
    ws.noise_removal_params = NoiseRemovalConfig(enabled=noise_removal, method=noise_removal_method,
        magnitude_fraction=noise_magnitude_fraction, velocity_std_max=noise_velocity_std_max,
        local_magnitude_ratio=noise_local_magnitude_ratio,
        local_sigma_mm=noise_local_sigma_mm,
        velocity_gate_enabled=noise_velocity_gate_enabled,
        velocity_percentile=noise_velocity_percentile,
        velocity_threshold=noise_velocity_threshold)
    if correction_all and str(ws.phase_unwrap_params.method).lower() in {"", "none", "disabled"}:
        ws.phase_unwrap_params.method = "lap4D"
    ws.phase_unwrap_params.device = str(phase_unwrap_device or "auto")
    ws.phase_unwrap_params.tfc = bool(phase_unwrap_tfc)
    ws.phase_unwrap_params.lap4d_ts = float(phase_unwrap_lap4d_ts)
    ws.phase_unwrap_params.nprs_upsampling_factor = int(phase_unwrap_nprs_upsampling_factor)
    ws.phase_unwrap_params.nprs_pi_unwrap = bool(phase_unwrap_nprs_pi_unwrap)
    ws.phase_unwrap_params.nprs_auto_crop = bool(phase_unwrap_nprs_auto_crop)
    if phase_unwrap_backend_params:
        ws.phase_unwrap_params.backend_params = copy.deepcopy(phase_unwrap_backend_params)
    engine = PipelineEngine()
    logger = lambda msg: None

    stage_times = {}
    video_times = {}
    t_total_start = time.perf_counter()

    print("Loading data...")
    t_stage = time.perf_counter()
    correction_cfg = ws.loader_params.background_phase_correction
    correction_cfg.dual_venc_method, correction_cfg.dual_venc_temporal_difference = normalize_dual_venc_settings(
        correction_cfg.dual_venc_method if dual_venc_method is None else dual_venc_method,
        correction_cfg.dual_venc_temporal_difference if dual_venc_temporal_difference is None else dual_venc_temporal_difference,
    )
    ws.segmentation.auto_device = autoseg_device
    if joint_inference_engine is not None:
        ws.segmentation.joint_inference_engine = joint_inference_engine
    if joint_input_buffer is not None:
        ws.segmentation.joint_input_buffer = joint_input_buffer
    complex_input = case.metadata.get("has_complex_encodings")
    if complex_input is None and os.path.isfile(case.input_path):
        complex_input = inspect_h5_input_case(case)["has_complex_encodings"]
    fused_correction = not complex_input and (correction_all or correction_cfg.enabled)
    engine.load_data(ws, logger, input_source=case, apply_background_correction=fused_correction,
                     reuse_existing_corr=bool(complex_input and not correction_cfg.force_recompute),
                     prepare_joint_inputs=bool(complex_input))
    elapsed = time.perf_counter() - t_stage
    load_timing_key = "load_and_background_correction" if fused_correction else "load"
    _record_timing(stage_times, load_timing_key, elapsed)
    print(f"  -> {load_timing_key}={elapsed:.2f}s")

    timing_keys = {
        StepId.SEGMENT_AND_BGC: "segment_and_bgc", StepId.UNWRAP_PHASE: "phase_unwrap",
        StepId.RECONSTRUCT_DUAL_VENC: "dual_venc_reconstruction", StepId.REMOVE_NOISE: "noise_removal",
        StepId.GENERATE_PCMRA: "pcmra", StepId.GENERATE_SKELETON: "skeleton",
        StepId.GENERATE_GRAPH: "graph", StepId.GENERATE_PLANES: "planes",
        StepId.COMPUTE_PLANE_METRICS: "plane_metrics", StepId.COMPUTE_DERIVED_METRICS: "derived_compute",
        StepId.COMPUTE_PWV: "pwv",
    }
    autoseg_progress = _make_cli_autoseg_progress_handler()

    def progress(event):
        step = event["step"]
        if event["stage"] == "start":
            print(f"[{step.label}] Running...")
        elif event["stage"] == "done":
            elapsed = event["elapsed_sec"]
            _record_timing(stage_times, timing_keys[step], elapsed)
            print(f"  -> {event['result_message']} | time={elapsed:.2f}s")
        elif step == StepId.SEGMENT_AND_BGC:
            autoseg_progress(event)

    auto_seg_cache_bypassed = bool(getattr(ws.segmentation, "force_recompute_auto_cache", False) and ws.segmask_raw is None)
    segmentation_output = ""
    correction = stage_steps("correction", ws)
    joint = supports_joint_model(ws)
    if joint:
        run_steps(engine, ws, [StepId.SEGMENT_AND_BGC], progress=progress)
        segmentation_output = str(ws.get_active_segmentation_provenance().get("output_file", ""))
    elif ws.segmask_raw is None and autoseg:
        raise ValueError(
            "The v1 model requires a complex H5 acquisition. "
            "Provide an embedded or imported segmentation for magnitude/velocity and DICOM inputs."
        )
    unwrap = ws.phase_unwrap_params
    unwrap_enabled = str(unwrap.method).lower() not in {"", "none", "disabled"}
    if ws.uses_dual_venc_reconstruction() and str(unwrap.dv_target).lower() == "none":
        unwrap_enabled = False
    if (unwrap_enabled and ws.segmask_raw is None
            and resolve_mask_source(unwrap.method, unwrap.mask_source) == "segmask"):
        raise ValueError("Phase unwrapping requires a segmentation. Import one or select another mask source.")
    enabled = {
        StepId.UNWRAP_PHASE: unwrap_enabled,
        StepId.RECONSTRUCT_DUAL_VENC: True,
        StepId.REMOVE_NOISE: noise_removal,
        StepId.GENERATE_PCMRA: correction_all or generate_pcmra,
    }
    run_steps(engine, ws, [step for step in correction if enabled.get(step)], progress=progress)

    noise_removal_file = ""
    if ws.pcmra_render_mask is not None:
        noise_payload = dict(mask=ws.pcmra_render_mask, resolution=ws.resolution, origin=ws.origin)
        noise_removal_file = save_volume_h5(Path(out_dir) / "pcmra_noise_mask.h5", noise_payload, workspace=ws)

    pcmra_file = ""
    if ws.pcmra_array is not None:
        pcmra_payload = dict(pcmra=ws.pcmra_array, resolution=ws.resolution, origin=ws.origin)
        pcmra_file = save_volume_h5(Path(out_dir) / "pcmra.h5", pcmra_payload, workspace=ws)

    run_config = dict(segmentation_only=bool(segmentation_only), skip_plane_metrics=bool(skip_plane_metrics),
                      correction_all=bool(correction_all), generate_pcmra=bool(correction_all or generate_pcmra),
                      requested_metrics=metric_flags, requested_videos=video_flags,
                      source_group=ws.input_state.source_group,
                      dual_venc_mode=ws.input_state.metadata.get("dual_venc", {}).get("selected_mode", ""))
    context = {
        "segmentation_only": bool(segmentation_only),
        "request_planes": not segmentation_only,
        "request_paths": False,
        "request_reconstruction": bool(ws.uses_dual_venc_reconstruction()),
        "skip_plane_metrics": bool(skip_plane_metrics),
        "request_measurements": not (segmentation_only or skip_plane_metrics),
        "request_segmentation": bool(segmentation_only or autoseg or joint),
        "request_correction": bool(fused_correction or joint),
        "request_unwrap": bool(unwrap_enabled),
        "requested_metrics": dict(metric_flags), "requested_videos": dict(video_flags),
        "metric_output_status": {}, "video_skips": {}, "video_errors": {},
        "export_errors": {}, "missing_outputs": {},
        "encoding_qc": ws.input_state.metadata.get("encoding_qc"),
        "rr_measured": ws.input_state.metadata.get("rr_measured"),
    }
    if segmentation_only:
        total_time_sec = time.perf_counter() - t_total_start
        provenance = dict(ws.get_active_segmentation_provenance() or {})
        summary = _case_summary(
            ws, case, out_dir, run_context=context,
            config=_case_config(ws, case_parameters, run_config),
            stage_times=stage_times, total_time_sec=total_time_sec,
            noise_removal_file=noise_removal_file, pcmra_file=pcmra_file,
            auto_seg_cache_bypassed=auto_seg_cache_bypassed,
        )
        summary.update({
            "segmentation_only": True,
            "segmentation_source": str(ws.segmentation.active_source or ""),
            "segmentation_output": str(segmentation_output or ""),
            "segmentation_nifti": str(
                provenance.get("segmentation_nifti") or provenance.get("prediction_file") or ""
            ),
        })
        summary_path = os.path.join(out_dir, "summary.json")
        _finish_reports(ws, summary, out_dir, summary_path, t_total_start, total_time_sec)
        if on_complete is not None:
            on_complete(ws)
        print(f"\nSegmentation-only run complete ({summary['total_time_sec']:.2f}s). Summary saved: {summary_path}")
        return summary

    if reuse_planes_path:
        ws.plane_gen_params.import_mode = str(plane_import_mode or "world")
    else:
        plane_import_mode = ws.plane_gen_params.import_mode
    source_spec = "" if len(manual_planes) else str(reuse_planes_path or ws.plane_gen_params.positions_file or "")
    case_name = case.output_name or os.path.splitext(os.path.basename(case.input_path))[0]
    reuse_planes_path = resolve_reuse_plane_file(source_spec, case_name, case=case) if source_spec else ""
    ws.plane_gen_params.positions_file = reuse_planes_path

    context["request_paths"] = not (len(manual_planes) or reuse_planes_path) or bool(
        reuse_planes_path and plane_import_mode == "path_relative")
    context["request_segmentation"] |= context["request_paths"]
    options = {}
    if len(manual_planes):
        options[StepId.GENERATE_PLANES] = dict(manual_planes=manual_planes,
                                               manual_plane_coordinates=manual_plane_coordinates)
    run_steps(engine, ws, stage_steps("centerline", ws), options=options, progress=progress)

    plane_import_report = copy.deepcopy(ws.derived.plane_qc) if reuse_planes_path else {}
    ignored = int(plane_import_report.get("ignored_contour_count", 0))
    if ignored:
        print(f"  -> Coordinates only: ignored saved contours on {ignored} planes")
    for warning in list(plane_import_report.get("warnings", []) or []):
        print(f"  [WARN] {warning}")

    families = ["pressure" if key == "pg" else key for key, flag in metric_flags.items()
                if flag and key != "pwv"]
    advanced = bool(families and ws.segmask_raw is not None)
    requested = {StepId.COMPUTE_PLANE_METRICS: not skip_plane_metrics,
                 StepId.COMPUTE_DERIVED_METRICS: advanced}
    steps = [step for step in stage_steps("hemodynamics", ws) if requested[step]]
    if metric_flags["pwv"] and not skip_plane_metrics:
        steps.append(StepId.COMPUTE_PWV)
    if families and not advanced:
        print("Skipped advanced metrics (no segmentation)")
    options = {
        StepId.COMPUTE_DERIVED_METRICS: dict(selected_families=families, refresh_scene_objects=False,
                                            update_planes=False, save_pixelwise=True),
        StepId.COMPUTE_PLANE_METRICS: dict(generate_missing_planes=False,
                                          include_derived=bool(set(families) & {"wss", "pressure", "tke"})),
    }
    run_steps(engine, ws, steps, options=options, progress=progress)
    pixelwise_result = dict(ws.derived.pixelwise_export or {}) if advanced else {}
    pixel_path = ""
    if advanced:
        started = time.perf_counter()
        if pixelwise_result:
            pixel_path = save_volume_h5(Path(out_dir) / "derived_metrics_pixelwise.h5",
                                        pixelwise_result, workspace=ws)
            print(f"  -> Saved pixelwise: {pixel_path}")
        _record_timing(stage_times, "derived_export", time.perf_counter() - started)

    total_time_sec = time.perf_counter() - t_total_start
    timing_summary = _format_timing_parts([(name, seconds) for name, seconds in stage_times.items()])
    if timing_summary:
        print(f"  => Stage timing: {timing_summary}")
    print(f"  => Compute stages took {total_time_sec:.2f}s")

    plane_positions_path = save_plane_positions(ws, os.path.join(out_dir, "plane_positions.json"),
                                                source_path=case.input_path, source_case=case)
    print(f"Plane positions saved: {plane_positions_path}")
    exported_planes_path = plane_positions_path
    if export_planes_path:
        exported_planes_path = save_plane_positions(ws, export_planes_path, source_path=case.input_path, source_case=case)
        print(f"Plane coordinates exported: {exported_planes_path}")

    video_paths = {}
    video_errors = {}
    video_skips = {}

    def _run_video(name, renderer, kwargs, available):
        if not available:
            video_skips[name] = "upstream_data_unavailable"
            video_paths[name] = ""
            print(f"[WARN] {name} video skipped: upstream data unavailable")
            return
        try:
            t_video = time.perf_counter()
            video_paths[name] = renderer(ws, out_dir, **kwargs) or ""
            elapsed_local = time.perf_counter() - t_video
            _record_timing(video_times, name, elapsed_local)
            if video_paths[name] and not output_exists(video_paths[name]):
                video_paths[name] = ""
                video_skips[name] = "output_file_missing"
            elif video_paths[name]:
                print(f"{name.capitalize()} video saved: {video_paths[name]} | time={elapsed_local:.2f}s")
            else:
                video_errors[name] = "Renderer produced no output"
                print(f"[WARN] {name} video produced no output | time={elapsed_local:.2f}s")
        except TaskCancelled:
            raise
        except Exception as exc:
            video_errors[name] = f"{type(exc).__name__}: {exc}"
            _record_timing(video_times, name, time.perf_counter() - t_video)
            print(f"[WARN] {name.capitalize()} video failed")
            print(traceback.format_exc())
            video_paths[name] = ""

    if any(video_flags.values()):
        import sys

        renderers = sys.modules[__name__]
        config = dict(
            fps=fps, plane_rotation_frames=plane_rotation_frames, rotate_dynamic_video=rotate_dynamic_video,
            dynamic_rotation_frames=dynamic_rotation_frames, dynamic_rotation_elevation_deg=dynamic_rotation_elevation_deg,
            dynamic_time_repeat=dynamic_time_repeat, camera_view=camera_view, camera_distance_scale=camera_distance_scale,
            add_plane_idx=add_plane_idx, add_path_idx=add_path_idx, plane_video_cfg=plane_video_cfg, window_size=window_size,
            wss_clim=wss_clim, wss_show_scalar_bar=wss_show_scalar_bar, wss_bar_cfg=wss_bar_cfg,
            tke_clim=tke_clim, tke_show_scalar_bar=tke_show_scalar_bar, tke_bar_cfg=tke_bar_cfg,
            pressure_gradient_clim=pressure_gradient_clim, pressure_gradient_show_scalar_bar=pressure_gradient_show_scalar_bar,
            pressure_gradient_bar_cfg=pressure_gradient_bar_cfg, relative_pressure_clim=relative_pressure_clim,
            relative_pressure_show_scalar_bar=relative_pressure_show_scalar_bar, relative_pressure_bar_cfg=relative_pressure_bar_cfg,
            streamline_clim=streamline_clim, streamline_show_scalar_bar=streamline_show_scalar_bar, streamline_bar_cfg=streamline_bar_cfg,
        )
        jobs, _ = video_jobs(ws, config, renderers)
        by_name = {name: (available, renderer, kwargs) for name, available, renderer, kwargs in jobs}
        for request in ("plane", "streamlines", "wss", "tke", "pg"):
            if video_flags[request]:
                for name in video_outputs(request):
                    available, renderer, kwargs = by_name[name]
                    if name == "streamlines":
                        kwargs["capture_review"] = True
                    _run_video(name, renderer, kwargs, available or name == "plane")

    table_rows, raw_metrics, qc_data = (None, None, None)
    if not skip_plane_metrics:
        table_rows, raw_metrics, qc_data = load_metrics_from_output(out_dir)

    if table_rows:
        print("\n  === Plane Metrics Summary ===")
        print_metrics_summary(table_rows)

    if qc_data:
        print("\n  === Fork QC Summary ===")
        print_qc_summary(qc_data, ws.forks)

    if ws.derived.pwv_results:
        print("\n  === PWV Summary ===")
        for result in ws.derived.pwv_results:
            name = str(result.get("name", "pwv") or "pwv")
            status = str(result.get("status", "unknown") or "unknown")
            valid = int(result.get("valid_plane_count", 0) or 0)
            total = int(result.get("plane_count", 0) or 0)
            pwv = result.get("pwv_m_s")
            message = str(result.get("message", "") or "")
            line = f"  - {name}: status={status} valid_planes={valid}/{total}"
            if pwv is not None:
                line += f" pwv={float(pwv):.4g} m/s"
            if message:
                line += f" | {message}"
            print(line)

    pwv_plot_files = {}
    for result in list(ws.derived.pwv_results or []):
        plot_file = str(result.get("plot_file", "") or "")
        if plot_file:
            pwv_plot_files[str(result.get("name", "pwv") or "pwv")] = plot_file
    metric_output_status = {
        "wss": "complete" if ws.derived.wss_surfaces else "missing",
        "tke": "complete" if ws.derived.tke_array is not None else "unsupported",
        "pg": "complete" if ws.derived.relative_pressure_array is not None else "missing",
        "vortex": "complete" if ws.derived.vorticity_array is not None else "missing",
        "dissipation": ("complete" if ws.derived.dissipation_cycle_energy_mj is not None
                        and np.isfinite(ws.derived.dissipation_cycle_energy_mj) else "not_assessable"),
        "pwv": "complete" if ws.derived.pwv_results and all(map(pwv_available, ws.derived.pwv_results)) else "not_assessable",
    }
    context.update(metric_output_status=metric_output_status, video_skips=video_skips,
                   video_errors=video_errors, video_times_sec=_timing_payload(video_times))
    files = {"plane_positions.json": plane_positions_path}
    if export_planes_path:
        files["exported_planes"] = exported_planes_path
    if ws.planes:
        for key in ("planes.json", "planes.h5", "plane_qc.json"):
            files[key] = Path(out_dir) / key
        if not skip_plane_metrics and ws.derived.plane_metrics:
            files["plane_metrics.json"] = Path(out_dir) / "plane_metrics.json"
            files["plane_metrics_pixelwise.h5"] = ws.derived.plane_pixelwise_file
    if pixelwise_result:
        files["derived_metrics_pixelwise.h5"] = pixel_path
    if metric_flags.get("pwv"):
        for filename in (ws.derived.pwv_json_file, ws.derived.pwv_h5_file, *pwv_plot_files.values()):
            if filename:
                files[Path(filename).name] = filename
    _check_exports(context, files)
    summary = _case_summary(
        ws, case, out_dir, config=_case_config(ws, case_parameters, run_config), run_context=context,
        stage_times=stage_times, total_time_sec=total_time_sec,
        noise_removal_file=noise_removal_file, pcmra_file=pcmra_file,
        auto_seg_cache_bypassed=auto_seg_cache_bypassed,
    )
    summary.update({
        "segmentation_output": segmentation_output,
        "encoding_qc": ws.input_state.metadata.get("encoding_qc"),
        "rr_measured": ws.input_state.metadata.get("rr_measured"),
        "requested_metrics": dict(metric_flags),
        "requested_videos": dict(video_flags),
        "skip_plane_metrics": bool(skip_plane_metrics),
        "video_skips": dict(video_skips),
        "metric_output_status": metric_output_status,
        **({"viscous_dissipation": _dissipation_summary(ws.derived)}
           if metric_flags["dissipation"] else {}),
        "video_errors": video_errors,
        "video_times_sec": _timing_payload(video_times),
        "n_planes": len(ws.planes),
        "n_skeleton_pts": len(ws.skeleton_points) if ws.skeleton_points is not None else 0,
        "n_graph_nodes": len(ws.graph.points),
        "n_graph_edges": len(ws.graph.edges),
        "n_paths": len(ws.centerline_paths_smooth),
        "n_forks": len(ws.forks),
        "path_info": ws.path_info,
        "graph_hierarchy": ws.graph_hierarchy,
        "forks": ws.forks,
        "plane_metrics": named_plane_metrics(ws, ws.derived.plane_metrics),
        "plane_qc": ws.derived.plane_qc,
        "plane_generation": ws.plane_gen_params.to_dict(),
        "pwv_results": ws.derived.pwv_results,
        "pwv_file": ws.derived.pwv_file,
        "pwv_json_file": ws.derived.pwv_json_file,
        "pwv_h5_file": ws.derived.pwv_h5_file,
        "pwv_plot_files": pwv_plot_files,
        "plane_positions_file": plane_positions_path,
        "exported_planes_file": exported_planes_path,
        "reused_planes_file": reuse_planes_path,
        "plane_import_mode": str(plane_import_mode or "world"),
        "plane_import_report": plane_import_report,
        "videos": video_paths,
        "derived_pixelwise_file": pixel_path,
        "pixelwise_export": {k: list(np.asarray(v).shape) for k, v in pixelwise_result.items()} if pixelwise_result else {},
        "centerline_pressure_profiles": list(ws.derived.centerline_pressure_profiles or []),
        "pressure_spatial_gradient": active_spatial_gradient(ws.derived_params.spatial_gradient),
        "pressure_method": str(getattr(ws.derived_params, "pressure_method", "ppe") or "ppe"),
        "pressure_gradient_dt_s": ws.derived.pressure_gradient_dt_s,
        "pressure_gradient_temporal_scheme": str(ws.derived.pressure_gradient_temporal_scheme or ""),
        "plane_pixelwise_file": ws.derived.plane_pixelwise_file,
    })
    summary_path = os.path.join(out_dir, "summary.json")
    _finish_reports(ws, summary, out_dir, summary_path, t_total_start, total_time_sec)
    print(f"  => Total case including outputs took {summary['total_time_sec']:.2f}s")
    if on_complete is not None:
        on_complete(ws)
    print(f"\nSummary saved: {summary_path}")
    return summary


def _check_exports(context, files):
    for name, path in files.items():
        if not output_exists(path):
            context["missing_outputs"][name] = f"{name} was not written or is empty."


def _finish_reports(ws, summary, out_dir, summary_path, started, compute_time_sec):
    context = dict(summary["quality_report"]["run_context"])
    errors = context["export_errors"]
    missing = context["missing_outputs"]

    def rebuild():
        summary["quality_report"] = build_quality_report(ws, source_path=summary["input"], run_context=context)

    def publish_json():
        try:
            path = save_quality_report(ws, os.path.join(out_dir, "quality_report.json"),
                                       source_path=summary["input"], report=summary["quality_report"])
            if output_exists(path):
                summary["quality_report_file"] = path
                return
            missing["quality_report.json"] = "The QC data file is missing or empty."
        except TaskCancelled:
            raise
        except Exception as exc:
            errors["quality_report.json"] = f"{type(exc).__name__}: {exc}"
        summary["quality_report_file"] = ""
        rebuild()

    publish_json()
    _export_case_html_report(ws, summary, out_dir)
    if summary["analysis_report_status"] != "complete":
        if summary["analysis_report_status"] == "failed":
            errors["analysis_report.html"] = summary["analysis_report_error"] or "Report export failed."
        else:
            missing["analysis_report.html"] = "The case report is missing or empty."
        rebuild()
        if summary["quality_report_file"]:
            publish_json()
    summary["export_errors"] = dict(errors)
    summary["missing_outputs"] = dict(missing)
    _write_case_summary(summary, summary_path, started, compute_time_sec)


def _case_summary(ws, case, out_dir, *, config, run_context, stage_times, total_time_sec,
                  noise_removal_file, pcmra_file, auto_seg_cache_bypassed):
    phase_unwrap_summary, phase_unwrap_file = _export_phase_unwrap(ws, out_dir)
    config_file = atomic_json_write(Path(out_dir) / "config.json", config)
    files = {"config.json": config_file}
    if ws.pcmra_render_mask is not None:
        files["pcmra_noise_mask.h5"] = noise_removal_file
    if config["run"].get("generate_pcmra"):
        files["pcmra.h5"] = pcmra_file
    if phase_unwrap_file:
        files["phase_unwrap.h5"] = phase_unwrap_file
    for filename in (ws.input_state.metadata.get("bgc_output_file"),
                     ws.get_active_segmentation_provenance().get("output_file")):
        if filename:
            files[Path(filename).name] = filename
    _check_exports(run_context, files)
    run_context["stage_times_sec"] = _timing_payload(stage_times)
    quality_report = build_quality_report(ws, source_path=case.input_path, run_context=run_context)
    return {
        "config_file": config_file,
        "input": case.input_path,
        "source_case_id": case_output_id(case, "cli"),
        "input_kind": case.input_kind,
        "input_display_name": case.display_name,
        "output_dir": out_dir,
        "resolution": ws.resolution.tolist(),
        "origin": np.asarray(ws.origin, dtype=float).reshape(3).tolist(),
        "rr": ws.rr,
        "source_format": ws.input_state.source_format,
        "source_group": ws.input_state.source_group,
        "capabilities": ws.input_state.capabilities.to_dict(),
        "dual_venc": dict(ws.input_state.metadata.get("dual_venc", {})),
        "phase_unwrap": phase_unwrap_summary,
        "background_correction_output": ws.input_state.metadata.get("bgc_output_file", ""),
        "noise_removal": dict(ws.noise_removal_result),
        "noise_removal_file": noise_removal_file,
        "measurement_noise": dict(ws.measurement_noise_result),
        "pcmra_file": pcmra_file,
        "phase_unwrap_file": phase_unwrap_file,
        "total_time_sec": float(total_time_sec),
        "stage_times_sec": _timing_payload(stage_times),
        "quality_report_file": "",
        "quality_report": quality_report,
        "force_recompute_corr": bool(getattr(ws.loader_params.background_phase_correction, "force_recompute", False)),
        "force_recompute_seg": bool(getattr(ws.segmentation, "force_recompute_auto_cache", False)),
        "force_recompute_seg_cache_bypassed": bool(auto_seg_cache_bypassed),
        "ignore_embedded_segmentation": bool(
            getattr(ws.loader_params, "ignore_embedded_segmentation", False)
        ),
    }


def _export_case_html_report(workspace, summary, out_dir):
    from pingu.reports.case_export import write_case_report

    started = time.perf_counter()
    summary.update(analysis_report_file="", analysis_report_status="failed",
                   analysis_report_error="", analysis_report_snapshot_id="",
                   analysis_report_spatial_status="unavailable")
    try:
        result = write_case_report(workspace, out_dir, quality_report=summary["quality_report"],
                                   videos=summary.get("videos"))
        summary.update(analysis_report_file=result["file"], analysis_report_status=result["status"],
                       analysis_report_snapshot_id=result["snapshot_id"],
                       analysis_report_spatial_status=result["spatial_status"])
        if result["status"] == "complete" and not output_exists(result["file"]):
            summary.update(analysis_report_file="", analysis_report_status="missing")
        else:
            print(f"Analysis HTML saved: {result['file']}")
    except TaskCancelled:
        raise
    except Exception as exc:
        summary["analysis_report_error"] = f"{type(exc).__name__}: {exc}"
        print(f"[REPORT ERROR] {summary['analysis_report_error']}")
    finally:
        elapsed = time.perf_counter() - started
        summary["analysis_report_time_sec"] = elapsed
        summary.setdefault("stage_times_sec", {})["analysis_report"] = elapsed


def _video_status(summary, name):
    keys = video_outputs(name)
    errors = summary.get("video_errors") or {}
    videos = summary.get("videos") or {}
    if name in errors or any(key in errors for key in keys):
        return "failed"
    if all(videos.get(key) for key in keys):
        return "complete"
    if name == "tke" and summary.get("metric_output_status", {}).get("tke") == "unsupported":
        return "unsupported"
    return "missing"


def _refresh_output_status(summary):
    qc = summary.get("quality_report") or {}
    completeness = qc.get("completeness") or {}
    if completeness:
        summary["completeness"] = completeness
    required = ["quality_report", "analysis_report"]
    outputs = {"quality_report": "complete" if summary.get("quality_report_file") else "missing",
               "analysis_report": summary.get("analysis_report_status", "missing")}
    if summary.get("segmentation_only"):
        required.append("segmentation")
        existing = summary.get("segmentation_source") == "original" and summary.get("capabilities", {}).get("has_segmentation")
        available = summary.get("segmentation_output") or summary.get("segmentation_nifti") or existing
        if completeness and any(i["stage"] == "Segmentation" for i in completeness.get("issues", [])):
            available = False
        outputs["segmentation"] = "complete" if available else "missing"
    else:
        plane_metrics_skipped = bool(summary.get("skip_plane_metrics", False))
        if plane_metrics_skipped:
            outputs["plane_metrics"] = "skipped"
        else:
            required.append("plane_metrics")
            count = summary.get("n_planes", 0)
            complete = count > 0 and len(summary.get("plane_metrics", [])) == count
            if completeness:
                complete &= completeness.get("complete_planes") == completeness.get("planes_requested") == count
            outputs["plane_metrics"] = "complete" if complete else "missing"
        tke_unavailable = summary.get("metric_output_status", {}).get("tke") == "unsupported"
        for name, requested in summary.get("requested_metrics", {}).items():
            if requested:
                status = summary.get("metric_output_status", {}).get(name, "missing")
                if name == "pwv" and plane_metrics_skipped:
                    outputs[name] = "skipped"
                elif name == "tke" and tke_unavailable and not completeness:
                    outputs[name] = "unsupported"
                else:
                    required.append(name)
                    outputs[name] = status
        for name, requested in summary.get("requested_videos", {}).items():
            if requested:
                key = "video_" + name
                outputs[key] = _video_status(summary, name)
                if completeness or outputs[key] != "unsupported":
                    required.append(key)
    for key, status in (("missing_outputs", "missing"), ("export_errors", "failed")):
        for filename in summary.get(key, {}):
            name = {"quality_report.json": "quality_report", "analysis_report.html": "analysis_report",
                    "plane_metrics.json": "plane_metrics"}.get(filename, filename)
            outputs[name] = status
            if name not in required:
                required.append(name)
    summary["required_outputs"] = required
    summary["outputs"] = outputs
    if any(outputs[k] in {"missing", "failed"} for k in required):
        summary["output_status"] = "incomplete"
    elif any(outputs[k] in {"unsupported", "not_assessable"} for k in required):
        summary["output_status"] = "partial"
    elif completeness:
        summary["output_status"] = "complete" if completeness["status"] == "complete" else "incomplete"
    else:
        summary["output_status"] = "complete" if qc.get("overall_status") == "ready" else "needs_review"
    failed = (summary.get("video_errors") or summary.get("export_errors")
              or summary.get("analysis_report_status") == "failed"
              or completeness.get("status") == "failed")
    summary["execution_status"] = "failed" if failed else "completed"


def merge_video_export(summary, requested, videos, times, elapsed, *, workspace=None):
    for key in ("videos", "video_times_sec", "requested_videos"):
        if not isinstance(summary.get(key), dict):
            summary[key] = {}
    for name, flag in requested.items():
        summary["requested_videos"][name] = bool(flag or summary["requested_videos"].get(name))
    files = {str(k): str(v or "") for k, v in videos.items()}
    summary["videos"].update(files)
    summary["video_times_sec"].update({k: float(v) for k, v in times.items()})
    for name in files:
        for key in ("video_errors", "video_skips"):
            if isinstance(summary.get(key), dict):
                summary[key].pop(name, None)
        if not files[name]:
            summary.setdefault("video_skips", {})[name] = "upstream_data_unavailable"
    summary["gui_video_export"] = {
        "output_dir": summary["output_dir"], "requested_videos": dict(requested),
        "videos": files, "video_times_sec": dict(times), "total_time_sec": float(elapsed),
        "outputs": {"video_" + key: _video_status(summary, key) for key, flag in requested.items() if flag},
    }
    if workspace is not None and summary.get("quality_report"):
        previous = summary["quality_report"]
        context = dict(previous.get("run_context", {}))
        context.update(requested_videos=dict(summary["requested_videos"]),
                       video_errors=dict(summary.get("video_errors") or {}),
                       video_skips=dict(summary.get("video_skips") or {}),
                       video_times_sec=dict(summary["video_times_sec"]))
        summary["quality_report"] = build_quality_report(
            workspace, source_path=summary.get("input", ""), run_context=context)
    if "required_outputs" in summary and "outputs" in summary:
        _refresh_output_status(summary)


def _write_case_summary(summary, summary_path, started, compute_time_sec):
    _refresh_output_status(summary)
    summary["compute_time_sec"] = float(compute_time_sec)
    for _ in range(2):
        summary["total_time_sec"] = time.perf_counter() - started
        summary["output_time_sec"] = max(0.0, summary["total_time_sec"] - compute_time_sec)
        atomic_json_write(summary_path, summary)


def collect_input_items(inputs, dicom_backend="dicom2h5", dicom_h5_dir=""):
    return collect_input_cases(inputs, dicom_backend, dicom_h5_dir)


def build_base_workspace():
    ws = Workspace()
    ws.plane_gen_params.plane_mode = globals().get("PLANE_MODE", "by_label")
    ws.plane_gen_params.plane_count = globals().get("PLANE_COUNT", 3)
    ws.plane_gen_params.cross_section_distance = globals().get("CROSS_SECTION_DIST", 5.0)
    ws.plane_gen_params.start_distance = globals().get("START_DIST", 0.0)
    ws.plane_gen_params.end_distance = globals().get("END_DIST", 0.0)
    ws.plane_gen_params.anchor = globals().get("PLANE_ANCHOR", "center")
    ws.plane_gen_params.anchor_offset_mm = globals().get("PLANE_OFFSET_MM", 5.0)
    ws.plane_gen_params.direction = globals().get("PLANE_DIRECTION", "both")
    ws.plane_gen_params.spacing_mode = globals().get("PLANE_SPACING_MODE", "fraction")
    ws.plane_gen_params.spacing_ratio = globals().get("PLANE_SPACING_RATIO", 0.25)
    ws.plane_gen_params.segmentation_filter = globals().get("SEGMENTATION_FILTER", True)
    ws.plane_gen_params.fov_boundary_filter = globals().get("FOV_BOUNDARY_FILTER", True)
    ws.plane_gen_params.fov_boundary_max_fraction = globals().get("FOV_BOUNDARY_MAX_FRACTION", 0.25)
    if globals().get("USE_CENTER_PLANE", None) is False:
        ws.plane_gen_params.plane_mode = "distance"
    elif globals().get("USE_CENTER_PLANE", None) is True:
        ws.plane_gen_params.plane_mode = "count"
        ws.plane_gen_params.plane_count = 1
    ws.skeleton_params.remove_small_cc = globals().get("REMOVE_SMALL_CC", True)
    ws.skeleton_params.min_cc_volume_mm3 = globals().get("MIN_CC_VOLUME", 200.0)
    ws.skeleton_params.cc_filter_mode = globals().get("CC_FILTER_MODE", "absolute")
    ws.skeleton_params.cc_rel_min_ratio = globals().get("CC_REL_MIN_RATIO", 0.10)
    ws.streamline_params.max_steps = globals().get("MAX_STEPS", 200)
    ws.streamline_params.min_seeds = globals().get("MIN_SEEDS", 50)
    ws.streamline_params.seed_ratio = globals().get("SEED_RATIO", 0.1)
    ws.streamline_params.pathline_seed_ratio = globals().get("PATHLINE_SEED_RATIO", 0.2)
    ws.streamline_params.pathline_max_steps = globals().get("PATHLINE_MAX_STEPS", 200)
    ws.streamline_params.pathline_min_seeds = globals().get("PATHLINE_MIN_SEEDS", 50)
    seed_mode = str(globals().get("PATHLINE_SEED_MODE", "fixed") or "fixed").strip().lower()
    ws.streamline_params.pathline_seed_mode = "ratio" if seed_mode == "ratio" else "fixed"
    ws.streamline_params.pathline_max_seeds = max(1, int(globals().get("PATHLINE_MAX_SEEDS", 250)))
    ws.streamline_params.pathline_terminal_speed = globals().get("PATHLINE_TERMINAL_SPEED", 0.0)
    ws.streamline_params.pathline_rng_seed = globals().get("PATHLINE_RNG_SEED", 0)
    ws.streamline_params.pathline_tube_radius = globals().get("PATHLINE_TUBE_RADIUS", 0.25)
    ws.streamline_params.terminal_speed = globals().get("TERMINAL_SPEED", 0.01)
    ws.streamline_params.rng_seed = globals().get("RNG_SEED", 0)
    ws.streamline_params.tube_radius = globals().get("TUBE_RADIUS", 0.05)
    ws.streamline_params.pathline_color = globals().get("PATHLINE_COLOR", globals().get("PLANE_PATHLINE_COLOR", "deepskyblue"))
    color_mode = str(globals().get("PATHLINE_COLOR_MODE", "uniform") or "uniform").strip().lower()
    ws.streamline_params.pathline_color_mode = color_mode if color_mode in {"uniform", "per_plane", "random_per_plane", "per_group", "velocity", "age", "lifetime", "direction"} else "uniform"
    ws.streamline_params.pathline_temporal_cache_mb = max(0.0, float(globals().get("PATHLINE_TEMPORAL_CACHE_MB", 512.0)))
    return ws


def run_batch():
    settings = globals()
    inputs = settings.get("INPUT")
    if inputs is None:
        raise ValueError("INPUT is not defined.")
    output_dir = settings.get("OUTPUT_DIR", "./batch_output")
    reuse_planes = settings.get("REUSE_PLANES", "")
    default_bar = {
        "position_x": 0.75, "position_y": 0.2, "height": 0.22,
        "width": 0.05, "title_font_size": 40, "label_font_size": 32,
    }
    case_options = dict(
        dynamic_time_repeat=settings.get("DYNAMIC_TIME_REPEAT", 1),
        skip_derived=settings.get("SKIP_DERIVED", False),
        use_multithread=settings.get("USE_MULTITHREAD", True),
        requested_metrics=settings.get("WITH", settings.get("REQUESTED_METRICS", [])),
        requested_videos=settings.get("VIDEO", settings.get("REQUESTED_VIDEOS", [])),
        fps=settings.get("FPS", 12),
        plane_rotation_frames=settings.get("PLANE_ROTATION_FRAMES", 180),
        make_plane_video=settings.get("MAKE_PLANE_VIDEO", False),
        make_wss_video=settings.get("MAKE_WSS_VIDEO", False),
        make_pressure_gradient_video=settings.get("MAKE_PRESSURE_GRADIENT_VIDEO", False),
        make_streamlines_video=settings.get("MAKE_STREAMLINES_VIDEO", False),
        make_tke_video=settings.get("MAKE_TKE_VIDEO", False),
        camera_view=settings.get("CAMERA_VIEW", "posterior"),
        camera_distance_scale=settings.get("CAMERA_DISTANCE_SCALE", 1.5),
        skip_plane_metrics=settings.get("SKIP_PLANE_METRICS", False),
        rotate_dynamic_video=settings.get("ROTATE_DYNAMIC_VIDEO", False),
        dynamic_rotation_frames=settings.get("DYNAMIC_ROTATION_FRAMES", 180),
        dynamic_rotation_elevation_deg=settings.get("DYNAMIC_ROTATION_ELEVATION_DEG", None),
        add_plane_idx=settings.get("ADD_PLANE_IDX", True),
        add_path_idx=settings.get("ADD_PATH_IDX", False),
        plane_video_cfg=settings.get("PLANE_VIDEO_CFG", None),
        window_size=settings.get("WINDOW_SIZE", None),
        wss_clim=settings.get("WSS_CLIM", (0, 5)),
        wss_show_scalar_bar=settings.get("WSS_SHOW_SCALAR_BAR", True),
        wss_bar_cfg=settings.get("WSS_BAR_CFG", default_bar.copy()),
        tke_clim=settings.get("TKE_CLIM", (0, 2)),
        tke_show_scalar_bar=settings.get("TKE_SHOW_SCALAR_BAR", True),
        tke_bar_cfg=settings.get("TKE_BAR_CFG", default_bar.copy()),
        pressure_gradient_clim=settings.get("PRESSURE_GRADIENT_CLIM", None),
        pressure_gradient_show_scalar_bar=settings.get("PRESSURE_GRADIENT_SHOW_SCALAR_BAR", True),
        pressure_gradient_bar_cfg=settings.get("PRESSURE_GRADIENT_BAR_CFG", default_bar.copy()),
        streamline_clim=settings.get("STREAMLINE_CLIM", None),
        streamline_show_scalar_bar=settings.get("STREAMLINE_SHOW_SCALAR_BAR", True),
        streamline_bar_cfg=settings.get("STREAMLINE_BAR_CFG", default_bar.copy()),
    )

    input_cases = collect_input_items(inputs)
    base_ws = build_base_workspace() if input_cases else None

    def process(case, case_out, reuse_file, export_file):
        return process_single(case, case_out, workspace=base_ws, reuse_planes_path=reuse_file, **case_options)

    from pingu.batch.runner import run_batch_cases
    return run_batch_cases(input_cases, output_dir, process, reuse_planes=reuse_planes)
