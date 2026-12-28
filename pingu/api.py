from .config import BACKGROUND_COLOR
from .case_types import normalize_dicom_backend, normalize_dual_venc_settings
from .gradient_config import normalize_spatial_gradient
from pingu.core.plane_rules import load_plane_rules_file, normalize_label_plane_rules, SMOOTHING_DEFAULTS, smoothing_options
import copy
from dataclasses import asdict, dataclass, field, replace
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from .algorithms.data import inspect_h5_input_case
from pingu.algorithms.data import resolve_input_case
from pingu.io.case_output import case_directory_name, case_output_directory, case_output_id, with_case_venc_mode
from .case_types import InputCase
from .config import (
    DEFAULT_PRESSURE_GRADIENT_BAR_CFG,
    DEFAULT_SPECIAL_CONTACT_LABELS,
    DEFAULT_PLANE_VIDEO_CFG,
    DEFAULT_RELATIVE_PRESSURE_BAR_CFG,
    DEFAULT_SHARED_COLORBAR_CFG,
    DEFAULT_STREAMLINE_BAR_CFG,
    DEFAULT_TKE_BAR_CFG,
    DEFAULT_WSS_BAR_CFG,
    apply_config_bundle_to_workspace,
    bundle_to_pingu_kwargs,
    load_config_bundle,
)
from .core.models import Workspace, validate_graph_connectivity, validate_cycle_cleanup_parameters, validate_junction_cluster_parameters
from pingu.batch.processing import collect_input_items, process_single
from pingu.batch.runner import run_batch_cases


