import numpy as np
from .velocity import _split_dual_venc_triplets
from pingu.io.labels import checked_labels, label_time_view
from pingu.case_types import LoadedCase, LoaderCapabilities


def _axis_pair(a):
    mp = {
        "LR": ("LR", "RL"), "RL": ("LR", "RL"),
        "AP": ("AP", "PA"), "PA": ("AP", "PA"),
        "HF": ("HF", "FH"), "FH": ("HF", "FH"),
    }
    a = a.upper()
    if a not in mp:
        raise ValueError(a)
    return mp[a][0]


def _need_flip(curr_label, target_label):
    c, t = curr_label.upper(), target_label.upper()
    if _axis_pair(c) != _axis_pair(t):
        raise ValueError(f"{c} vs {t}")
    return c != t


def _permute_spatial(arr, curr_order, target_order, spatial_axes=(0, 1, 2)):
    curr_order = [x.upper() for x in curr_order]
    target_order = [x.upper() for x in target_order]
    cb = [_axis_pair(x) for x in curr_order]
    tb = [_axis_pair(x) for x in target_order]
    src_pos = [cb.index(x) for x in tb]
    axes = list(range(arr.ndim))
    new_spatial = [spatial_axes[p] for p in src_pos]
    for k, ax in enumerate(spatial_axes):
        axes[ax] = new_spatial[k]
    return np.transpose(arr, axes), src_pos


def _flip_axes(arr, axes_to_flip):
    for ax in axes_to_flip:
        arr = np.flip(arr, axis=ax)
    return arr


def reorient(mag, flow, segmask, venc, resolution, spatial_order, venc_order,
             target_spatial_order, target_venc_order, return_velocity=False, normalize_mag=True):
    spatial_order = [s.upper() for s in spatial_order]
    venc_order = [v.upper() for v in venc_order]
    target_spatial_order = [s.upper() for s in target_spatial_order]
    target_venc_order = [v.upper() for v in target_venc_order]
    resolution = np.asarray(resolution, dtype=np.float32)
    venc = np.asarray(venc, dtype=np.float32)
    if venc.ndim == 0:
        venc = np.full(3, float(venc), dtype=np.float32)

    mag_r, src_pos_mag = _permute_spatial(mag, spatial_order, target_spatial_order, spatial_axes=(0, 1, 2))
    flow_r, src_pos_flow = _permute_spatial(flow, spatial_order, target_spatial_order, spatial_axes=(0, 1, 2))
    seg_r, src_pos_seg = _permute_spatial(segmask, spatial_order, target_spatial_order, spatial_axes=(0, 1, 2))

    cb = [_axis_pair(s) for s in spatial_order]
    tb = [_axis_pair(s) for s in target_spatial_order]
    res_perm = np.array([cb.index(x) for x in tb], dtype=int)
    resolution_r = resolution[res_perm]

    flip_mag = [i for i in range(3) if _need_flip(spatial_order[src_pos_mag[i]], target_spatial_order[i])]
    flip_flow = [i for i in range(3) if _need_flip(spatial_order[src_pos_flow[i]], target_spatial_order[i])]
    flip_seg = [i for i in range(3) if _need_flip(spatial_order[src_pos_seg[i]], target_spatial_order[i])]
    mag_r = _flip_axes(mag_r, flip_mag)
    flow_r = _flip_axes(flow_r, flip_flow)
    seg_r = _flip_axes(seg_r, flip_seg)

    vb = [_axis_pair(v) for v in venc_order]
    tb2 = [_axis_pair(v) for v in target_venc_order]
    comp_perm = np.array([vb.index(x) for x in tb2], dtype=int)

    venc_r = venc[comp_perm]

    sign3 = np.array([(-1.0 if _need_flip(venc_order[comp_perm[i]], target_venc_order[i]) else 1.0)
                      for i in range(3)], dtype=np.float32)
    oriented = np.empty(flow_r.shape[:-1] + (3,), dtype=np.result_type(flow_r.dtype, sign3.dtype))
    for target, source in enumerate(comp_perm):
        np.multiply(flow_r[..., source], sign3[target], out=oriented[..., target])
    flow_r = oriented

    if return_velocity:
        venc_shape = (1,) * (flow_r.ndim - 1) + (int(venc_r.shape[0]),)
        flow_r /= np.pi
        flow_r *= venc_r.reshape(venc_shape)

    if normalize_mag:
        mag_max = np.max(np.abs(mag_r))
        if mag_max > 0:
            mag_r = mag_r / mag_max

    return flow_r, mag_r, seg_r, venc_r, resolution_r


