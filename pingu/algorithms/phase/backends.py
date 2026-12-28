from __future__ import annotations

import numpy as np
import importlib.util
import importlib
import sys
from typing import Any, Dict, Optional


def total_field_correction(to_unwrap, mask):
    if to_unwrap.ndim != 4:
        raise ValueError("Input array must have 4 dimensions.")
    if to_unwrap.shape != mask.shape:
        raise ValueError("Input array and mask have different shapes.")

    values = np.asarray(to_unwrap)
    weights = np.asarray(mask, dtype=np.float64)
    valid = (weights > 0) & np.isfinite(weights) & np.isfinite(values)
    weights = np.where(valid, weights, 0.0)
    counts = np.sum(weights, axis=(0, 1, 2))
    energy = np.sum(np.where(valid, values, 0.0) * weights, axis=(0, 1, 2))
    means = np.divide(energy, counts, out=np.zeros_like(energy), where=counts > 0)
    shifts = np.zeros(values.shape[-1], dtype=np.float64)
    indices = np.flatnonzero(counts > 0)
    for segment in np.split(indices, np.flatnonzero(np.diff(indices) != 1) + 1):
        if segment.size:
            aligned = np.unwrap(means[segment], discont=np.pi, period=2 * np.pi)
            shifts[segment] = np.rint((aligned - means[segment]) / (2 * np.pi))
    return values + shifts * np.pi * 2


def _backend_spacing(value) -> tuple[float, float, float]:
    arr = np.asarray(value if value is not None else (1.0, 1.0, 1.0), dtype=np.float32).reshape(-1)
    if arr.size == 1:
        arr = np.repeat(arr, 3)
    if arr.size < 3 or not np.all(np.isfinite(arr[:3])) or np.any(arr[:3] <= 0):
        raise ValueError(f"backend voxel spacing must contain three positive values, got {arr.tolist()}")
    return tuple(float(v) for v in arr[:3])


def _backend_weight_mask(mask: np.ndarray, phase_shape) -> np.ndarray:
    x, y, z, t, components = (int(v) for v in phase_shape)
    if components != 3 or tuple(mask.shape) != (x, y, z, t):
        raise ValueError("phase backend mask does not match the phase shape")
    return np.broadcast_to(
        np.transpose(np.asarray(mask, dtype=np.float32), (3, 0, 1, 2))[None, ...],
        (3, t, x, y, z),
    ).copy()


def _deep_backend_params(config: Dict[str, Any], method: str) -> Dict[str, Any]:
    raw = dict(config.get("backend_params") or {})
    params = dict(raw.get(method) or {}) if isinstance(raw.get(method), dict) else {}
    for key, value in raw.items():
        if key != method and not isinstance(value, dict):
            params.setdefault(str(key), value)
    prefix = f"{method}_"
    for key, value in config.items():
        if str(key).startswith(prefix):
            params.setdefault(str(key)[len(prefix):], value)
    return params


def _as_phase_xyz_t3(value: np.ndarray) -> np.ndarray:
    arr = np.asarray(value, dtype=np.float32)
    if arr.ndim != 5 or arr.shape[-1] != 3:
        raise ValueError(f"wrapped phase must have shape XYZTV3, got {arr.shape}")
    return np.ascontiguousarray(arr)


def _as_mask_xyz_t(mask: Optional[np.ndarray], shape_xyz_t) -> np.ndarray:
    x, y, z, t = (int(v) for v in shape_xyz_t)
    if mask is None:
        return np.ones((x, y, z, t), dtype=bool)
    arr = np.asarray(mask)
    if arr.ndim == 3:
        if tuple(arr.shape) != (x, y, z):
            raise ValueError(f"mask shape {arr.shape} does not match {(x, y, z)}")
        arr = np.repeat(arr[..., None], t, axis=3)
    elif arr.ndim == 4:
        if tuple(arr.shape) != (x, y, z, t):
            raise ValueError(f"mask shape {arr.shape} does not match {(x, y, z, t)}")
    else:
        raise ValueError(f"mask must be XYZ or XYZT, got {arr.shape}")
    return np.asarray(arr > 0, dtype=bool)


def _as_mask_or_weight_xyz_t(value: np.ndarray, shape_xyz_t, *, name: str) -> np.ndarray:
    x, y, z, t = (int(v) for v in shape_xyz_t)
    arr = np.asarray(value, dtype=np.float32)
    if arr.ndim == 3:
        if tuple(arr.shape) != (x, y, z):
            raise ValueError(f"{name} shape {arr.shape} does not match {(x, y, z)}")
        arr = np.repeat(arr[..., None], t, axis=3)
    elif arr.ndim != 4 or tuple(arr.shape) != (x, y, z, t):
        raise ValueError(f"{name} must be XYZ or XYZT, got {arr.shape}")
    if not np.all(np.isfinite(arr)) or np.any(arr < 0):
        raise ValueError(f"{name} must contain finite non-negative values")
    return np.ascontiguousarray(arr, dtype=np.float32)