@dataclass
class PINGUConfig:
    inputs: Sequence[str] = field(default_factory=list)
    config_dir: Optional[str] = None
    output_dir: str = "./results"

    skip_derived: bool = False
    skip_wss: bool = False
    skip_tke: bool = False
    skip_pressure_gradient: bool = False
    skip_plane_metrics: bool = False
    use_multithread: bool = True
    reuse_planes: str = ""
    plane_import_mode: str = "world"
    export_planes: str = ""
    background_phase_correction: bool = False
    background_phase_method: str = "wrls_arto"
    background_phase_corr_fit_order: int = 3
    background_phase_threshold: float = 0.2
    background_phase_wrls_lambda: float = 5.0
    background_phase_wrls_magnitude_threshold: float = 0.10
    background_phase_wrls_mid_fov_fraction: float = 0.5
    background_phase_wrls_mid_slice_fraction: float = 0.65
    background_phase_wrls_arto_iterations: int = 4
    background_phase_wrls_tau: float = 3.0
    background_phase_wrls_delta: float = 2.0
    background_phase_wrls_central_probability: float = 0.5
    background_phase_wrls_fista_iterations: int = 5000
    background_phase_wrls_gmm_iterations: int = 1000
    dual_venc_ratio1: float = 0.0
    dual_venc_ratio2: float = 0.0
    force_recompute_corr: bool = False
    background_phase_write_cache: bool = True
    dicom_backend: str = "dicom2h5"
    dicom_h5_dir: str = ""
    ignore_embedded_segmentation: bool = False
    phase_unwrap_enabled: bool = False
    phase_unwrap_method: str = "none"
    phase_unwrap_mask: str = "auto"
    correction_all: bool = False
    generate_pcmra: bool = False
    noise_removal: bool = True
    noise_removal_method: str = "magnitude_local_velocity"
    noise_magnitude_fraction: float = 0.025
    noise_velocity_std_max: float = 0.80
    noise_local_magnitude_ratio: float = 0.75
    noise_local_sigma_mm: float = 2.0
    noise_velocity_gate_enabled: bool = True
    noise_velocity_percentile: float = 90.0
    noise_velocity_threshold: float = 0.1
    phase_unwrap_device: str = "auto"
    phase_unwrap_tfc: bool = True
    phase_unwrap_lap4d_ts: float = 2.0
    phase_unwrap_nprs_upsampling_factor: int = 2
    phase_unwrap_nprs_pi_unwrap: bool = True
    phase_unwrap_nprs_auto_crop: bool = True

    plane_mode: str = "by_label"
    plane_config: str = ""
    plane_label_rules: Optional[Dict[str, Any]] = None
    plane_count: int = 3
    cross_section_dist: float = 5.0
    start_dist: float = 5.0
    end_dist: float = 0.0
    plane_anchor: str = "center"
    plane_offset_mm: float = 5.0
    plane_direction: str = "both"
    plane_spacing_mode: str = "fraction"
    plane_spacing_ratio: float = 0.25
    segmentation_filter: bool = True
    fov_boundary_filter: bool = True
    fov_boundary_max_fraction: float = 0.25
    path_smoothing_method: str = "radius_adaptive"
    path_smoothing_radius_factor: float = 2.0
    path_smoothing_max_displacement_ratio: float = 0.15
    path_smoothing_sample_step_mm: float = 0.5
    path_smoothing_radius_sigma_mm: float = 3.0
    path_smoothing_backend: str = "auto"
    use_center_plane: Optional[bool] = None

    remove_small_cc: bool = True
    special_merge_radius_mm: float = 1.5
    special_contact_labels: Sequence[str] = field(default_factory=lambda: list(DEFAULT_SPECIAL_CONTACT_LABELS))
    min_cc_volume: float = 200.0
    cc_filter_mode: str = "absolute"
    cc_rel_min_ratio: float = 0.10
    min_edge_points: int = 10
    graph_connectivity: int = 26
    cycle_flow_threshold: float = 0.25
    cycle_preserve_connectivity: bool = True
    junction_cluster_enabled: bool = True
    junction_cluster_max_extent_voxels: float = 0.0
    junction_cluster_min_cycle_rank: int = 2

    seed_ratio: float = 0.1
    max_steps: int = 200
    min_seeds: int = 50
    pathline_seed_ratio: float = 0.2
    pathline_max_steps: int = 200
    pathline_min_seeds: int = 50
    pathline_seed_mode: str = "fixed"
    pathline_max_seeds: int = 250
    pathline_terminal_speed: float = 0.0
    pathline_rng_seed: int = 0
    pathline_tube_radius: float = 0.25
    terminal_speed: float = 0.01
    rng_seed: int = 0
    tube_radius: float = 0.05
    pathline_color: Optional[str] = None
    plane_pathline_color: Optional[str] = None
    pathline_color_mode: str = "uniform"
    pathline_temporal_cache_mb: float = 512.0
    pressure_method: str = "ppe"

    autoseg: bool = False
    autoseg_device: str = "auto"
    force_recompute_seg: bool = False
    write_segmentation_cache: bool = True
    segmentation_only: bool = False

    requested_metrics: Sequence[str] = field(default_factory=list)
    requested_videos: Sequence[str] = field(default_factory=list)

    fps: int = 12
    plane_rotation_frames: int = 180
    make_plane_video: bool = False
    make_wss_video: bool = False
    make_pressure_gradient_video: bool = False
    make_streamlines_video: bool = False
    make_tke_video: bool = False

    camera_view: str = "right"
    camera_distance_scale: float = 1.5
    rotate_dynamic_video: bool = True
    dynamic_rotation_frames: int = 180
    dynamic_rotation_elevation_deg: Optional[float] = 10.0
    dynamic_time_repeat: int = 3

    add_plane_idx: bool = True
    add_path_idx: bool = False
    plane_video_cfg: Dict[str, Any] = field(default_factory=lambda: copy.deepcopy(DEFAULT_PLANE_VIDEO_CFG))
    window_size: Tuple[int, int] = (1600, 1200)
    render_background_color: str = BACKGROUND_COLOR
    shared_colorbar_show: bool = True
    shared_colorbar_bar_cfg: Dict[str, Any] = field(default_factory=lambda: copy.deepcopy(DEFAULT_SHARED_COLORBAR_CFG["bar_cfg"]))

    wss_clim: Tuple[float, float] = (0.0, 10.0)
    wss_show_scalar_bar: bool = True
    wss_bar_cfg: Dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_WSS_BAR_CFG))
    tke_clim: Tuple[float, float] = (0.0, 100.0)
    tke_show_scalar_bar: bool = True
    tke_bar_cfg: Dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_TKE_BAR_CFG))
    pressure_gradient_clim: Optional[Tuple[float, float]] = None
    pressure_gradient_show_scalar_bar: bool = True
    pressure_gradient_bar_cfg: Dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_PRESSURE_GRADIENT_BAR_CFG))
    relative_pressure_clim: Optional[Tuple[float, float]] = None
    relative_pressure_show_scalar_bar: bool = True
    relative_pressure_bar_cfg: Dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_RELATIVE_PRESSURE_BAR_CFG))
    streamline_clim: Optional[Tuple[float, float]] = None
    streamline_show_scalar_bar: bool = True
    streamline_bar_cfg: Dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_STREAMLINE_BAR_CFG))
    phase_unwrap_backend_params: Dict[str, Any] = field(default_factory=dict)
    manual_planes: Sequence[Sequence[float]] = field(default_factory=tuple)
    manual_plane_coordinates: str = "local"

    dual_venc_mode: Optional[str] = None
    plane_metric_worker_limit: int = 0
    joint_inference_engine: str = "tensorrt-fp16"
    spatial_gradient: Optional[dict] = None
    joint_input_buffer: str = "double"
    dual_venc_method: str = "sdv"
    dual_venc_temporal_difference: bool = False

    @classmethod
    def from_config_dir(cls, config_dir: Optional[str] = None, **overrides):
        bundle = load_config_bundle(config_dir)
        kwargs = bundle_to_pingu_kwargs(bundle)
        kwargs["config_dir"] = config_dir
        kwargs.update(overrides)
        if overrides.get("plane_config") and "plane_label_rules" not in overrides:
            kwargs["plane_label_rules"] = None
        return cls(**kwargs)


