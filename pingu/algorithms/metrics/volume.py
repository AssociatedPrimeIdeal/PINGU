import numpy as np
import os
from pingu.runtime.tasks import check_cancelled
from pingu.algorithms.geometry import create_uniform_grid
from .support import _ensure_mask4d
from .kinematics import compute_kinematic_metrics
from .pressure import compute_pressure_gradient_metrics, spatial_momentum
from .wss import compute_wss_metrics
from .wall_steps import WallPhases
from pingu.gradient_config import active_spatial_gradient


def compute_tke_array_from_sigma(sigma, rho=1060.0):
    rho = float(rho)
    if not np.isfinite(rho) or rho <= 0:
        raise ValueError('TKE density must be finite and positive (kg/m3)')
    sigma = np.asarray(sigma)
    if sigma.ndim not in (4, 5) or sigma.shape[-1] != 3:
        raise ValueError(f'sigma must be XYZ3 or XYZT3, got {sigma.shape}')
    flat = sigma.reshape(-1, 3)
    result = np.empty(len(flat), dtype=np.float32)
    block_size = max(1, int(os.environ.get("PINGU_TKE_BLOCK_ROWS", "262144")))
    for start in range(0, len(flat), block_size):
        check_cancelled()
        block = slice(start, start+block_size)
        values = flat[block]
        squared_cm_s = np.einsum("ij,ij->i", values, values, dtype=np.float64)
        result[block] = squared_cm_s * (0.5 * rho / 10000.0)
    return result.reshape(sigma.shape[:-1])


def _prepare_tke_array(mask4d, tke_array=None, sigma=None, rho=1060.0):
    mask4d = _ensure_mask4d(mask4d)
    Nt = int(mask4d.shape[-1])

    if tke_array is None:
        if sigma is None:
            raise ValueError("tke_array or sigma is required")
        tke_array = compute_tke_array_from_sigma(sigma, rho=rho)

    tke_array = np.asarray(tke_array, dtype=np.float32)
    if tke_array.ndim == 3:
        tke_array = tke_array[..., None]
    elif tke_array.ndim != 4:
        raise ValueError(f"tke_array must be XYZ or XYZT, got {tke_array.shape}")
    if tke_array.shape[3] not in (1, Nt):
        raise ValueError(f"tke_array time dimension {tke_array.shape[3]} does not match mask {Nt}")

    if tke_array.shape[:3] != mask4d.shape[:3]:
        raise ValueError('TKE spatial dimensions must match the mask')
    tke_array = np.where(mask4d, tke_array, np.float32(0))
    return tke_array


def compute_tke_metrics(mask4d, spacing, origin=(0, 0, 0), tke_array=None, sigma=None, rho=1060.0):
    mask4d = _ensure_mask4d(mask4d)
    tke_array = _prepare_tke_array(mask4d, tke_array=tke_array, sigma=sigma, rho=rho)
    tke_peak = np.fmax.reduce(tke_array, axis=3)

    TKE = create_uniform_grid(tke_peak, spacing, origin=origin, name="TKE")
    mesh_union = create_uniform_grid(np.max(mask4d > 0, axis=-1), spacing, origin=origin)
    mesh_union = mesh_union.threshold(0.1)
    TKE = mesh_union.sample(TKE)

    return {
        "tke_volume": TKE,
        "tke_array": tke_array,
        "tke_peak": np.asarray(tke_peak, dtype=np.float32),
    }


def compute_vortex_metrics(mask4d, flow, spacing, *, smoothing_sigma=0.0,
                           support_erosion_iters=0, spatial_gradient=None):
    result, _ = compute_kinematic_metrics(
        mask4d, flow, spacing, vortex=True, smoothing_sigma=smoothing_sigma,
        support_erosion_iters=support_erosion_iters, spatial_gradient=spatial_gradient,
    )
    return result