def _reorient_spatial_only(arr, spatial_order, target_spatial_order):
    arr_r, src_pos = _permute_spatial(arr, spatial_order, target_spatial_order, spatial_axes=(0, 1, 2))
    flip_axes = [i for i in range(3) if _need_flip(spatial_order[src_pos[i]], target_spatial_order[i])]
    return _flip_axes(arr_r, flip_axes)


def _reorient_component_abs(arr, spatial_order, target_spatial_order, venc_order, target_venc_order):
    spatial_order = [s.upper() for s in spatial_order]
    venc_order = [v.upper() for v in venc_order]
    target_spatial_order = [s.upper() for s in target_spatial_order]
    target_venc_order = [v.upper() for v in target_venc_order]

    arr_r, src_pos = _permute_spatial(arr, spatial_order, target_spatial_order, spatial_axes=(0, 1, 2))
    flip_axes = [i for i in range(3) if _need_flip(spatial_order[src_pos[i]], target_spatial_order[i])]
    arr_r = _flip_axes(arr_r, flip_axes)

    vb = [_axis_pair(v) for v in venc_order]
    tb = [_axis_pair(v) for v in target_venc_order]
    comp_perm = np.array([vb.index(x) for x in tb], dtype=int)

    return arr_r[..., comp_perm]


def _reorient_component_signed(arr, spatial_order, target_spatial_order, venc_order, target_venc_order):
    spatial_order = [s.upper() for s in spatial_order]
    venc_order = [v.upper() for v in venc_order]
    target_venc_order = [v.upper() for v in target_venc_order]
    arr_r = _reorient_component_abs(
        arr,
        spatial_order=spatial_order,
        target_spatial_order=target_spatial_order,
        venc_order=venc_order,
        target_venc_order=target_venc_order,
    )
    vb = [_axis_pair(v) for v in venc_order]
    tb = [_axis_pair(v) for v in target_venc_order]
    comp_perm = np.array([vb.index(axis) for axis in tb], dtype=int)
    sign = np.array(
        [(-1.0 if _need_flip(venc_order[comp_perm[i]], target_venc_order[i]) else 1.0) for i in range(3)],
        dtype=np.float32,
    )
    return np.asarray(arr_r, dtype=np.float32) * sign.reshape((1,) * (arr_r.ndim - 1) + (3,))


def _reorient_real_valued_fields(
    *,
    mag,
    flow,
    segmask,
    sigma,
    tke_array,
    venc,
    resolution,
    spatial_order,
    venc_order,
    target_spatial_order,
    target_venc_order,
    return_velocity=False,
):
    segmask_for_reorient = segmask if segmask is not None else np.zeros((1, 1, 1), dtype=np.int16)
    flow_r, mag_r, seg_r, venc_r, resolution_r = reorient(
        mag,
        flow,
        segmask_for_reorient,
        venc=venc,
        resolution=resolution,
        spatial_order=spatial_order,
        venc_order=venc_order,
        target_spatial_order=target_spatial_order,
        target_venc_order=target_venc_order,
        return_velocity=return_velocity,
        normalize_mag=False,
    )
    sigma_r = None
    if sigma is not None:
        sigma_r = _reorient_component_abs(
            sigma,
            spatial_order=spatial_order,
            target_spatial_order=target_spatial_order,
            venc_order=venc_order,
            target_venc_order=target_venc_order,
        ).astype(np.float32)
    tke_r = None
    if tke_array is not None:
        tke_r = _reorient_spatial_only(
            tke_array,
            spatial_order=spatial_order,
            target_spatial_order=target_spatial_order,
        ).astype(np.float32)
    return flow_r, mag_r, (seg_r if segmask is not None else None), venc_r, resolution_r, sigma_r, tke_r


def normalize_input_parameters(parameters):
    parameters = dict(parameters or {})
    unknown = parameters.keys() - {"resolution", "venc", "spatial_order", "venc_order"}
    if unknown:
        raise ValueError(f"Unknown input parameters: {sorted(unknown)}")
    result = {}
    for name, value in parameters.items():
        if isinstance(value, str):
            value = value.replace(";", ",").split(",")
        if name in {"resolution", "venc"}:
            values = np.asarray(value, dtype=float).reshape(-1)
            if values.size == 1:
                values = np.repeat(values, 3)
            if values.size != 3 or not np.all(np.isfinite(values)) or np.any(values <= 0):
                raise ValueError(f"{name} requires three positive finite values (LR, AP, FH)")
            result[name] = values.tolist()
        else:
            values = [str(item).strip().upper() for item in value]
            if len(values) != 3 or {_axis_pair(item) for item in values} != {"LR", "AP", "HF"}:
                raise ValueError(f"{name} requires one LR/RL, one AP/PA and one FH/HF direction")
            result[name] = values
    return result


