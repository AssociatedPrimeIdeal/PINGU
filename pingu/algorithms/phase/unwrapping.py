from __future__ import annotations

import numpy as np
import importlib.util
import importlib
import time
from tqdm import tqdm
from .backends import (
    total_field_correction,
    _as_mask_or_weight_xyz_t,
    _as_mask_xyz_t,
    _as_phase_xyz_t3,
    _coerce_venc,
    METHODS,
    _canonical_method,
    _resolve_gpu_device,
)
from .graphcut import gc3D_unwrap, gc4D_unwrap, _gc3d_unwrap_torch
from .laplacian import unwrap_3D, unwrap_4D, _lap4d_gpu
from .nprs import unwrap_nprs, _nprs_gpu_fft
from typing import Any, Callable, Dict, Optional
from .learned import _gust_unwrap, _pudip_unwrap


def compute_discontinuities(array, mode='3D', axis=0):
    if mode == '1D':
        a1 = np.abs(array - np.roll(array, -1, axis=axis))
        a2 = np.abs(array - np.roll(array, 1, axis=axis))
        A = np.ma.concatenate((a1[..., np.newaxis], a2[..., np.newaxis]), axis=-1)
        return np.max(A, axis=-1)

    if mode == '3D':
        a1 = np.abs(array - np.roll(array, -1, axis=0))
        a2 = np.abs(array - np.roll(array, 1, axis=0))
        a3 = np.abs(array - np.roll(array, -1, axis=1))
        a4 = np.abs(array - np.roll(array, 1, axis=1))
        a5 = np.abs(array - np.roll(array, -1, axis=2))
        a6 = np.abs(array - np.roll(array, 1, axis=2))
        A = np.ma.concatenate((a1[..., np.newaxis], a2[..., np.newaxis], a3[..., np.newaxis], a4[..., np.newaxis],
                               a5[..., np.newaxis], a6[..., np.newaxis]), axis=-1)
        return np.max(A, axis=-1)


def compute_local_gradient(array, loc, wrap=0, mode_loc='3D', alpha=0.5):
    local_point = array[tuple(loc)] + wrap

    if mode_loc == '3D':
        grad = np.nanmean(np.ma.abs([local_point - array[loc[0] - 1, loc[1], loc[2], loc[3]], \
                                     local_point - array[loc[0] + 1, loc[1], loc[2], loc[3]], \
                                     local_point - array[loc[0], loc[1] - 1, loc[2], loc[3]], \
                                     local_point - array[loc[0], loc[1] + 1, loc[2], loc[3]], \
                                     local_point - array[loc[0], loc[1], loc[2] - 1, loc[3]], \
                                     local_point - array[loc[0], loc[1], loc[2] + 1, loc[3]]]))
    if mode_loc == '4D':
        grad_space = np.nanmean(np.ma.abs([local_point - array[loc[0] - 1, loc[1], loc[2], loc[3]], \
                                           local_point - array[loc[0] + 1, loc[1], loc[2], loc[3]], \
                                           local_point - array[loc[0], loc[1] - 1, loc[2], loc[3]], \
                                           local_point - array[loc[0], loc[1] + 1, loc[2], loc[3]], \
                                           local_point - array[loc[0], loc[1], loc[2] - 1, loc[3]], \
                                           local_point - array[loc[0], loc[1], loc[2] + 1, loc[3]]]))

        if loc[3] == array.shape[-1] - 1:
            grad_time = np.nanmean(np.ma.abs([local_point - array[loc[0], loc[1], loc[2], 0], \
                                              local_point - array[loc[0], loc[1], loc[2], loc[3] - 1]]))
        else:
            grad_time = np.nanmean(np.ma.abs([local_point - array[loc[0], loc[1], loc[2], loc[3] + 1], \
                                              local_point - array[loc[0], loc[1], loc[2], loc[3] - 1]]))

        grad = grad_space * alpha + grad_time * (1 - alpha)

    return grad


def brute_unwrap(to_unwrap, mask, n_iter=5, verbose=True, **kwargs):
    mask = np.pad(mask, 1, constant_values=0)
    to_unwrap = np.pad(to_unwrap, 1)

    pbar = tqdm(range(n_iter), disable=not verbose, leave=False, desc=f"Unwrapping voxels")
    for i in pbar:

        disc = compute_discontinuities(np.ma.masked_array(to_unwrap, 1 - mask))

        target = np.argwhere(np.round(disc * mask / np.pi / 2))

        array = np.ma.masked_array(to_unwrap, 1 - mask)

        n_wraps = 0
        for cell in tqdm(target, disable=not verbose, leave=False, desc=f"Iterating over voxels"):
            tmp_gradient = compute_local_gradient(array, cell, **kwargs)
            for wrap in [-2 * np.pi, 2 * np.pi]:
                if tmp_gradient > compute_local_gradient(array, cell, wrap, **kwargs):
                    array[tuple(cell)] += wrap
                    n_wraps += 1
                else:
                    pass

        to_unwrap = array.copy()

        pbar.set_description(f'Unwrapped voxels {n_wraps}')

        if n_wraps == 0:
            break

    return to_unwrap[1:-1, 1:-1, 1:-1, 1:-1]


