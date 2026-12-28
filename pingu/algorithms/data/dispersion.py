import numpy as np

from pingu.runtime.tasks import check_cancelled


def encoding_qc(image, segmentation=None):
    a = image.reshape(-1, image.shape[-1])
    mask = None
    if segmentation is not None:
        mask = np.asarray(segmentation)
        if mask.ndim == 3:
            mask = mask[..., None]
        if mask.shape[:3] != image.shape[:3] or mask.shape[3] not in (1, image.shape[3]):
            mask = None
        elif not np.any(mask):
            mask = None
    counts = np.zeros(a.shape[-1]-1, dtype=np.int64)
    changed = np.zeros_like(counts)
    total = 0
    for start in range(0, len(a), 131072):
        check_cancelled()
        block = a[start:start+131072]
        if mask is not None:
            idx = np.arange(start, start+len(block))
            block = block[mask.reshape(-1)[idx if mask.shape[3] > 1 else idx//image.shape[3]] > 0]
        z = np.abs(block)
        total += len(z)
        ok = np.isfinite(z) & (z > 0)
        valid = ok[:, :1] & ok[:, 1:]
        counts += valid.sum(0)
        changed += (valid & (np.abs(z[:, 1:]-z[:, :1]) > 1e-5*z[:, :1])).sum(0)
    reason = ""
    if np.any(counts == 0):
        reason = "no valid reference/encoding pairs"
    elif np.any(changed <= counts * .001):
        reason = "shared magnitude or missing encoding attenuation"
    return dict(valid=not reason, reason=reason, samples=total, positive_pairs=counts.tolist(),
                changed_pairs=changed.tolist(), scope="segmentation" if mask is not None else "image")


def estimate_sigma(image, venc, *, estimator="auto", noise_sigma=0.):
    n = (image.shape[-1]-1)//3
    venc = np.broadcast_to(np.asarray(venc, float).reshape(-1), (3*n,)).reshape(n, 3)
    if n not in (1, 2) or np.any(venc <= 0) or not np.isfinite(venc).all():
        raise ValueError("Expected positive direction-specific VENC values.")
    if noise_sigma < 0 or not np.isfinite(noise_sigma):
        raise ValueError("Invalid noise standard deviation.")
    if estimator == "auto":
        estimator = "ratio" if n == 1 else "joint"
    if estimator not in ("ratio", "joint", "bayesian") or (estimator == "ratio") != (n == 1):
        raise ValueError("Ratio requires one VENC and joint estimators require two.")
    if estimator == "bayesian" and not noise_sigma:
        raise ValueError("Bayesian IVSD requires a measured noise standard deviation.")
    a = image.reshape(-1, image.shape[-1])
    out = np.full((len(a), 3), np.nan, np.float32)
    k2 = (np.pi/venc)**2
    for start in range(0, len(a), 8192 if estimator == "bayesian" else 131072):
        check_cancelled()
        z = np.abs(a[start:start+(8192 if estimator == "bayesian" else 131072)]).astype(float)
        if noise_sigma and estimator != "bayesian":
            z = np.sqrt(np.maximum(z*z-2*noise_sigma**2, 0))
        valid = (np.isfinite(z) & (z > 0)).all(axis=1)
        if not valid.any():
            continue
        ref = z[valid, :1]
        enc = z[valid, 1:].reshape(-1, n, 3)
        if estimator == "bayesian":
            for axis in range(3):
                grid = np.linspace(0, venc[:, axis].max(), 161)
                model = np.exp(-.5*k2[:, axis, None]*grid**2)
                logp = sum(-.5*((enc[:, j, axis, None]-ref*model[j])/noise_sigma)**2 for j in range(n))
                weights = np.exp(logp-logp.max(axis=1, keepdims=True))
                out[start+np.flatnonzero(valid), axis] = (weights @ grid)/weights.sum(axis=1)
        else:
            weight = enc**2
            attenuation = -2*np.log(enc/ref[:, :, None])
            var = (weight*k2*attenuation).sum(1)/(weight*k2**2).sum(1)
            out[start+np.flatnonzero(valid)] = np.sqrt(np.maximum(0, var))
    return out.reshape(image.shape[:-1]+(3,))


def tke_sources(ws, *, compute=False):
    dp, meta = ws.derived_params, ws.input_state.metadata
    source = dp.tke_source
    if source not in ("auto", "embedded", "sigma", "complex"):
        raise ValueError("Unknown TKE source")
    if source in ("auto", "embedded") and ws.source_tke_array is not None:
        return ws.source_tke_array, None
    complex_input = ws.input_state.capabilities.has_complex_source
    if (source == "embedded" or (source == "complex" and not complex_input)
            or (source == "sigma" and complex_input) or ws.source_sigma is None
            or not meta.get("encoding_qc", {}).get("valid", True)):
        return None, None
    if not complex_input or not compute or (dp.tke_estimator == "auto" and not dp.tke_noise_sigma):
        return None, ws.source_sigma
    from .h5_loader import _resolve_h5_data_group, _find_h5_dataset, _reorient_component_abs
    import h5py
    with h5py.File(ws.paths.flow_path, "r") as f:
        group, _ = _resolve_h5_data_group(f, source_group=ws.input_state.source_group)
        ds = _find_h5_dataset(group, "img_complex", "img")
        if ds is None or not np.issubdtype(ds.dtype, np.complexfloating):
            raise ValueError("Original complex H5 encodings are required.")
        sigma = estimate_sigma(ds[...], meta["encoding_venc"], estimator=dp.tke_estimator,
                               noise_sigma=dp.tke_noise_sigma)
    target = ("LR", "AP", "FH")
    return None, _reorient_component_abs(sigma, meta["spatial_order_raw"], target,
                                        meta["venc_order_raw"], target)