def apply_input_parameters(parameters, resolution, venc, spatial_order, venc_order, dual_venc_mode):
    spatial_order = parameters.get("spatial_order", spatial_order)
    venc_order = parameters.get("venc_order", venc_order)
    target_pairs = ["LR", "AP", "HF"]
    if "resolution" in parameters:
        indices = [target_pairs.index(_axis_pair(axis)) for axis in spatial_order]
        resolution = np.asarray(parameters["resolution"], dtype=float)[indices]
    if "venc" in parameters:
        indices = [target_pairs.index(_axis_pair(axis)) for axis in venc_order]
        requested = np.asarray(parameters["venc"], dtype=float)[indices]
        if np.asarray(venc).size == 6:
            low, high, _low_index, _high_index = _split_dual_venc_triplets(venc)
            reference = low if dual_venc_mode == "lv" else high
            venc = np.asarray(venc, dtype=float).reshape(2, 3) * (requested / reference)
            venc = venc.reshape(6)
        else:
            venc = requested
    return resolution, venc, spatial_order, venc_order


def _flow_looks_like_phase_radians(flow, venc):
    flow = np.asarray(flow, dtype=np.float32)
    if flow.size == 0:
        return False
    finite = np.isfinite(flow)
    if not np.any(finite):
        return False

    venc = np.asarray(venc, dtype=np.float32)
    if venc.ndim == 0:
        venc = np.full(3, float(venc), dtype=np.float32)
    venc_abs = np.abs(venc[np.isfinite(venc)])
    if venc_abs.size == 0:
        return False
    if float(np.max(venc_abs)) <= float(np.pi) * 1.25:
        return False

    peak_abs = float(np.max(np.abs(flow[finite])))
    return float(np.pi) * 0.75 <= peak_abs <= float(np.pi) * 1.25


def _normalize_real_img_layout(img):
    img = np.asarray(img)
    if img.ndim != 5 or int(img.shape[-1]) != 4:
        raise ValueError(
            f"real-valued img must use XYZTV layout with V=4 (channels last), got {img.shape}"
        )
    return np.ascontiguousarray(img)


def _ensure_flow_mag_time(flow, mag):
    flow = np.asarray(flow)
    mag = np.asarray(mag)
    if flow.ndim == 4 and flow.shape[-1] == 3:
        flow = flow[..., np.newaxis, :]
    if flow.ndim != 5 or flow.shape[-1] != 3:
        raise ValueError(f"flow must be XYZTV or XYZV with 3 components, got {flow.shape}")
    nt = int(flow.shape[3])
    if mag.ndim == 3:
        mag = np.repeat(mag[..., np.newaxis], nt, axis=3)
    elif mag.ndim != 4:
        raise ValueError(f"mag must be XYZT or XYZ, got {mag.shape}")
    elif mag.shape[3] == 1 and nt != 1:
        mag = np.repeat(mag, nt, axis=3)
    elif mag.shape[3] != nt:
        raise ValueError(f"mag time dimension {mag.shape[3]} does not match flow {nt}")
    return (
        np.ascontiguousarray(flow, dtype=np.float32),
        np.ascontiguousarray(mag, dtype=np.float32),
    )


def _ensure_optional_time_volume(arr, nt, name, dtype):
    if arr is None:
        return None
    arr = np.asarray(arr)
    if arr.ndim == 3:
        arr = np.repeat(arr[..., np.newaxis], nt, axis=3)
    elif arr.ndim == 4 and arr.shape[3] == 1 and nt > 1:
        arr = np.repeat(arr, nt, axis=3)
    elif arr.ndim != 4:
        raise ValueError(f"{name} must be XYZT or XYZ, got {arr.shape}")
    if arr.shape[3] != nt:
        if arr.shape[3] == 1:
            arr = np.repeat(arr, nt, axis=3)
        else:
            raise ValueError(f"{name} time dimension {arr.shape[3]} does not match flow {nt}")
    return np.ascontiguousarray(arr, dtype=dtype)