def unwrap_data(phi_w, mode='3D', real_flag=True, venc=None, full=False, tfc=False, mask=None, verbose=True, **kwargs):
    try:
        if mask == None:
            mask = np.ones_like(phi_w)
    except:
        pass
    if phi_w.ndim != 4:
        raise ValueError("Input array must have 4 dimensions.")
    if mode == 'lap3D':
        nr = np.zeros(phi_w.shape)
        for time in tqdm(range(nr.shape[-1]), disable=not verbose, leave=False, desc="Unwrapping..."):
            nr[..., time] = unwrap_3D(phi_w[..., time], real_flag)
        phi_u = phi_w + 2 * np.pi * nr
        if tfc:
            phi_u = total_field_correction(phi_u, mask)
        nr = np.rint((phi_u - phi_w) / (2 * np.pi))
        if venc:
            phi_u *= venc / np.pi
        if full:
            return phi_u, nr
        else:
            return phi_u

    elif mode == 'lap4D':
        for time in tqdm(range(1), disable=not verbose, leave=False, desc="Unwrapping..."):
            nr = unwrap_4D(phi_w, real_flag, **kwargs)
        phi_u = phi_w + 2 * np.pi * nr
        if tfc:
            phi_u = total_field_correction(phi_u, mask)
        nr = np.rint((phi_u - phi_w) / (2 * np.pi))
        if venc:
            phi_u *= venc / np.pi
        if full:
            return phi_u, nr
        else:
            return phi_u

    elif mode == 'nprs':
        phi_u = np.zeros(phi_w.shape)
        if type(mask).__module__ == np.__name__:
            try:
                if mask.shape == phi_w.shape:
                    pass
            except:
                raise Exception('mask and to_unwrap shapes must match')

        for time in tqdm(range(phi_u.shape[-1]), disable=not verbose, leave=False, desc="Unwrapping..."):
            phi_u[..., time] = unwrap_nprs(phi_w[..., time], mask[..., time], **kwargs)
        nr = np.round((phi_u - phi_w) / (2 * np.pi))
        if tfc:
            phi_u = total_field_correction(phi_u, mask)
        nr = np.rint((phi_u - phi_w) / (2 * np.pi))
        if venc:
            phi_u *= venc / np.pi
        if full:
            return np.ma.getdata(phi_u) * mask, np.ma.getdata(nr) * mask
        else:
            return np.ma.getdata(phi_u) * mask

    elif mode == 'brute':
        phi_u = np.zeros(phi_w.shape)
        if type(mask).__module__ == np.__name__:
            try:
                if mask.shape == phi_w.shape:
                    pass
            except:
                raise Exception('mask and to_unwrap shapes must match')

        phi_u = brute_unwrap(phi_w, mask, **kwargs)
        nr = np.round((phi_u - phi_w) / (2 * np.pi))

        if venc:
            phi_u *= venc / np.pi
        if full:
            return np.ma.getdata(phi_u) * mask, np.ma.getdata(phi_u) * mask
        else:
            return np.ma.getdata(phi_u) * mask

    elif mode == 'gc3D':
        phi_u = np.zeros(phi_w.shape)
        phi_wrapped = np.array(phi_w, copy=True)
        if type(mask).__module__ == np.__name__:
            try:
                if mask.shape == phi_w.shape:
                    pass
            except:
                raise Exception('mask and to_unwrap shapes must match')

        for time in tqdm(range(phi_u.shape[-1]), disable=not verbose, leave=False, desc="Unwrapping..."):
            phi_u[..., time] = gc3D_unwrap(phi_w[..., time], mask[..., time], **kwargs)
        nr = np.round((phi_u - phi_wrapped) / (2 * np.pi))
        if tfc:
            phi_u = total_field_correction(phi_u, mask)
        nr = np.rint((phi_u - phi_wrapped) / (2 * np.pi))
        if venc:
            phi_u *= venc / np.pi
        if full:
            return np.ma.getdata(phi_u) * mask, np.ma.getdata(nr) * mask
        else:
            return np.ma.getdata(phi_u) * mask

    elif mode == 'gc4D':
        phi_u = np.zeros(phi_w.shape)
        if type(mask).__module__ == np.__name__:
            try:
                if mask.shape == phi_w.shape:
                    pass
            except:
                raise Exception('mask and to_unwrap shapes must match')

        for time in tqdm(range(1), disable=not verbose, leave=False, desc="Unwrapping..."):
            phi_u = gc4D_unwrap(phi_w, mask, **kwargs)
        nr = np.round((phi_u - phi_w) / (2 * np.pi))

        if tfc:
            phi_u = total_field_correction(phi_u, mask)
        if venc:
            phi_u *= venc / np.pi
        if full:
            return np.ma.getdata(phi_u) * mask, np.ma.getdata(nr) * mask
        else:
            return np.ma.getdata(phi_u) * mask

    else:
        raise ValueError("Input mode must be either 3D or 4D")