def compute_derived_metrics(mask4d, flow, spacing, origin=(0, 0, 0),
                            smoothing_iteration=15, viscosity=4.0,
                            inward_distance=None, parabolic_fitting=True,
                            no_slip_condition=True, step_size=5,
                            tube_radius=0.1, rho=1060.0,
                            save_pixelwise=False, tke_array=None, sigma=None,
                            rr=1000.0, pressure_gradient_smoothing_sigma=0.0,
                            pressure_gradient_support_erosion_iters=0,
                            pressure_gradient_use_convective_acceleration=True,
                            compute_wss=True, compute_tke=True,
                            compute_pressure_gradient=True,
                            compute_vortex=False,
                            wss_smoothing_iteration=None,
                            wss_viscosity=None,
                            wss_inward_distance=None,
                            wss_parabolic_fitting=None,
                            wss_no_slip_condition=None,
                            tke_rho=None,
                            pressure_gradient_rho=None,
                            pressure_gradient_viscosity=None,
                            vortex_smoothing_sigma=0.0,
                            vortex_support_erosion_iters=0,
                            pressure_method="ppe",
                            centerline_paths=None, wss_mask4d=None, wss_spacing=None,
                            compute_dissipation=False, dissipation_viscosity=None,
                            spatial_gradient=None, wss_steps=None, dissipation_options=None):
    mask4d = _ensure_mask4d(mask4d)
    wss_smoothing_iteration = smoothing_iteration if wss_smoothing_iteration is None else wss_smoothing_iteration
    wss_viscosity = viscosity if wss_viscosity is None else wss_viscosity
    wss_inward_distance = inward_distance if wss_inward_distance is None else wss_inward_distance
    wss_parabolic_fitting = parabolic_fitting if wss_parabolic_fitting is None else wss_parabolic_fitting
    wss_no_slip_condition = no_slip_condition if wss_no_slip_condition is None else wss_no_slip_condition
    tke_rho = rho if tke_rho is None else tke_rho
    pressure_gradient_rho = rho if pressure_gradient_rho is None else pressure_gradient_rho
    pressure_gradient_viscosity = viscosity if pressure_gradient_viscosity is None else pressure_gradient_viscosity
    wss = None
    tensor_wall = None
    if wss_steps is None and wss_inward_distance is None and wss_parabolic_fitting and wss_no_slip_condition:
        wss_steps = {}
    if compute_wss and wss_steps is not None:
        wall = WallPhases(mask4d if wss_mask4d is None else _ensure_mask4d(wss_mask4d),
                          spacing if wss_spacing is None else wss_spacing, flow, mask4d, spacing, origin,
                          wss_steps, wss_smoothing_iteration, wss_viscosity)
        if wall.steps["derivative"] == "spatial_gradient":
            tensor_wall = wall
        else:
            for phase in range(flow.shape[3]):
                check_cancelled()
                wall.phase(phase)
            wss = wall.result()
    elif compute_wss:
        wss = compute_wss_metrics(
            mask4d if wss_mask4d is None else wss_mask4d, flow,
            spacing if wss_spacing is None else wss_spacing, origin=origin,
            flow_spacing=None if wss_mask4d is None else spacing,
            smoothing_iteration=wss_smoothing_iteration,
            viscosity=wss_viscosity,
            inward_distance=wss_inward_distance,
            parabolic_fitting=wss_parabolic_fitting,
            no_slip_condition=wss_no_slip_condition,
        )
    tke = None
    if compute_tke and (tke_array is not None or sigma is not None):
        tke = compute_tke_metrics(
            mask4d, spacing, origin=origin, tke_array=tke_array, sigma=sigma, rho=tke_rho,
        )
    scheme = active_spatial_gradient(spatial_gradient)
    share = (compute_pressure_gradient and not pressure_gradient_smoothing_sigma
             and (compute_dissipation or tensor_wall is not None
                  or (compute_vortex and not vortex_smoothing_sigma)))
    spatial_terms = {} if share else None

    def collect_pressure(phase, derivatives, velocity):
        spatial_terms[phase] = spatial_momentum(derivatives, velocity, float(pressure_gradient_rho),
                                               float(pressure_gradient_viscosity)*.001,
                                               pressure_gradient_use_convective_acceleration)

    vortex, dissipation = compute_kinematic_metrics(
        mask4d, flow, spacing, vortex=compute_vortex, dissipation=compute_dissipation,
        smoothing_sigma=vortex_smoothing_sigma, support_erosion_iters=vortex_support_erosion_iters,
        viscosity=viscosity if dissipation_viscosity is None else dissipation_viscosity, rr=rr,
        spatial_gradient=spatial_gradient, dissipation_options=dissipation_options,
        tensor_wall=tensor_wall, pressure_phase=collect_pressure if share else None,
    )
    vortex = vortex if compute_vortex else None
    if tensor_wall:
        wss = tensor_wall.result()
    pressure_gradient = None
    if compute_pressure_gradient:
        pressure_gradient = compute_pressure_gradient_metrics(
            mask4d,
            flow,
            spacing,
            rr=rr,
            rho=pressure_gradient_rho,
            viscosity=pressure_gradient_viscosity,
            smoothing_sigma=pressure_gradient_smoothing_sigma,
            support_erosion_iters=pressure_gradient_support_erosion_iters,
            use_convective_acceleration=pressure_gradient_use_convective_acceleration,
            pressure_method=pressure_method, spatial_gradient=scheme, spatial_terms=spatial_terms,
            centerline_paths=centerline_paths,
            origin=origin,
        )
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    origin = np.asarray(origin, dtype=float).reshape(3)
    result = {
        "wss_surfaces": [] if wss is None else wss["wss_surfaces"],
        "wss_volume": None if wss is None else wss["wss_volume"],
        "tke_volume": None if tke is None else tke["tke_volume"],
        "tke_array": None if tke is None else tke["tke_array"],
        "tke_peak": None if tke is None else tke["tke_peak"],
        "pressure_gradient_array": None if pressure_gradient is None else pressure_gradient["pressure_gradient_array"],
        "pressure_gradient_magnitude": None if pressure_gradient is None else pressure_gradient["pressure_gradient_magnitude"],
        "pressure_gradient_peak": None if pressure_gradient is None else pressure_gradient["pressure_gradient_peak"],
        "pressure_gradient_dt_s": None if pressure_gradient is None else pressure_gradient["pressure_gradient_dt_s"],
        "pressure_gradient_temporal_scheme": (
            None if pressure_gradient is None else pressure_gradient["pressure_gradient_temporal_scheme"]
        ),
        "pressure_gradient_support_mask": None if pressure_gradient is None else pressure_gradient["pressure_gradient_support_mask"],
        "pressure_gradient_display_clim": None if pressure_gradient is None else pressure_gradient["pressure_gradient_display_clim"],
        "relative_pressure_array": None if pressure_gradient is None else pressure_gradient["relative_pressure_array"],
        "relative_pressure_peak": None if pressure_gradient is None else pressure_gradient["relative_pressure_peak"],
        "relative_pressure_display_clim": None if pressure_gradient is None else pressure_gradient["relative_pressure_display_clim"],
        "centerline_pressure_profiles": [] if pressure_gradient is None else pressure_gradient["centerline_pressure_profiles"],
        "pressure_method": None if pressure_gradient is None else pressure_gradient["pressure_method"],
        "vorticity_array": None if vortex is None else vortex["vorticity_array"],
        "vorticity_magnitude": None if vortex is None else vortex["vorticity_magnitude"],
        "vorticity_magnitude_peak": None if vortex is None else vortex["vorticity_magnitude_peak"],
        "q_criterion_array": None if vortex is None else vortex["q_criterion_array"],
        "q_criterion_peak": None if vortex is None else vortex["q_criterion_peak"],
        "swirling_strength_array": None if vortex is None else vortex["swirling_strength_array"],
        "swirling_strength_peak": None if vortex is None else vortex["swirling_strength_peak"],
        "vortex_support_mask": None if vortex is None else vortex["vortex_support_mask"],
        "streamlines": [],
        "tube_radius": float(tube_radius),
        **dissipation,
    }
    if save_pixelwise:
        pixelwise_export = {
            "spacing": np.asarray(spacing, dtype=np.float32),
            "origin": np.asarray(origin, dtype=np.float32),
            **dissipation,
        }
        if wss is not None:
            pixelwise_export["wss"] = np.asarray(wss["wss_volume"], dtype=np.float32)
        if pressure_gradient is not None:
            pixelwise_export["pressure_gradient"] = np.asarray(pressure_gradient["pressure_gradient_array"], dtype=np.float32)
            pixelwise_export["pressure_gradient_mag"] = np.asarray(pressure_gradient["pressure_gradient_magnitude"], dtype=np.float32)
            pixelwise_export["pressure_gradient_peak"] = np.asarray(pressure_gradient["pressure_gradient_peak"], dtype=np.float32)
            pixelwise_export["pressure_gradient_support_mask"] = np.asarray(pressure_gradient["pressure_gradient_support_mask"], dtype=np.uint8)
            pixelwise_export["relative_pressure"] = np.asarray(pressure_gradient["relative_pressure_array"], dtype=np.float32)
            pixelwise_export["relative_pressure_peak"] = np.asarray(pressure_gradient["relative_pressure_peak"], dtype=np.float32)
        if tke is not None:
            pixelwise_export["tke"] = np.asarray(tke["tke_peak"], dtype=np.float32)
            pixelwise_export["tke_time"] = np.asarray(tke["tke_array"], dtype=np.float32)
        if vortex is not None:
            pixelwise_export["vorticity"] = np.asarray(vortex["vorticity_array"], dtype=np.float32)
            pixelwise_export["vorticity_magnitude"] = np.asarray(vortex["vorticity_magnitude"], dtype=np.float32)
            pixelwise_export["vorticity_magnitude_peak"] = np.asarray(vortex["vorticity_magnitude_peak"], dtype=np.float32)
            pixelwise_export["q_criterion"] = np.asarray(vortex["q_criterion_array"], dtype=np.float32)
            pixelwise_export["q_criterion_peak"] = np.asarray(vortex["q_criterion_peak"], dtype=np.float32)
            pixelwise_export["swirling_strength"] = np.asarray(vortex["swirling_strength_array"], dtype=np.float32)
            pixelwise_export["swirling_strength_peak"] = np.asarray(vortex["swirling_strength_peak"], dtype=np.float32)
            pixelwise_export["vortex_support_mask"] = np.asarray(vortex["vortex_support_mask"], dtype=np.uint8)
        result["pixelwise_export"] = pixelwise_export
    else:
        result["pixelwise_export"] = {}
    return result