def _ensure_optional_sigma_time(sigma, nt):
    if sigma is None:
        return None
    sigma = np.asarray(sigma)
    if sigma.ndim == 4 and sigma.shape[-1] == 3:
        sigma = sigma[..., np.newaxis, :]
    elif sigma.ndim != 5 or sigma.shape[-1] != 3:
        raise ValueError(f"sigma must be XYZTV or XYZV with 3 components, got {sigma.shape}")
    if sigma.shape[3] != nt:
        if sigma.shape[3] == 1:
            sigma = np.repeat(sigma, nt, axis=3)
        else:
            raise ValueError(f"sigma time dimension {sigma.shape[3]} does not match flow {nt}")
    return np.ascontiguousarray(sigma, dtype=np.float32)


def normalize_loaded_case(
    *,
    flow,
    mag,
    resolution,
    origin,
    venc,
    rr,
    segmentation=None,
    tke_array=None,
    sigma=None,
    correction=None,
    correction_high=None,
    phase_wrapped=None,
    phase_wrapped_high=None,
    flow_low=None,
    flow_high=None,
    metadata=None,
    source_format="",
    source_group=None,
    capabilities=None,
):
    flow_out, mag_out = _ensure_flow_mag_time(flow, mag)
    nt = int(flow_out.shape[3])
    seg_out = None
    if segmentation is not None:
        labels = checked_labels(segmentation)
        if labels.shape[:3] != flow_out.shape[:3]:
            raise ValueError(f'Segmentation spatial shape {labels.shape[:3]} does not match flow {flow_out.shape[:3]}')
        if labels.ndim == 4 and labels.shape[3] not in (1, nt):
            raise ValueError(f'Segmentation has {labels.shape[3]} phases, expected 1 or {nt}')
        seg_out = label_time_view(labels, nt, copy=False)
    tke_out = _ensure_optional_time_volume(tke_array, nt, "tke_array", np.float32)
    sigma_out = _ensure_optional_sigma_time(sigma, nt)
    correction_out = _ensure_optional_sigma_time(correction, nt)
    correction_high_out = _ensure_optional_sigma_time(correction_high, nt)
    phase_wrapped_out = _ensure_optional_sigma_time(phase_wrapped, nt)
    phase_wrapped_high_out = _ensure_optional_sigma_time(phase_wrapped_high, nt)
    if capabilities is None:
        capabilities = LoaderCapabilities(
            has_segmentation=seg_out is not None,
            has_tke=tke_out is not None,
            has_complex_source=False,
            supports_wss=False,
            supports_plane_metrics=False,
            has_wrapped_phase=phase_wrapped_out is not None,
            supports_phase_unwrap=phase_wrapped_out is not None,
        )
    else:
        capabilities = LoaderCapabilities(
            has_segmentation=bool(capabilities.has_segmentation),
            has_tke=bool(capabilities.has_tke),
            has_complex_source=bool(capabilities.has_complex_source),
            supports_wss=bool(capabilities.supports_wss),
            supports_plane_metrics=bool(capabilities.supports_plane_metrics),
            has_wrapped_phase=bool(getattr(capabilities, "has_wrapped_phase", False)),
            supports_phase_unwrap=bool(getattr(capabilities, "supports_phase_unwrap", False)),
        )
    capabilities.has_tke = bool(capabilities.has_tke or tke_out is not None)
    capabilities.has_wrapped_phase = bool(capabilities.has_wrapped_phase or phase_wrapped_out is not None)
    capabilities.supports_phase_unwrap = bool(capabilities.supports_phase_unwrap or phase_wrapped_out is not None)

    resolution = np.asarray(resolution, dtype=float).reshape(-1)
    if resolution.size == 1:
        resolution = np.repeat(resolution, 3)
    origin = np.asarray(origin, dtype=float).reshape(-1)
    if origin.size == 1:
        origin = np.repeat(origin, 3)
    venc = np.asarray(venc, dtype=float).reshape(-1)
    if venc.size == 1:
        venc = np.repeat(venc, 3)

    return LoadedCase(
        flow=flow_out,
        mag=mag_out,
        segmentation=seg_out,
        resolution=np.asarray(resolution[:3], dtype=float).reshape(3),
        origin=np.asarray(origin[:3], dtype=float).reshape(3),
        venc=np.asarray(venc[:3], dtype=float).reshape(3),
        rr=float(rr),
        sigma=sigma_out,
        correction=correction_out,
        correction_high=correction_high_out,
        phase_wrapped=phase_wrapped_out,
        phase_wrapped_high=phase_wrapped_high_out,
        flow_low=_ensure_optional_sigma_time(flow_low, nt),
        flow_high=_ensure_optional_sigma_time(flow_high, nt),
        tke_array=tke_out,
        metadata=dict(metadata or {}),
        source_format=str(source_format or ""),
        source_group=source_group,
        capabilities=capabilities,
    )
