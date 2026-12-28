import os

import numpy as np
from scipy.ndimage import binary_erosion, gaussian_filter

from pingu.runtime.tasks import check_cancelled, report_progress

from .spatial_gradient import select_spatial_gradient, spatial_derivatives
from .boundary import integration_samples
from .support import _ensure_flow5d, _ensure_mask4d


def _smooth_velocity(velocity, valid, sigma):
    weights = gaussian_filter(valid.astype(np.float32), sigma, mode="nearest")
    weights = np.maximum(weights, np.float32(1e-6))
    masked = np.where(valid[..., None], velocity, np.float32(0))
    for component in range(3):
        masked[..., component] = gaussian_filter(
            masked[..., component], sigma, mode="nearest"
        ) / weights
    return masked


def _write_vortex_phase(vortex, index, gradient, block_size):
    gradient = gradient.astype(np.float32)
    transpose = gradient.swapaxes(-1, -2)
    strain = 0.5 * (gradient + transpose)
    skew = gradient - transpose
    curl = skew[:, (2, 0, 1), (1, 2, 0)]
    rotation = 0.5 * skew
    vortex["vorticity_array"][index] = curl
    vortex["vorticity_magnitude"][index] = np.sqrt(np.sum(curl**2, axis=-1))
    vortex["q_criterion_array"][index] = 0.5 * (
        np.sum(rotation**2, axis=(-2, -1)) - np.sum(strain**2, axis=(-2, -1))
    )
    eigenvalue_imag = np.empty(len(gradient), dtype=np.float32)
    for start in range(0, len(gradient), block_size):
        check_cancelled()
        block = slice(start, start + block_size)
        eigenvalues = np.linalg.eigvals(gradient[block])
        eigenvalue_imag[block] = np.max(np.abs(eigenvalues.imag), axis=1)
    vortex["swirling_strength_array"][index] = eigenvalue_imag
    vortex["vortex_support_mask"][index] = 1


def _prepare_inputs(mask4d, flow, spacing, vortex, dissipation):
    mask = _ensure_mask4d(mask4d)
    flow = _ensure_flow5d(flow)
    if vortex:
        if flow.shape[:3] != mask.shape[:3]:
            raise ValueError(f"flow spatial shape {flow.shape[:3]} does not match mask {mask.shape[:3]}")
        if flow.shape[3] != mask.shape[3]:
            raise ValueError(f"flow time dimension {flow.shape[3]} does not match mask {mask.shape[3]}")
    if dissipation and (
        mask.shape[:3] != flow.shape[:3] or mask.shape[3] not in (1, flow.shape[3])
        or not flow.shape[3]
    ):
        raise ValueError(f"Dissipation mask {mask.shape} does not match flow {flow.shape}")
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        family = "Vortex" if vortex else "Dissipation"
        raise ValueError(f"{family} spacing must be finite and positive (mm)")
    return mask, flow, spacing


def _lumen_region(mask):
    union = np.any(mask, axis=3)
    if not np.any(union):
        return None
    occupied = [np.flatnonzero(np.any(union, axis=axes)) for axes in ((1, 2), (0, 2), (0, 1))]
    return tuple(slice(max(axis[0] - 1, 0), min(axis[-1] + 2, size))
                 for axis, size in zip(occupied, union.shape))


def _vortex_frame_gradient(estimate, velocity, valid, spacing, *, roi, sigma, raw):
    if sigma:
        velocity = _smooth_velocity(velocity, valid, sigma)
    elif raw is not None:
        if roi is None:
            return raw
        points, gradient = raw
        keep = roi[tuple(points.T)]
        return points[keep], gradient[keep]
    return estimate(velocity, valid, spacing, centers=roi)