def _coerce_venc(venc) -> np.ndarray:
    arr = np.asarray(venc, dtype=np.float32).reshape(-1)
    if arr.size == 1:
        arr = np.repeat(arr, 3)
    if arr.size < 3 or not np.all(np.isfinite(arr[:3])) or np.any(arr[:3] <= 0):
        raise ValueError(f"venc must contain three positive finite values, got {arr.tolist()}")
    return np.asarray(arr[:3], dtype=np.float32)


METHODS = ("none", "gc3D", "lap4D", "nprs", "pudip", "gust")


_LEARNED_BACKEND_PACKAGES = {"pudip": "pudipflow", "gust": "gustflow"}


_LEARNED_BACKEND_REQUIREMENTS = {
    "pudip": ("torch", "tqdm", "matplotlib"),
    "gust": ("torch", "cupy", "matplotlib"),
}


def _canonical_method(method: str) -> str:
    aliases = {
        "gc3d": "gc3D", "lap4d": "lap4D", "nprs": "nprs",
        "pudip": "pudip", "pudip-flow": "pudip", "pudipflow": "pudip",
        "gust": "gust", "gust-flow": "gust", "gustflow": "gust",
    }
    token = str(method or "none").strip()
    return aliases.get(token.lower(), token)


def mask_sources_for_method(method: str) -> tuple[str, ...]:
    if _canonical_method(method) in {"pudip", "gust"}:
        return ("pcmra_std", "pcmra_mean", "none", "segmask")
    return ("none", "segmask")


def resolve_mask_source(method: str, source: str = "auto") -> str:
    token = str(source or "auto").strip().lower()
    token = {"segmentation": "segmask", "active_segmentation": "segmask", "seg": "segmask",
             "mask": "segmask", "pcmrastd": "pcmra_std", "pcmramean": "pcmra_mean"}.get(token, token)
    allowed = mask_sources_for_method(method)
    if token == "auto":
        return allowed[0]
    if token not in allowed:
        raise ValueError(f"{method} supports mask sources {', '.join(allowed)}; got {source!r}")
    return token


def backend_available(method: str) -> bool:
    token = _canonical_method(method)
    package_name = _LEARNED_BACKEND_PACKAGES.get(token)
    if package_name is None:
        return True
    try:
        package_available = package_name in sys.modules or importlib.util.find_spec(package_name) is not None
        if not package_available:
            return False
        return all(
            dependency in sys.modules or importlib.util.find_spec(dependency) is not None
            for dependency in _LEARNED_BACKEND_REQUIREMENTS[token]
        )
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _load_external_backend(package_name: str):
    try:
        return importlib.import_module(package_name)
    except Exception as exc:
        raise RuntimeError(
            f"{package_name} is unavailable; install the optional phase-unwrapping "
            f"dependencies with pip install .[pu]"
        ) from exc


def _backend_device(device: str, *, require_cuda: bool = False) -> str:
    token = str(device or "auto").strip().lower()
    if token in {"cpu", "none"}:
        if require_cuda:
            raise RuntimeError("the selected phase-unwrapping backend requires CUDA")
        return "cpu"
    try:
        import torch
    except Exception as exc:
        raise RuntimeError("the selected phase-unwrapping backend requires PyTorch") from exc
    has_cuda = bool(torch.cuda.is_available())
    if token in {"cuda", "gpu", "auto"}:
        if has_cuda:
            return "cuda"
        if require_cuda:
            raise RuntimeError("the selected phase-unwrapping backend requires a CUDA device")
        return "cpu"
    if token.startswith("cuda:"):
        if not has_cuda:
            raise RuntimeError(f"requested phase-unwrapping device {device!r}, but CUDA is unavailable")
        return token
    raise ValueError(f"unsupported phase-unwrapping device: {device!r}")


def _resolve_gpu_device(device: str) -> Optional[str]:
    token = str(device or "auto").strip().lower()
    try:
        import torch
    except Exception:
        return None
    if token in {"cpu", "none"}:
        return None
    if token in {"cuda", "gpu", "auto"} and torch.cuda.is_available():
        return "cuda"
    if token.startswith("cuda:") and torch.cuda.is_available():
        return token
    return None
