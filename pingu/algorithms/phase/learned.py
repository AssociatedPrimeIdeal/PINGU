from __future__ import annotations

import numpy as np
from typing import Any, Dict, Optional
from .backends import (
    _backend_spacing,
    _backend_weight_mask,
    _deep_backend_params,
    _backend_device,
    _load_external_backend,
)


def _gust_unwrap(
    phase: np.ndarray,
    weightmask: np.ndarray,
    venc: np.ndarray,
    config: Dict[str, Any],
    device: str,
    *,
    center_confidence: Optional[np.ndarray] = None,
):
    module = _load_external_backend("gustflow")
    backend = _deep_backend_params(config, "gust")
    resolved_device = _backend_device(device, require_cuda=True)
    wrapped = np.transpose(phase, (4, 3, 0, 1, 2))
    weight = _backend_weight_mask(weightmask, phase.shape)
    confidence = backend.get("center_confidence") if center_confidence is None else center_confidence
    if confidence is None:
        confidence = np.any(weightmask, axis=3).astype(np.float32)
    confidence = np.asarray(confidence, dtype=np.float32)
    if confidence.shape != phase.shape[:3]:
        raise ValueError(
            f"GUST-Flow center_confidence must have shape {phase.shape[:3]}, got {confidence.shape}"
        )
    runner = module.GUSTFlow(
        venc=venc,
        voxel_spacing=_backend_spacing(backend.get("voxel_spacing")),
        num_primitives=int(backend.get("num_primitives", 8192)),
        num_iter=int(backend.get("num_iter", 1000)),
        lr=float(backend.get("lr", 0.03)),
        device=resolved_device,
        seed=int(backend.get("seed", 314159)),
    )
    try:
        result = runner.fit(wrapped, weight, center_confidence=confidence)
    except Exception as exc:
        detail = str(exc).strip() or type(exc).__name__
        lowered = detail.lower()
        if "out of memory" in lowered or "cuda" in lowered or "cupy" in lowered:
            raise RuntimeError(
                "GUST-Flow CUDA execution failed (usually insufficient VRAM or an "
                "incompatible CUDA/CuPy/PyTorch build). Try Lap4D, reduce the input "
                "volume, or run GUST-Flow in a matching CUDA environment. "
                f"Original error: {detail}"
            ) from exc
        raise RuntimeError(f"GUST-Flow failed: {detail}") from exc
    recovered = getattr(result, "recovered", result)
    if hasattr(recovered, "detach"):
        recovered = recovered.detach().cpu().numpy()
    recovered = np.asarray(recovered, dtype=np.float32)
    if recovered.shape != wrapped.shape:
        raise ValueError(f"GUST-Flow returned {recovered.shape}, expected {wrapped.shape}")
    phase_unwrapped = np.transpose(
        recovered * np.pi / venc.reshape(3, 1, 1, 1, 1),
        (2, 3, 4, 1, 0),
    )
    return phase_unwrapped, resolved_device, {"iterations": int(backend.get("num_iter", 1000))}


def _pudip_unwrap(phase: np.ndarray, weightmask: np.ndarray, venc: np.ndarray, config: Dict[str, Any], device: str):
    module = _load_external_backend("pudipflow")
    backend = _deep_backend_params(config, "pudip")
    resolved_device = _backend_device(device)
    wrapped = np.transpose(phase, (4, 3, 0, 1, 2))
    weight = _backend_weight_mask(weightmask, phase.shape)
    kwargs = {
        "venc": venc,
        "level": int(backend.get("level", 4)),
        "features": int(backend.get("features", 128)),
        "input_depth": int(backend.get("input_depth", 128)),
        "lr": float(backend.get("lr", 1e-3)),
        "num_iter": int(backend.get("num_iter", 1000)),
        "tv_weights": tuple(float(v) for v in backend.get("tv_weights", (1.0, 1.0, 1.0, 1.0))),
        "loss_type": str(backend.get("loss_type", "l1")),
        "device": resolved_device,
        "lr_scheduler": str(backend.get("lr_scheduler", "cosine")),
        "div_weight": float(backend.get("div_weight", 0.0)),
        "spacing": _backend_spacing(backend.get("spacing")),
        "reshape_mode": str(backend.get("reshape_mode", "bt_as_channel")),
    }
    runner = module.PUDIPFlow(**kwargs)
    recovered, history = runner.run(
        wrapped,
        weight,
        plot=False,
        save_video=False,
    )
    if hasattr(recovered, "detach"):
        recovered = recovered.detach().cpu().numpy()
    recovered = np.asarray(recovered, dtype=np.float32)
    if recovered.shape != wrapped.shape:
        raise ValueError(f"PUDIP-Flow returned {recovered.shape}, expected {wrapped.shape}")
    phase_unwrapped = np.transpose(
        recovered * np.pi / venc.reshape(3, 1, 1, 1, 1),
        (2, 3, 4, 1, 0),
    )
    return phase_unwrapped, resolved_device, {"iterations": int(kwargs["num_iter"]), "history": history}