DEFAULT_WSS_BAR_CFG = DEFAULT_WSS_BAR_CFG
DEFAULT_TKE_BAR_CFG = DEFAULT_TKE_BAR_CFG
DEFAULT_PRESSURE_GRADIENT_BAR_CFG = DEFAULT_PRESSURE_GRADIENT_BAR_CFG
DEFAULT_STREAMLINE_BAR_CFG = DEFAULT_STREAMLINE_BAR_CFG


def build_workspace(config: Optional[PINGUConfig] = None) -> Workspace:
    cfg = config or PINGUConfig.from_config_dir()
    ws = Workspace()
    apply_config_bundle_to_workspace(ws, load_config_bundle(cfg.config_dir))
    ws.render_settings["render_background_color"] = cfg.render_background_color
    ws.loader_params.background_phase_correction.enabled = bool(cfg.background_phase_correction)
    ws.loader_params.background_phase_correction.method = str(cfg.background_phase_method)
    ws.loader_params.background_phase_correction.corr_fit_order = int(cfg.background_phase_corr_fit_order)
    ws.loader_params.background_phase_correction.threshold = float(cfg.background_phase_threshold)
    ws.loader_params.background_phase_correction.wrls_lambda = float(cfg.background_phase_wrls_lambda)
    ws.loader_params.background_phase_correction.wrls_magnitude_threshold = float(cfg.background_phase_wrls_magnitude_threshold)
    ws.loader_params.background_phase_correction.wrls_mid_fov_fraction = float(cfg.background_phase_wrls_mid_fov_fraction)
    ws.loader_params.background_phase_correction.wrls_mid_slice_fraction = float(cfg.background_phase_wrls_mid_slice_fraction)
    ws.loader_params.background_phase_correction.wrls_arto_iterations = int(cfg.background_phase_wrls_arto_iterations)
    ws.loader_params.background_phase_correction.wrls_tau = float(cfg.background_phase_wrls_tau)
    ws.loader_params.background_phase_correction.wrls_delta = float(cfg.background_phase_wrls_delta)
    ws.loader_params.background_phase_correction.wrls_central_probability = float(cfg.background_phase_wrls_central_probability)
    ws.loader_params.background_phase_correction.wrls_fista_iterations = int(cfg.background_phase_wrls_fista_iterations)
    ws.loader_params.background_phase_correction.wrls_gmm_iterations = int(cfg.background_phase_wrls_gmm_iterations)
    correction = ws.loader_params.background_phase_correction
    correction.dual_venc_method, correction.dual_venc_temporal_difference = normalize_dual_venc_settings(
        cfg.dual_venc_method, cfg.dual_venc_temporal_difference
    )
    ws.loader_params.background_phase_correction.dual_venc_ratio1 = float(cfg.dual_venc_ratio1)
    ws.loader_params.background_phase_correction.dual_venc_ratio2 = float(cfg.dual_venc_ratio2)
    ws.loader_params.background_phase_correction.force_recompute = bool(cfg.force_recompute_corr)
    ws.loader_params.background_phase_correction.write_cache = bool(cfg.background_phase_write_cache)
    ws.loader_params.dicom_backend = normalize_dicom_backend(cfg.dicom_backend)
    ws.loader_params.dicom_h5_dir = str(cfg.dicom_h5_dir or os.path.join(cfg.output_dir, "_dicom_h5"))
    ws.loader_params.ignore_embedded_segmentation = bool(cfg.ignore_embedded_segmentation)
    ws.phase_unwrap_params.enabled = bool(cfg.phase_unwrap_enabled)
    ws.phase_unwrap_params.method = str(cfg.phase_unwrap_method or "none")
    ws.phase_unwrap_params.mask_source = str(cfg.phase_unwrap_mask or "auto")
    from .case_types import NoiseRemovalConfig
    ws.noise_removal_params = NoiseRemovalConfig(enabled=cfg.noise_removal, method=cfg.noise_removal_method,
        magnitude_fraction=cfg.noise_magnitude_fraction, velocity_std_max=cfg.noise_velocity_std_max,
        local_magnitude_ratio=cfg.noise_local_magnitude_ratio,
        local_sigma_mm=cfg.noise_local_sigma_mm,
        velocity_gate_enabled=cfg.noise_velocity_gate_enabled,
        velocity_percentile=cfg.noise_velocity_percentile,
        velocity_threshold=cfg.noise_velocity_threshold)
    ws.phase_unwrap_params.device = str(cfg.phase_unwrap_device or "auto")
    ws.phase_unwrap_params.tfc = bool(cfg.phase_unwrap_tfc)
    ws.phase_unwrap_params.lap4d_ts = float(cfg.phase_unwrap_lap4d_ts)
    ws.phase_unwrap_params.nprs_upsampling_factor = int(cfg.phase_unwrap_nprs_upsampling_factor)
    ws.phase_unwrap_params.nprs_pi_unwrap = bool(cfg.phase_unwrap_nprs_pi_unwrap)
    ws.phase_unwrap_params.nprs_auto_crop = bool(cfg.phase_unwrap_nprs_auto_crop)
    if cfg.phase_unwrap_backend_params:
        ws.phase_unwrap_params.backend_params = copy.deepcopy(cfg.phase_unwrap_backend_params)
    ws.segmentation.force_recompute_auto_cache = bool(cfg.force_recompute_seg)
    ws.segmentation.write_auto_cache = bool(cfg.write_segmentation_cache)
    ws.segmentation.auto_device = str(cfg.autoseg_device or "auto")
    ws.segmentation.joint_inference_engine = cfg.joint_inference_engine
    ws.segmentation.joint_input_buffer = cfg.joint_input_buffer
    ws.plane_gen_params.positions_file = str(cfg.reuse_planes or "")
    ws.plane_gen_params.import_mode = str(cfg.plane_import_mode or "world")
    ws.plane_gen_params.plane_mode = str(getattr(cfg, "plane_mode", "by_label") or "by_label")
    if cfg.plane_config:
        ws.plane_gen_params.label_rules = load_plane_rules_file(cfg.plane_config)
        ws.plane_gen_params.label_rules_file = os.path.abspath(os.path.expanduser(cfg.plane_config))
    if cfg.plane_label_rules is not None:
        ws.plane_gen_params.label_rules = normalize_label_plane_rules(cfg.plane_label_rules)
        ws.plane_gen_params.label_rules_file = ""
    configured_plane_count = int(getattr(cfg, "plane_count", 3) or 3)
    ws.plane_gen_params.plane_count = configured_plane_count if configured_plane_count == -1 else max(1, configured_plane_count)
    ws.plane_gen_params.cross_section_distance = float(cfg.cross_section_dist)
    configured_start = float(cfg.start_dist)
    if str(getattr(cfg, "plane_mode", "fixed_step") or "fixed_step").strip().lower() == "fixed_step" and abs(configured_start - 5.0) < 1e-12:
        configured_start = 0.0
    ws.plane_gen_params.start_distance = configured_start
    ws.plane_gen_params.end_distance = float(cfg.end_dist)
    ws.plane_gen_params.anchor = str(getattr(cfg, "plane_anchor", "center") or "center")
    ws.plane_gen_params.anchor_offset_mm = float(getattr(cfg, "plane_offset_mm", 5.0))
    ws.plane_gen_params.direction = str(getattr(cfg, "plane_direction", "both") or "both")
    ws.plane_gen_params.spacing_mode = str(getattr(cfg, "plane_spacing_mode", "fraction") or "fraction")
    ws.plane_gen_params.spacing_ratio = float(getattr(cfg, "plane_spacing_ratio", 0.25))
    ws.plane_gen_params.segmentation_filter = bool(getattr(cfg, "segmentation_filter", True))
    ws.plane_gen_params.fov_boundary_filter = bool(cfg.fov_boundary_filter)
    for key, value in smoothing_options({key: getattr(cfg, "path_"+key, default) for key, default in SMOOTHING_DEFAULTS.items()}).items():
        setattr(ws.plane_gen_params, key, value)
    ws.plane_gen_params.fov_boundary_max_fraction = float(cfg.fov_boundary_max_fraction)
    if not np.isfinite(ws.plane_gen_params.fov_boundary_max_fraction) or not 0 <= ws.plane_gen_params.fov_boundary_max_fraction <= 1:
        raise ValueError("fov_boundary_max_fraction must be finite and between 0 and 1")
    if getattr(cfg, "use_center_plane", None) is not None:
        if bool(cfg.use_center_plane):
            ws.plane_gen_params.plane_mode = "count"
            ws.plane_gen_params.plane_count = 1
        elif str(getattr(cfg, "plane_mode", "") or "").strip() == "":
            ws.plane_gen_params.plane_mode = "distance"
    ws.skeleton_params.remove_small_cc = bool(cfg.remove_small_cc)
    ws.skeleton_params.special_merge_radius_mm = max(0.0, float(getattr(cfg, "special_merge_radius_mm", 1.5)))
    ws.skeleton_params.special_contact_labels = [str(value).strip() for value in (getattr(cfg, "special_contact_labels", None) or DEFAULT_SPECIAL_CONTACT_LABELS) if str(value).strip()]
    ws.skeleton_params.min_cc_volume_mm3 = float(cfg.min_cc_volume)
    ws.skeleton_params.cc_filter_mode = str(cfg.cc_filter_mode or "absolute")
    ws.skeleton_params.cc_rel_min_ratio = float(cfg.cc_rel_min_ratio)
    ws.skeleton_params.min_edge_points = max(0, int(getattr(cfg, "min_edge_points", 10)))
    ws.skeleton_params.graph_connectivity = validate_graph_connectivity(cfg.graph_connectivity)
    ws.skeleton_params.cycle_flow_threshold, ws.skeleton_params.cycle_preserve_connectivity = validate_cycle_cleanup_parameters(
        cfg.cycle_flow_threshold, cfg.cycle_preserve_connectivity)
    ws.skeleton_params.junction_cluster_enabled, ws.skeleton_params.junction_cluster_max_extent_voxels, ws.skeleton_params.junction_cluster_min_cycle_rank = validate_junction_cluster_parameters(
        cfg.junction_cluster_enabled, cfg.junction_cluster_max_extent_voxels, cfg.junction_cluster_min_cycle_rank)
    ws.streamline_params.seed_ratio = float(cfg.seed_ratio)
    ws.streamline_params.max_steps = int(cfg.max_steps)
    ws.streamline_params.min_seeds = int(cfg.min_seeds)
    ws.streamline_params.pathline_seed_ratio = float(cfg.pathline_seed_ratio)
    ws.streamline_params.pathline_max_steps = int(cfg.pathline_max_steps)
    ws.streamline_params.pathline_min_seeds = int(cfg.pathline_min_seeds)
    ws.streamline_params.pathline_seed_mode = "ratio" if str(cfg.pathline_seed_mode or "fixed").strip().lower() == "ratio" else "fixed"
    ws.streamline_params.pathline_max_seeds = max(1, int(cfg.pathline_max_seeds))
    ws.streamline_params.pathline_terminal_speed = float(cfg.pathline_terminal_speed)
    ws.streamline_params.pathline_rng_seed = int(cfg.pathline_rng_seed)
    ws.streamline_params.pathline_tube_radius = float(cfg.pathline_tube_radius)
    ws.streamline_params.terminal_speed = float(cfg.terminal_speed)
    ws.streamline_params.rng_seed = int(cfg.rng_seed)
    ws.streamline_params.tube_radius = float(cfg.tube_radius)
    ws.streamline_params.pathline_color = str(cfg.pathline_color or cfg.plane_pathline_color or "deepskyblue")
    color_mode = str(cfg.pathline_color_mode or "uniform").strip().lower()
    ws.streamline_params.pathline_color_mode = color_mode if color_mode in {"uniform", "per_plane", "random_per_plane", "per_group", "velocity", "age", "lifetime", "direction"} else "uniform"
    ws.streamline_params.pathline_temporal_cache_mb = max(0.0, float(cfg.pathline_temporal_cache_mb))
    pressure_method = str(getattr(cfg, "pressure_method", "ppe") or "ppe").strip().lower()
    if pressure_method in {"ls", "least_squares", "least-squares", "least squares", "poisson", "ppe", "poisson_pressure_equation"}:
        pressure_method = "ppe"
    elif pressure_method in {"ste", "stokes", "stokes_estimator", "stokes-estimator"}:
        pressure_method = "ste"
    elif pressure_method != "wls":
        pressure_method = "ppe"
    if cfg.spatial_gradient is not None:
        ws.derived_params.spatial_gradient = normalize_spatial_gradient(cfg.spatial_gradient)
    ws.derived_params.pressure_method = pressure_method
    ws.derived_params.use_multithread = bool(cfg.use_multithread)
    ws.derived_params.plane_metric_worker_limit = max(0, int(cfg.plane_metric_worker_limit or 0))
    return ws