def compute_kinematic_metrics(mask4d, flow, spacing, *, vortex=False, dissipation=False,
                              smoothing_sigma=0.0, support_erosion_iters=0,
                              viscosity=4.0, rr=1000.0, spatial_gradient=None,
                              dissipation_options=None, tensor_wall=None, pressure_phase=None):
    if not (vortex or dissipation or tensor_wall):
        return {}, {}
    gradient_for_phase = select_spatial_gradient(spatial_gradient)
    mask, flow, spacing = _prepare_inputs(mask4d, flow, spacing, vortex, dissipation)
    if vortex:
        if not np.isfinite(smoothing_sigma):
            raise ValueError("Vortex smoothing sigma must be finite")
        sigma = max(float(smoothing_sigma), 0.0)
        erosion = max(int(support_erosion_iters), 0)
        block_size = max(1, int(os.environ.get("PINGU_VORTEX_BLOCK_POINTS", "131072")))
        vortex_result = {
            "vorticity_array": np.zeros(flow.shape, dtype=np.float32),
            "vorticity_magnitude": np.zeros(flow.shape[:-1], dtype=np.float32),
            "q_criterion_array": np.zeros(flow.shape[:-1], dtype=np.float32),
            "swirling_strength_array": np.zeros(flow.shape[:-1], dtype=np.float32),
            "vortex_support_mask": np.zeros(flow.shape[:-1], dtype=np.uint8),
        }
    if dissipation:
        viscosity, rr = float(viscosity), float(rr)
        if not np.isfinite(viscosity) or viscosity <= 0:
            raise ValueError("Dissipation viscosity must be finite and positive (mPa s)")
        if not np.isfinite(rr) or rr <= 0:
            raise ValueError("Dissipation RR must be finite and positive (ms)")
        density = np.zeros(flow.shape[:-1], dtype=np.float32)
        support = np.zeros(density.shape, dtype=bool)
        power = np.full(flow.shape[3], np.nan)
        coverage = np.zeros_like(power)
        direct = np.zeros_like(power)
        voxel_factor = float(np.prod(spacing)) * 1e-6

    region = _lumen_region(mask)
    if region is None and tensor_wall:
        for phase in range(flow.shape[3]):
            tensor_wall.phase(phase, (np.empty((0, 3)), np.empty((0, 3, 3))))
    if region is not None:
        mask, flow = mask[region], flow[region]
        if vortex:
            vortex_frames = {name: array[region] for name, array in vortex_result.items()}
            erosion_structure = np.ones((3, 3, 3), dtype=bool)
        if dissipation:
            density_frames, support_frames = density[region], support[region]
        for phase in range(flow.shape[3]):
            check_cancelled()
            velocity = flow[..., phase, :]
            lumen = mask[..., 0 if mask.shape[3] == 1 else phase]
            valid = lumen & np.isfinite(velocity).all(axis=-1)
            raw = None
            if pressure_phase is not None:
                derivatives = spatial_derivatives(velocity, valid, spacing, settings=spatial_gradient,
                                                  estimate=gradient_for_phase, with_laplacian=True)
                pressure_phase(phase, derivatives, velocity)
                raw = derivatives.points, derivatives.gradient
                del derivatives
            elif dissipation or tensor_wall:
                raw = gradient_for_phase(velocity, valid, spacing)
            if raw is not None:
                pts, grad = raw
                if tensor_wall:
                    tensor_wall.phase(phase, (pts + [sl.start for sl in region], grad))

            if dissipation:
                report_progress({"stage": "dissipation", "current": phase, "total": flow.shape[3],
                                 "message": f"Computing viscous dissipation phase {phase+1}/{flow.shape[3]}"})
                points, gradient = raw
                if len(points):
                    strain = 0.5 * (gradient + gradient.swapaxes(-1, -2))
                    points, strain, weights, direct[phase] = integration_samples(
                        points, strain, lumen, spacing, dissipation_options or {})
                    values = 2e-3 * viscosity * np.einsum("nij,nij->n", strain, strain)
                    index = (*points.T, phase)
                    density_frames[index] = values
                    support_frames[index] = True
                    if len(points):
                        power[phase] = (values*weights).sum() * voxel_factor
                        coverage[phase] = np.count_nonzero(support_frames[..., phase] & lumen) / np.count_nonzero(lumen)

            if vortex:
                roi = binary_erosion(lumen, structure=erosion_structure, iterations=erosion) if erosion else None
                points, gradient = _vortex_frame_gradient(
                    gradient_for_phase, velocity, valid, spacing, roi=roi, sigma=sigma, raw=raw
                )
                if len(points):
                    _write_vortex_phase(vortex_frames, (*points.T, phase), gradient, block_size)

    if vortex:
        for name in ("vorticity_magnitude", "q_criterion", "swirling_strength"):
            field = vortex_result[name if name == "vorticity_magnitude" else f"{name}_array"]
            vortex_result[f"{name}_peak"] = np.max(field, axis=3) if flow.shape[3] else np.zeros(
                field.shape[:3], dtype=np.float32
            )
    else:
        vortex_result = {}
    dissipation_result = {
        "dissipation_density_w_m3": density,
        "dissipation_support_mask": support,
        "dissipation_support_fraction": coverage,
        "dissipation_direct_fraction": direct,
        "dissipation_power_mw": power,
        "dissipation_cycle_energy_mj": float(np.mean(power) * rr / 1000),
    } if dissipation else {}
    return vortex_result, dissipation_result
