import copy
import os

import numpy as np

from pingu.algorithms import segmentation_timestamp
from pingu.algorithms.metrics.dissipation import DISSIPATION_FIELDS
from pingu.case_types import InputCase
from .models import ObjectKind, StepId
from .preprocessing import joint_source_stamp, retain_joint_inputs


def load_case(ws, log, *, loader, input_source=None, progress_callback=None, reuse_existing_corr=False,
              apply_background_correction=False, parameter_overrides=None, prepare_joint_inputs=False):
    path = ws.paths.segmask_path or ws.paths.flow_path
    if input_source is None and not path:
        raise ValueError("data path is empty")
    load_target = path if input_source is None else input_source
    load_kwargs = {
        "correction_config": dict(ws.loader_params.background_phase_correction.to_dict(), enabled=bool(apply_background_correction)),
        "reuse_existing_corr": bool(reuse_existing_corr),
        "force_recompute_seg": bool(getattr(ws.segmentation, "force_recompute_auto_cache", False)),
        "ignore_embedded_segmentation": bool(
            getattr(ws.loader_params, "ignore_embedded_segmentation", False)
        ),
    }
    if apply_background_correction:
        load_kwargs["preserve_source_sigma"] = True
    if parameter_overrides:
        load_kwargs["parameter_overrides"] = copy.deepcopy(parameter_overrides)
    load_kwargs["dicom_backend"] = getattr(ws.loader_params, "dicom_backend", "dicom2h5")
    load_kwargs["dicom_h5_dir"] = getattr(ws.loader_params, "dicom_h5_dir", "")
    source_metadata = getattr(load_target, "metadata", {}) if not isinstance(load_target, (str, bytes, os.PathLike)) else {}
    if isinstance(source_metadata, dict) and source_metadata.get("dual_venc_mode"):
        load_kwargs["dual_venc_mode"] = str(source_metadata["dual_venc_mode"])
    joint_stamp = joint_source_stamp(load_target) if (ws._defer_preprocess_qc or prepare_joint_inputs) and not apply_background_correction else None
    if joint_stamp is not None:
        load_kwargs["include_joint_magnitude"] = "auto"
    if progress_callback is not None:
        load_kwargs["progress_callback"] = progress_callback
    try:
        data = loader(load_target, **load_kwargs)
    except TypeError as exc:
        if parameter_overrides or "unexpected keyword argument" not in str(exc):
            raise
        data = loader(load_target)
    converted_h5 = data.metadata.get("converted_h5")
    if converted_h5:
        load_target = InputCase(
            str(converted_h5), "h5", source_group=data.source_group,
            metadata=dict(data.metadata),
        )
        ws.paths.flow_path = ws.paths.segmask_path = str(converted_h5)
    if apply_background_correction:
        report = dict(data.metadata.get("background_phase_correction", {}) or {})
        parts = [report.get("dual_venc_low", {}), report.get("dual_venc_high", {})] if "dual_venc_low" in report else [report]
        if not all(part.get("applied", False) for part in parts):
            reason = "; ".join(str(part.get("skipped_reason", "not applied")) for part in parts)
            raise RuntimeError(f"Background correction not applied: {reason}")
    ws._loaded_input_source = copy.deepcopy(load_target)
    ws._loaded_input_kwargs = {key: value for key, value in load_kwargs.items() if key != "progress_callback"}
    ws.pcmra_render_mask = None
    ws.pcmra_render_weight = None
    ws._noise_render_signature = None
    ws.pcmra_array = None
    ws.noise_removal_result = {}
    ws.measurement_noise_mask = None
    ws.measurement_noise_result = {}
    ws._measurement_noise_signature = None
    for step in (StepId.SEGMENT_AND_BGC, StepId.BACKGROUND_CORRECTION, StepId.REMOVE_NOISE,
                 StepId.UNWRAP_PHASE, StepId.RECONSTRUCT_DUAL_VENC, StepId.GENERATE_PCMRA):
        ws.pipeline.completed.pop(step.value, None)
        ws.pipeline.skipped.pop(step.value, None)
    flow = np.asarray(data.flow, dtype=np.float32)
    mag = np.asarray(data.mag, dtype=np.float32)
    seg = None if data.segmentation is None else np.asarray(data.segmentation, dtype=np.int16)

    segmentation_settings = {
        name: getattr(ws.segmentation, name)
        for name in (
            "visible",
            "opacity",
            "active_label",
            "label_names",
            "label_colors",
            "editing_enabled",
            "tool",
            "brush_radius",
            "edit_all_timepoints",
            "mode",
            "input_source",
            "import_path",
            "force_recompute_auto_cache",
            "write_auto_cache",
            "auto_device",
            "joint_inference_engine",
            "joint_input_buffer",
            "transient_island_mode",
            "transient_island_max_volume_mm3",
            "cleanup_4d_components",
            "cleanup_4d_mode",
            "cleanup_4d_min_volume_mm3",
        )
        if hasattr(ws.segmentation, name)
    }
    ws.segmentation = ws.segmentation.__class__()
    for name, value in segmentation_settings.items():
        setattr(ws.segmentation, name, value)
    ws.segmask_raw = None
    if seg is not None:
        ws.set_segmentation_source(
            "original",
            seg,
            provenance={
                "source": "original",
                "source_format": str(data.source_format or ""),
                "source_group": data.source_group,
                "created_at": segmentation_timestamp(),
                "metadata": dict(data.metadata or {}),
            },
        )
        ws.activate_segmentation_source("original")
    ws.resolution = np.asarray(data.resolution, dtype=float).reshape(3)
    ws.origin = np.asarray(data.origin, dtype=float).reshape(3)
    ws.spatial_order = [str(x) for x in dict(data.metadata or {}).get("spatial_order_raw", ["LR", "AP", "FH"])]
    ws.venc_order = [str(x) for x in dict(data.metadata or {}).get("venc_order_raw", ["LR", "AP", "FH"])]
    ws.venc = np.asarray(data.venc, dtype=float).reshape(-1)
    ws.rr = float(data.rr)
    ws.current_t = 0
    ws.flow_raw = flow
    ws.flow_input = np.array(flow, copy=True)
    ws.flow_low = None if getattr(data, "flow_low", None) is None else np.asarray(data.flow_low, dtype=np.float32)
    ws.flow_high = None if getattr(data, "flow_high", None) is None else np.asarray(data.flow_high, dtype=np.float32)
    phase_loaded = getattr(data, "phase_wrapped", None)
    phase_reconstructed = False
    if phase_loaded is None and str(data.source_format or "").lower() != "legacy_h5_dual_venc":
        venc_arr = np.asarray(data.venc, dtype=np.float32).reshape(1, 1, 1, 1, -1)
        from pingu.algorithms.data.velocity import wrapped_phase_from_flow
        phase_loaded = wrapped_phase_from_flow(flow, venc_arr)
        phase_reconstructed = True
    ws.phase_wrapped = None if phase_loaded is None else np.asarray(phase_loaded, dtype=np.float32)
    ws.phase_wrapped_high = None if getattr(data, "phase_wrapped_high", None) is None else np.asarray(data.phase_wrapped_high, dtype=np.float32)
    ws.phase_unwrap_result = {}
    ws.mag_raw = mag
    ws.input_state.source_format = str(data.source_format or "")
    ws.input_state.source_group = data.source_group
    ws.input_state.metadata = dict(data.metadata or {})
    if phase_reconstructed:
        ws.input_state.metadata["phase_wrapped_reconstructed_from_velocity"] = True
    ws.input_state.capabilities = data.capabilities
    if ws.phase_wrapped is not None:
        ws.input_state.capabilities.has_wrapped_phase = True
        ws.input_state.capabilities.supports_phase_unwrap = True
    ws.source_sigma = None if data.sigma is None else np.asarray(data.sigma, dtype=np.float32)
    ws.correction_raw = None if getattr(data, "correction", None) is None else np.asarray(data.correction, dtype=np.float32)
    ws.correction_high_raw = None if getattr(data, "correction_high", None) is None else np.asarray(data.correction_high, dtype=np.float32)
    retain_joint_inputs(ws, data, joint_stamp)
    ws.source_tke_array = None if data.tke_array is None else np.asarray(data.tke_array, dtype=np.float32)
    ws.derived.tke_array = None
    ws.derived.tke_volume = None
    ws.derived.pressure_gradient_array = None
    ws.derived.pressure_gradient_magnitude = None
    ws.derived.pressure_gradient_peak = None
    ws.derived.pressure_gradient_dt_s = None
    ws.derived.pressure_gradient_temporal_scheme = ""
    ws.derived.pressure_gradient_support_mask = None
    ws.derived.pressure_gradient_display_clim = None
    ws.derived.relative_pressure_array = None
    ws.derived.relative_pressure_peak = None
    ws.derived.relative_pressure_display_clim = None
    ws.derived.centerline_pressure_profiles = []
    ws.derived.vorticity_array = None
    ws.derived.vorticity_magnitude = None
    ws.derived.vorticity_magnitude_peak = None
    ws.derived.q_criterion_array = None
    ws.derived.q_criterion_peak = None
    ws.derived.swirling_strength_array = None
    ws.derived.swirling_strength_peak = None
    ws.derived.vortex_support_mask = None
    for name in DISSIPATION_FIELDS:
        setattr(ws.derived, name, None)
    ws.derived.wss_surfaces = []
    ws.derived.wss_volume = None
    ws.derived.pixelwise_export = {}
    ws.derived.plane_pixelwise_file = ""
    ws.derived.pwv_results = []
    ws.derived.pwv_planes = []
    ws.derived.pwv_file = ""
    ws.derived.pwv_json_file = ""
    ws.derived.pwv_h5_file = ""
    ws.derived.artifact_signatures = {}
    ws.data_loaded = True
    if apply_background_correction:
        ws.loader_params.background_phase_correction.enabled = True
        ws.pipeline.mark_done(StepId.BACKGROUND_CORRECTION)
    ws._preprocess_signature = None

    for data_key in [
        "segmask_raw_surface", "segmask_pre_surface", "wss_surface_live", "tke_volume",
        "pressure_gradient_volume", "relative_pressure_volume", "vorticity_magnitude_volume",
        "q_criterion_volume", "swirling_strength_volume", "phase_wrap_mask", "phase_wrap_count",
        "pcmra_volume", "noise_region",
    ]:
        ws.remove_object_by_data_key(data_key)
    ws.remove_object_by_data_key("pwv_planes")
    if ws.segmask_raw is not None:
        ws.add_object(name="segmask_raw", kind=ObjectKind.SEGMENTATION,
                      data_key="segmask_raw_surface", visible=True, opacity=0.3,
                      scalars="label", cmap="tab10", dynamic=True,
                      show_scalar_bar=True, scalar_bar_title="Label")

    seg_desc = "none"
    if ws.segmask_raw is not None:
        seg_desc = f"{ws.segmask_raw.shape} labels={ws.unique_labels()}"
    msg = f"Loaded: segmask={seg_desc} rr={ws.rr}"
    msg += f" flow={ws.flow_raw.shape} mag={ws.mag_raw.shape}"
    msg += f" origin={ws.origin.tolist()}"
    msg += f" resolution={np.asarray(ws.resolution, dtype=float).reshape(-1)[:3].tolist()}"
    msg += f" venc={np.asarray(ws.venc, dtype=float).reshape(-1)[:3].tolist()}"
    msg += f" spatial_order={list(ws.spatial_order[:3])}"
    msg += f" venc_order={list(ws.venc_order[:3])}"
    corr_meta = ws.input_state.metadata.get("background_phase_correction", {})
    if isinstance(corr_meta, dict):
        if corr_meta.get("applied"):
            msg += " bpc=applied"
        elif corr_meta.get("enabled"):
            reason = str(corr_meta.get("skipped_reason", "") or "skipped")
            msg += f" bpc={reason}"
    if bool(ws.input_state.metadata.get("phase_wrapped_reconstructed_from_velocity", False)):
        msg += " wrapped_phase=reconstructed_from_velocity"
    msg += f" caps={ws.input_state.capabilities.to_dict()}"
    log(msg)
    return msg