def _select_case_venc(case, mode):
    metadata = getattr(case, "metadata", None) or {}
    if ("is_dual_venc" not in metadata and not metadata.get("dual_venc")
            and os.path.isfile(case.input_path)):
        case = copy.copy(case)
        case.metadata = {**case.metadata, **inspect_h5_input_case(case)}
    return with_case_venc_mode(case, mode)


def run_case(
    input_path: Union[str, InputCase],
    output_dir: Optional[str] = None,
    config: Optional[PINGUConfig] = None,
    workspace: Optional[Workspace] = None,
    *,
    on_complete=None,
) -> Dict[str, Any]:
    cfg = config or PINGUConfig.from_config_dir()
    base_ws = workspace if workspace is not None else build_workspace(cfg)
    source = resolve_input_case(input_path, cfg.dicom_backend,
                                cfg.dicom_h5_dir or os.path.join(cfg.output_dir, "_dicom_h5"))
    source = _select_case_venc(source, cfg.dual_venc_mode)
    case_dir = output_dir or case_output_directory(cfg.output_dir, case_directory_name(source),
                                                   case_output_id(source, "cli"), reserve=True)
    return process_single(
        source,
        case_dir,
        workspace=base_ws,
        case_parameters=asdict(cfg),
        on_complete=on_complete,
        skip_derived=cfg.skip_derived,
        skip_wss=cfg.skip_wss,
        skip_tke=cfg.skip_tke,
        skip_pressure_gradient=cfg.skip_pressure_gradient,
        skip_plane_metrics=cfg.skip_plane_metrics,
        use_multithread=cfg.use_multithread,
        plane_metric_worker_limit=cfg.plane_metric_worker_limit if config is not None else None,
        reuse_planes_path=cfg.reuse_planes,
        plane_import_mode=cfg.plane_import_mode,
        manual_planes=cfg.manual_planes,
        manual_plane_coordinates=cfg.manual_plane_coordinates,
        export_planes_path=cfg.export_planes,
        autoseg=cfg.autoseg,
        autoseg_device=cfg.autoseg_device,
        joint_inference_engine=cfg.joint_inference_engine if config is not None or workspace is None else None,
        joint_input_buffer=cfg.joint_input_buffer if config is not None or workspace is None else None,
        dual_venc_method=cfg.dual_venc_method if config is not None else None,
        dual_venc_temporal_difference=cfg.dual_venc_temporal_difference if config is not None else None,
        segmentation_only=cfg.segmentation_only,
        correction_all=cfg.correction_all,
        generate_pcmra=cfg.generate_pcmra,
        noise_removal=cfg.noise_removal,
        noise_removal_method=cfg.noise_removal_method,
        noise_magnitude_fraction=cfg.noise_magnitude_fraction,
        noise_velocity_std_max=cfg.noise_velocity_std_max,
        noise_local_magnitude_ratio=cfg.noise_local_magnitude_ratio,
        noise_local_sigma_mm=cfg.noise_local_sigma_mm,
        noise_velocity_gate_enabled=cfg.noise_velocity_gate_enabled,
        noise_velocity_percentile=cfg.noise_velocity_percentile,
        noise_velocity_threshold=cfg.noise_velocity_threshold,
        phase_unwrap_enabled=cfg.phase_unwrap_enabled,
        phase_unwrap_method=cfg.phase_unwrap_method,
        phase_unwrap_mask=cfg.phase_unwrap_mask,
        phase_unwrap_device=cfg.phase_unwrap_device,
        phase_unwrap_tfc=cfg.phase_unwrap_tfc,
        phase_unwrap_lap4d_ts=cfg.phase_unwrap_lap4d_ts,
        phase_unwrap_nprs_upsampling_factor=cfg.phase_unwrap_nprs_upsampling_factor,
        phase_unwrap_nprs_pi_unwrap=cfg.phase_unwrap_nprs_pi_unwrap,
        phase_unwrap_nprs_auto_crop=cfg.phase_unwrap_nprs_auto_crop,
        phase_unwrap_backend_params=copy.deepcopy(cfg.phase_unwrap_backend_params),
        requested_metrics=list(cfg.requested_metrics),
        requested_videos=list(cfg.requested_videos),
        fps=cfg.fps,
        plane_rotation_frames=cfg.plane_rotation_frames,
        rotate_dynamic_video=cfg.rotate_dynamic_video,
        dynamic_rotation_frames=cfg.dynamic_rotation_frames,
        dynamic_rotation_elevation_deg=cfg.dynamic_rotation_elevation_deg,
        make_plane_video=cfg.make_plane_video,
        make_wss_video=cfg.make_wss_video,
        make_pressure_gradient_video=cfg.make_pressure_gradient_video,
        make_streamlines_video=cfg.make_streamlines_video,
        make_tke_video=cfg.make_tke_video,
        camera_view=cfg.camera_view,
        camera_distance_scale=cfg.camera_distance_scale,
        add_plane_idx=cfg.add_plane_idx,
        add_path_idx=cfg.add_path_idx,
        plane_video_cfg=copy.deepcopy(cfg.plane_video_cfg),
        window_size=cfg.window_size,
        render_background_color=cfg.render_background_color,
        shared_colorbar_show=cfg.shared_colorbar_show,
        shared_colorbar_bar_cfg=copy.deepcopy(cfg.shared_colorbar_bar_cfg),
        wss_clim=cfg.wss_clim,
        wss_show_scalar_bar=cfg.wss_show_scalar_bar,
        wss_bar_cfg=dict(cfg.wss_bar_cfg),
        tke_clim=cfg.tke_clim,
        tke_show_scalar_bar=cfg.tke_show_scalar_bar,
        tke_bar_cfg=dict(cfg.tke_bar_cfg),
        pressure_gradient_clim=cfg.pressure_gradient_clim,
        pressure_gradient_show_scalar_bar=cfg.pressure_gradient_show_scalar_bar,
        pressure_gradient_bar_cfg=dict(cfg.pressure_gradient_bar_cfg),
        relative_pressure_clim=cfg.relative_pressure_clim,
        relative_pressure_show_scalar_bar=cfg.relative_pressure_show_scalar_bar,
        relative_pressure_bar_cfg=dict(cfg.relative_pressure_bar_cfg),
        streamline_clim=cfg.streamline_clim,
        streamline_show_scalar_bar=cfg.streamline_show_scalar_bar,
        streamline_bar_cfg=dict(cfg.streamline_bar_cfg),
        dynamic_time_repeat=cfg.dynamic_time_repeat,
    )