def unwrap_phase(
    phase_wrapped: np.ndarray,
    mask: Optional[np.ndarray],
    venc,
    method: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    device: str = "auto",
    progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    backend_weightmask: Optional[np.ndarray] = None,
    backend_center_confidence: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    method_token = str(method or "none").strip()
    if method_token.lower() == "none":
        raise ValueError("phase unwrapping method is disabled")
    method_token = _canonical_method(method_token)
    if method_token not in METHODS[1:]:
        raise ValueError(
            f"unsupported phase unwrapping method: {method}; choose gc3D, lap4D, nprs, pudip, or gust"
        )

    phase = _as_phase_xyz_t3(phase_wrapped)
    x, y, z, t, _ = phase.shape
    mask4 = _as_mask_xyz_t(mask, (x, y, z, t))
    backend_weight = mask4 if backend_weightmask is None else _as_mask_or_weight_xyz_t(
        backend_weightmask, (x, y, z, t), name="backend weight mask"
    )
    if not np.any(mask4):
        flow_wrapped = phase * _coerce_venc(venc).reshape((1, 1, 1, 1, 3)) / np.pi
        return {
            "flow_unwrapped": flow_wrapped.copy(), "flow_wrapped": flow_wrapped,
            "phase_unwrapped": phase.copy(), "wrap_count": np.zeros_like(phase, dtype=np.int16),
            "wrap_mask": np.zeros_like(phase, dtype=bool), "mask_used": mask4,
            "method": method_token, "device": "cpu", "elapsed_sec": 0.0,
            "statistics": {"evaluated_voxels": 0, "wrapped_voxels_any": 0, "max_abs_k": 0, "per_component": []},
        }
    venc3 = _coerce_venc(venc)
    cfg = dict(params or {})
    cfg.setdefault("tfc", True)
    cfg.setdefault("lap4d_ts", 2.0)
    cfg.setdefault("nprs_upsampling_factor", 2)
    cfg.setdefault("nprs_pi_unwrap", True)
    cfg.setdefault("nprs_auto_crop", True)
    cfg.setdefault("backend_params", {})
    started = time.perf_counter()
    phase_unwrapped = np.empty_like(phase, dtype=np.float32)
    wrap_count = np.zeros_like(phase, dtype=np.int16)
    used_device = "cpu"
    backend_metadata: Dict[str, Any] = {}
    gpu_device = _resolve_gpu_device(device)
    if method_token in {"pudip", "gust"}:
        if progress_callback is not None:
            progress_callback({
                "stage": "phase_unwrap_backend",
                "current": 0,
                "total": 1,
                "message": f"Running {method_token.upper()}-Flow phase unwrapping",
            })
        if method_token == "pudip":
            phase_unwrapped, used_device, backend_metadata = _pudip_unwrap(
                phase, backend_weight, venc3, cfg, device,
            )
        else:
            phase_unwrapped, used_device, backend_metadata = _gust_unwrap(
                phase, backend_weight, venc3, cfg, device,
                center_confidence=backend_center_confidence,
            )
        wrap_count = np.rint((phase_unwrapped - phase) / (2.0 * np.pi)).astype(np.int16)
    if method_token == "gc3D" and importlib.util.find_spec("maxflow") is None:
        raise RuntimeError("gc3D requires PyMaxflow; install it or choose lap4D/nprs")

    for component in range(3) if method_token not in {"pudip", "gust"} else ():
        if progress_callback is not None:
            progress_callback({"stage": "phase_unwrap_component", "current": component, "total": 3,
                               "message": f"Unwrapping phase component {component + 1}/3 ({method_token})"})
        phi = np.asarray(phase[..., component], dtype=np.float32)
        if method_token == "lap4D" and gpu_device:
            unwrapped, nr = _lap4d_gpu(phi, mask4, ts=float(cfg["lap4d_ts"]), device=gpu_device,
                                      tfc=bool(cfg["tfc"]))
            used_device = gpu_device
        elif method_token == "gc3D" and gpu_device:
            unwrapped = np.empty_like(phi, dtype=np.float64)
            for time_index in range(t):
                unwrapped[..., time_index] = _gc3d_unwrap_torch(
                    phi[..., time_index], mask4[..., time_index], gpu_device
                )
            nr = np.round((np.asarray(unwrapped) - phi) / (2.0 * np.pi)).astype(np.int16)
            if bool(cfg["tfc"]):
                from .backends import total_field_correction

                unwrapped = total_field_correction(np.asarray(unwrapped, dtype=np.float32), mask4)
            used_device = f"{gpu_device}:graph"
        elif method_token == "nprs" and gpu_device and int(cfg["nprs_upsampling_factor"]) > 1:
            unwrapped = np.empty_like(phi, dtype=np.float32)
            for time_index in range(t):
                unwrapped[..., time_index] = _nprs_gpu_fft(
                    phi[..., time_index],
                    mask4[..., time_index],
                    upsampling_factor=int(cfg["nprs_upsampling_factor"]),
                    pi_unwrap=bool(cfg["nprs_pi_unwrap"]),
                    auto_crop=bool(cfg["nprs_auto_crop"]),
                    device=gpu_device,
                )
            nr = np.round((np.asarray(unwrapped) - phi) / (2.0 * np.pi)).astype(np.int16)
            if bool(cfg["tfc"]):
                from .backends import total_field_correction

                unwrapped = total_field_correction(np.asarray(unwrapped, dtype=np.float32), mask4)
            used_device = f"{gpu_device}:fft"
        else:
            kwargs: Dict[str, Any] = {"tfc": bool(cfg["tfc"]), "verbose": False}
            if method_token == "lap4D":
                kwargs["ts"] = float(cfg["lap4d_ts"])
            elif method_token == "nprs":
                kwargs.update({
                    "upsampling_factor": max(1, int(cfg["nprs_upsampling_factor"])),
                    "pi_unwrap": bool(cfg["nprs_pi_unwrap"]),
                    "auto_crop": bool(cfg["nprs_auto_crop"]),
                })
            unwrapped, nr = unwrap_data(
                np.array(phi, copy=True),
                mode=method_token,
                venc=None,
                full=True,
                mask=mask4,
                **kwargs,
            )
        phase_unwrapped[..., component] = np.asarray(unwrapped, dtype=np.float32)
        wrap_count[..., component] = np.asarray(nr, dtype=np.int16)

    evaluated = mask4[..., None]
    phase_unwrapped = np.where(evaluated, phase_unwrapped, phase)
    wraps = np.rint((phase_unwrapped - phase) / (2.0 * np.pi))
    wrap_count = np.where(evaluated & np.isfinite(wraps), wraps, 0).astype(np.int16)
    wrap_mask = (np.abs(wrap_count) > 0) & evaluated
    flow_unwrapped = phase_unwrapped * venc3.reshape((1, 1, 1, 1, 3)) / np.pi
    flow_wrapped = phase * venc3.reshape((1, 1, 1, 1, 3)) / np.pi
    per_component = []
    for component in range(3):
        values = wrap_count[..., component][wrap_mask[..., component]]
        per_component.append({
            "component": int(component),
            "wrapped_voxels": int(values.size),
            "fraction_of_mask": float(values.size / max(1, int(np.count_nonzero(mask4)))),
            "min_k": int(values.min()) if values.size else 0,
            "max_k": int(values.max()) if values.size else 0,
            "phases": [int(i) for i in np.unique(np.where(wrap_mask[..., component])[3])],
        })
    return {
        "flow_unwrapped": np.asarray(flow_unwrapped, dtype=np.float32),
        "flow_wrapped": np.asarray(flow_wrapped, dtype=np.float32),
        "phase_unwrapped": np.asarray(phase_unwrapped, dtype=np.float32),
        "wrap_count": wrap_count,
        "wrap_mask": wrap_mask,
        "mask_used": mask4,
        "method": method_token,
        "device": used_device,
        "elapsed_sec": float(time.perf_counter() - started),
        "backend_metadata": backend_metadata,
        "temporal_alignment_rule": "normalized_valid_phase_mean_v2",
        "diagnostic_rule": "final_phase_round_v2",
        "odd_axis_policy": "full_axes",
        "statistics": {
            "evaluated_voxels": int(np.count_nonzero(mask4)),
            "wrapped_voxels_any": int(np.count_nonzero(np.any(wrap_mask, axis=-1))),
            "max_abs_k": int(np.max(np.abs(wrap_count))) if wrap_count.size else 0,
            "per_component": per_component,
        },
    }