def run_batch(config: PINGUConfig) -> Tuple[List[Dict[str, Any]], str]:
    if not config.inputs:
        raise ValueError("PINGUConfig.inputs is empty.")

    input_cases = collect_input_items(list(config.inputs), config.dicom_backend, config.dicom_h5_dir or os.path.join(config.output_dir, "_dicom_h5"))
    base_ws = build_workspace(config) if input_cases else None

    def process(case, case_out, reuse_file, export_file):
        case_cfg = replace(
            config,
            inputs=[case.input_path],
            reuse_planes=reuse_file,
            export_planes=export_file,
            phase_unwrap_backend_params=copy.deepcopy(config.phase_unwrap_backend_params),
            plane_label_rules=copy.deepcopy(config.plane_label_rules),
            requested_metrics=list(config.requested_metrics),
            requested_videos=list(config.requested_videos),
            plane_video_cfg=copy.deepcopy(config.plane_video_cfg),
            shared_colorbar_bar_cfg=copy.deepcopy(config.shared_colorbar_bar_cfg),
            wss_bar_cfg=dict(config.wss_bar_cfg),
            tke_bar_cfg=dict(config.tke_bar_cfg),
            pressure_gradient_bar_cfg=dict(config.pressure_gradient_bar_cfg),
            relative_pressure_bar_cfg=dict(config.relative_pressure_bar_cfg),
            streamline_bar_cfg=dict(config.streamline_bar_cfg),
        )
        return run_case(case, output_dir=case_out, config=case_cfg, workspace=base_ws)

    return run_batch_cases(
        input_cases, config.output_dir, process,
        reuse_planes="" if len(config.manual_planes) else config.reuse_planes,
        export_planes=config.export_planes,
        select_case=lambda case: _select_case_venc(case, config.dual_venc_mode),
    )
