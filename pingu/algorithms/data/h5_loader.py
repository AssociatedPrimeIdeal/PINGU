import os
import zlib
import numpy as np
import time
import h5py
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from pingu.runtime.tasks import check_cancelled, current_cancellation_token, task_scope
from queue import SimpleQueue
from pingu.case_types import LoaderCapabilities
from .dispersion import encoding_qc, estimate_sigma
from ..phase.background import (
    apply_background_phase_correction_to_complex,
    background_phase_report_for_metadata,
    apply_background_phase_correction_to_mag_flow,
)
from .correction_cache import (
    _progress_prefix,
    _prepare_background_phase_corr_cache,
    _merge_background_phase_cache_report,
    _write_background_phase_corr_cache,
    _loader_correction_config,
)
from .normalization import (
    normalize_loaded_case,
    _reorient_component_signed,
    _reorient_spatial_only,
    reorient,
    apply_input_parameters,
    normalize_input_parameters,
    _flow_looks_like_phase_radians,
    _normalize_real_img_layout,
    _axis_pair,
    _reorient_component_abs,
    _reorient_real_valued_fields,
)
from .velocity import (
    phase_from_complex_encodings,
    _coerce_dual_venc_mode,
    _dual_venc_triplet_ratio,
    _split_dual_venc_triplets,
    _coerce_venc_array,
)
from pingu.io.labels import checked_labels
from pingu.io.grid import GridSpec
from .h5_index import (
    _case_segmentation_dataset,
    _coerce_h5_scalar_float,
    _coerce_h5_text_array,
    _coerce_h5_triplet,
    _discover_h5_data_group_names,
    _find_h5_dataset,
    _find_h5_dataset_from_scopes,
    _read_h5_value_from_scopes,
    _resolve_h5_data_group,
    _stored_patient_grid,
)


def read_compressed_dataset(dataset, max_workers=8, *, dtype=None):
    source_dtype = dataset.dtype
    dtype = source_dtype if dtype is None else np.dtype(dtype)
    if (dataset.chunks is None or dataset.compression != "gzip"
            or dataset.fletcher32 or dataset.scaleoffset is not None
            or dataset.dtype.hasobject or dataset.nbytes < 32 * 1024**2
            or not hasattr(dataset.id, "read_direct_chunk")):
        return dataset[...] if dtype == dataset.dtype else dataset.astype(dtype)[...]
    properties = dataset.id.get_create_plist()
    filters = [properties.get_filter(i)[0] for i in range(properties.get_nfilters())]
    if any(value not in (1, 2) for value in filters):
        return dataset[...] if dtype == dataset.dtype else dataset.astype(dtype)[...]
    chunk_shape, itemsize = dataset.chunks, dataset.dtype.itemsize
    chunk_bytes = int(np.prod(chunk_shape)) * itemsize
    chunks = int(np.prod([(size + step - 1) // step for size, step in zip(dataset.shape, chunk_shape)]))
    workers = max(1, min(int(max_workers), os.cpu_count() or 1, chunks, (32 * 1024**2) // chunk_bytes))
    if workers == 1 or chunk_bytes < 64 * 1024:
        return dataset[...] if dtype == dataset.dtype else dataset.astype(dtype)[...]
    output = np.empty(dataset.shape, dtype=dtype)
    fully_allocated = dataset.id.get_num_chunks() == chunks
    batch_size = min(8, max(1, (16 * 1024**2) // (2 * workers * chunk_bytes)))

    def decode(region, filter_mask, payload):
        for index in reversed(range(len(filters))):
            if filter_mask & (1 << index):
                continue
            if filters[index] == 1:
                payload = zlib.decompress(payload)
            else:
                payload = np.frombuffer(payload, dtype=np.uint8).reshape(itemsize, -1).T.copy().tobytes()
        chunk = np.frombuffer(payload, dtype=source_dtype).reshape(chunk_shape)
        source = tuple(slice(0, part.stop - part.start) for part in region)
        output[region] = chunk[source]

    def decode_batch(batch):
        for entry in batch:
            decode(*entry)

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pingu-h5") as executor:
        pending, batch = deque(), []
        for region in dataset.iter_chunks():
            check_cancelled()
            offset = tuple(part.start for part in region)
            if not fully_allocated and dataset.id.get_chunk_info_by_coord(offset).byte_offset is None:
                output[region] = dataset.fillvalue
                continue
            filter_mask, payload = dataset.id.read_direct_chunk(offset)
            batch.append((region, filter_mask, payload))
            if len(batch) == batch_size:
                pending.append(executor.submit(decode_batch, batch))
                batch = []
                if len(pending) >= 2 * workers:
                    pending.popleft().result()
        if batch:
            pending.append(executor.submit(decode_batch, batch))
        for future in pending:
            check_cancelled()
            future.result()
    check_cancelled()
    return output


def _load_legacy_dual_venc_h5(
    img_complex,
    segmask,
    venc,
    resolution,
    origin,
    rr,
    spatial_order,
    venc_order,
    cfg,
    progress_callback=None,
    h5_group=None,
    h5_scopes=None,
    source_group=None,
    allow_untagged_root=True,
    dual_venc_mode="dv",
    reuse_existing_corr=False,
    include_joint_magnitude=False,
    excluded_voxels=None,
):
    if img_complex.ndim != 5 or img_complex.shape[-1] != 7:
        raise ValueError(f"legacy dual-venc H5 expects XYZT7 complex data, got {img_complex.shape}")

    dual_venc_mode = _coerce_dual_venc_mode(dual_venc_mode)

    mag = np.abs(img_complex[..., 0]).astype(np.float32)
    lv_venc, hv_venc, lv_group_index, hv_group_index = _split_dual_venc_triplets(venc)
    encoded_groups = (img_complex[..., 1:4], img_complex[..., 4:7])
    lv_complex = np.concatenate([img_complex[..., :1], encoded_groups[lv_group_index]], axis=-1)
    hv_complex = np.concatenate([img_complex[..., :1], encoded_groups[hv_group_index]], axis=-1)
    cache_scopes = list(h5_scopes or ([h5_group] if h5_group is not None else []))
    lv_cfg, lv_cached_corr, lv_cache_report = _prepare_background_phase_corr_cache(
        cache_scopes, "corr_low", tuple(lv_complex.shape[:-1]) + (3,), cfg,
        expected_source_group=source_group, allow_untagged_root=allow_untagged_root,
        reuse_existing_corr=reuse_existing_corr,
        progress_callback=_progress_prefix(progress_callback, "h5_dual_lv_"),
        combined_index=lv_group_index,
    )
    hv_cfg, hv_cached_corr, hv_cache_report = _prepare_background_phase_corr_cache(
        cache_scopes, "corr_high", tuple(hv_complex.shape[:-1]) + (3,), cfg,
        expected_source_group=source_group, allow_untagged_root=allow_untagged_root,
        reuse_existing_corr=reuse_existing_corr,
        progress_callback=_progress_prefix(progress_callback, "h5_dual_hv_"),
        combined_index=hv_group_index,
    )

    progress_events = SimpleQueue()
    callback = progress_events.put if progress_callback is not None else None

    def drain_progress():
        check_cancelled()
        while not progress_events.empty():
            progress_callback(progress_events.get())

    token = current_cancellation_token()
    def correct_encoding(complex_data, **kwargs):
        with task_scope(token):
            return apply_background_phase_correction_to_complex(complex_data, **kwargs)

    lv_kwargs = {
        "config": lv_cfg,
        "progress_callback": _progress_prefix(callback, "h5_dual_lv_"),
        "source_mode": "legacy_dual_venc_h5_low",
        "cached_corr": lv_cached_corr,
    }
    hv_kwargs = {
        "config": hv_cfg,
        "progress_callback": _progress_prefix(callback, "h5_dual_hv_"),
        "source_mode": "legacy_dual_venc_h5_high",
        "cached_corr": hv_cached_corr,
    }
    if excluded_voxels is not None:
        lv_kwargs["excluded_voxels"] = excluded_voxels
        hv_kwargs["excluded_voxels"] = excluded_voxels
    if bool(lv_cfg.enabled) or bool(hv_cfg.enabled):
        with ThreadPoolExecutor(max_workers=2, thread_name_prefix="pingu-bgc") as executor:
            lv_future = executor.submit(
                correct_encoding,
                lv_complex,
                **lv_kwargs,
            )
            hv_future = executor.submit(
                correct_encoding,
                hv_complex,
                **hv_kwargs,
            )
            while not (lv_future.done() and hv_future.done()):
                drain_progress()
                time.sleep(0.01)
            drain_progress()
            lv_corr, _lv_stationary, lv_report = lv_future.result()
            hv_corr, _hv_stationary, hv_report = hv_future.result()
    else:
        lv_corr, _lv_stationary, lv_report = apply_background_phase_correction_to_complex(
            lv_complex,
            **lv_kwargs,
        )
        hv_corr, _hv_stationary, hv_report = apply_background_phase_correction_to_complex(
            hv_complex,
            **hv_kwargs,
        )

    lv_report["cache_name"] = "corr_low"
    _merge_background_phase_cache_report(lv_report, lv_cache_report, reuse_existing_corr)
    if (
        bool(lv_cfg.write_cache)
        and bool(lv_report.get("applied", False))
        and not bool(lv_report.get("cache_hit", False))
        and h5_group is not None
    ):
        lv_report["cache_written"] = bool(_write_background_phase_corr_cache(
            h5_group,
            "corr_low",
            lv_report,
            expected_source_group=source_group,
            progress_callback=_progress_prefix(progress_callback, "h5_dual_lv_"),
        ))

    hv_report["cache_name"] = "corr_high"
    _merge_background_phase_cache_report(hv_report, hv_cache_report, reuse_existing_corr)
    if (
        bool(hv_cfg.write_cache)
        and bool(hv_report.get("applied", False))
        and not bool(hv_report.get("cache_hit", False))
        and h5_group is not None
    ):
        hv_report["cache_written"] = bool(_write_background_phase_corr_cache(
            h5_group,
            "corr_high",
            hv_report,
            expected_source_group=source_group,
            progress_callback=_progress_prefix(progress_callback, "h5_dual_hv_"),
        ))
    joint_magnitude = {}
    encodings = (("lv", lv_complex, lv_report), ("hv", hv_complex, hv_report))
    needs_joint_inputs = (include_joint_magnitude == "auto" and (
        segmask is None or any(not report.get("applied") for name, _, report in encodings
                               if dual_venc_mode in ("dv", name))))
    if include_joint_magnitude is True or needs_joint_inputs:
        for name, images, _ in encodings:
            if dual_venc_mode in ("dv", name):
                mean = np.abs(images[..., 0])
                for channel in range(1, 4):
                    mean += np.abs(images[..., channel])
                joint_magnitude[name] = _reorient_spatial_only(mean * .25, spatial_order, ("LR", "AP", "FH"))
    lv_use = lv_corr if bool(lv_report.get("applied", False)) else lv_complex
    hv_use = hv_corr if bool(hv_report.get("applied", False)) else hv_complex

    flow_lv_raw = phase_from_complex_encodings(lv_use[..., 0], lv_use[..., 1:4])
    flow_hv_raw = phase_from_complex_encodings(hv_use[..., 0], hv_use[..., 1:4])

    segmask_for_reorient = segmask if segmask is not None else np.zeros((1, 1, 1), dtype=np.int16)
    flow_lv, mag_out, seg_r, lv_venc_new, res_new = reorient(
        mag,
        flow_lv_raw,
        segmask_for_reorient,
        venc=lv_venc,
        resolution=resolution,
        spatial_order=spatial_order,
        venc_order=venc_order,
        target_spatial_order=("LR", "AP", "FH"),
        target_venc_order=("LR", "AP", "FH"),
        return_velocity=True,
    )
    flow_hv, _mag_hv, _seg_hv, hv_venc_new, _res_hv = reorient(
        mag,
        flow_hv_raw,
        segmask_for_reorient,
        venc=hv_venc,
        resolution=resolution,
        spatial_order=spatial_order,
        venc_order=venc_order,
        target_spatial_order=("LR", "AP", "FH"),
        target_venc_order=("LR", "AP", "FH"),
        return_velocity=True,
        normalize_mag=False,
    )
    phase_lv, _m_phase, _s_phase, _v_phase, _r_phase = reorient(
        mag, flow_lv_raw, segmask_for_reorient,
        venc=lv_venc, resolution=resolution,
        spatial_order=spatial_order, venc_order=venc_order,
        target_spatial_order=("LR", "AP", "FH"),
        target_venc_order=("LR", "AP", "FH"),
        return_velocity=False,
        normalize_mag=False,
    )
    phase_hv, _m_phase_h, _s_phase_h, _v_phase_h, _r_phase_h = reorient(
        mag, flow_hv_raw, segmask_for_reorient,
        venc=hv_venc, resolution=resolution,
        spatial_order=spatial_order, venc_order=venc_order,
        target_spatial_order=("LR", "AP", "FH"),
        target_venc_order=("LR", "AP", "FH"),
        return_velocity=False,
        normalize_mag=False,
    )

    lv_triplet = np.asarray(lv_venc_new, dtype=np.float32)
    hv_triplet = np.asarray(hv_venc_new, dtype=np.float32)
    ratio_hv_lv = _dual_venc_triplet_ratio(lv_triplet, hv_triplet)
    correction_low = None
    if isinstance(lv_report, dict) and lv_report.get("corr") is not None:
        correction_low = _reorient_component_signed(
            lv_report["corr"],
            spatial_order=spatial_order,
            target_spatial_order=("LR", "AP", "FH"),
            venc_order=venc_order,
            target_venc_order=("LR", "AP", "FH"),
        )
    correction_high = None
    if isinstance(hv_report, dict) and hv_report.get("corr") is not None:
        correction_high = _reorient_component_signed(
            hv_report["corr"],
            spatial_order=spatial_order,
            target_spatial_order=("LR", "AP", "FH"),
            venc_order=venc_order,
            target_venc_order=("LR", "AP", "FH"),
        )

    selected_flow = {
        "lv": flow_lv,
        "hv": flow_hv,
        "dv": flow_hv,
    }[dual_venc_mode]
    selected_venc = {
        "lv": lv_triplet,
        "hv": hv_triplet,
        "dv": hv_triplet,
    }[dual_venc_mode]
    selected_phase = {
        "lv": phase_lv,
        "hv": phase_hv,
        "dv": phase_lv,
    }[dual_venc_mode]

    meta = {
        "background_phase_correction": {
            "dual_venc_low": background_phase_report_for_metadata(lv_report),
            "dual_venc_high": background_phase_report_for_metadata(hv_report),
        },
        "spatial_order_raw": [str(x) for x in spatial_order[:3]],
        "venc_order_raw": [str(x) for x in venc_order[:3]],
        "is_dual_venc": True,
        "dual_venc_mode": dual_venc_mode,
        "dual_venc": {
            "enabled": True,
            "mode": dual_venc_mode,
            "selected_mode": dual_venc_mode,
            "input_channels": int(img_complex.shape[-1]),
            "lv_channel_indices": list(range(1 + 3 * lv_group_index, 4 + 3 * lv_group_index)),
            "hv_channel_indices": list(range(1 + 3 * hv_group_index, 4 + 3 * hv_group_index)),
            "lv_venc": lv_triplet.astype(float).tolist(),
            "hv_venc": hv_triplet.astype(float).tolist(),
            "hv_lv_ratio": ratio_hv_lv.astype(float).tolist(),
            "reconstructed": False,
            "working_source": "lv" if dual_venc_mode == "lv" else "hv",
            "display_correction": {
                "low": correction_low is not None,
                "high": correction_high is not None,
                "units": "rad",
            },
        },
    }
    qc = encoding_qc(img_complex, segmask)
    meta.update(encoding_qc=qc, encoding_venc=np.asarray(venc).reshape(-1).tolist())
    sigma = None
    if qc["valid"]:
        target = ("LR", "AP", "FH")
        sigma = _reorient_component_abs(estimate_sigma(img_complex, venc), spatial_order,
                                        target, venc_order, target)
        meta["sigma_source"] = "dual_venc_joint"
    loaded = normalize_loaded_case(
        flow=selected_flow,
        mag=mag_out,
        segmentation=seg_r if segmask is not None else None,
        resolution=np.asarray(res_new, dtype=float),
        origin=origin,
        venc=np.asarray(selected_venc, dtype=float),
        rr=float(rr),
        sigma=sigma,
        correction=correction_low,
        correction_high=correction_high,
        phase_wrapped=np.asarray(selected_phase, dtype=np.float32),
        phase_wrapped_high=np.asarray(phase_hv, dtype=np.float32),
        flow_low=flow_lv if dual_venc_mode == "dv" else None,
        flow_high=flow_hv if dual_venc_mode == "dv" else None,
        tke_array=None,
        metadata=meta,
        source_format="legacy_h5_dual_venc",
        capabilities=LoaderCapabilities(
            has_segmentation=segmask is not None,
            has_tke=sigma is not None,
            has_complex_source=True,
            supports_wss=True,
            supports_plane_metrics=True,
            has_wrapped_phase=True,
            supports_phase_unwrap=True,
        ),
    )
    loaded.joint_magnitude = joint_magnitude
    return loaded


def load_h5_data(
    path,
    correction_config=None,
    progress_callback=None,
    source_group=None,
    force_recompute_seg=False,
    ignore_embedded_segmentation=False,
    dual_venc_mode="dv",
    reuse_existing_corr=False,
    preserve_source_sigma=False,
    parameter_overrides=None,
    include_joint_magnitude=False,
    correction_exclusion=None,
):
    parameter_overrides = normalize_input_parameters(parameter_overrides)
    target_spatial_order = ("LR", "AP", "FH")
    target_venc_order = ("LR", "AP", "FH")
    dual_venc_mode = _coerce_dual_venc_mode(dual_venc_mode)
    cfg = _loader_correction_config(correction_config)
    h5_mode = "r+" if bool(cfg.enabled) and bool(cfg.write_cache) and not reuse_existing_corr else "r"
    try:
        handle_ctx = h5py.File(path, h5_mode)
    except OSError:
        handle_ctx = h5py.File(path, "r")
    with handle_ctx as handle:
        candidate_names = _discover_h5_data_group_names(handle)
        group, group_name = _resolve_h5_data_group(handle, source_group=source_group)
        allow_untagged_root = bool(group is handle or len(candidate_names) <= 1)
        scopes = [group] if group is handle else [group, handle]
        corrected = _read_h5_value_from_scopes(scopes, "PhaseCorrected", "BackgroundPhaseCorrected", default=False)
        corrected_text = _coerce_h5_text_array(corrected, default=("false",))
        phase_is_corrected = len(corrected_text) == 1 and corrected_text[0].lower() in {"true", "yes", "1"}
        if phase_is_corrected:
            cfg.enabled = cfg.write_cache = reuse_existing_corr = False
        VENC = _coerce_venc_array(*scopes)
        image = _find_h5_dataset(group, "img_complex", "flow", "img")
        stored_grid = _stored_patient_grid(group, image.shape[:3]) if image is not None else None
        if stored_grid is None:
            resolution = _coerce_h5_triplet(
                _read_h5_value_from_scopes(scopes, "Resolution"), default=np.ones(3),
                name="Resolution", repeat_scalar=True,
            )
        else:
            resolution = stored_grid.spacing
        stored_origin = _read_h5_value_from_scopes(scopes, "Origin")
        origin_convention = _coerce_h5_text_array(
            _read_h5_value_from_scopes(scopes, "OriginConvention"),
            default=("canonical_voxel_center",),
        )[0].lower()
        if origin_convention not in ("canonical_voxel_center", "stored_voxel_center"):
            raise ValueError(f"Unsupported H5 OriginConvention {origin_convention!r}")
        origin = _coerce_h5_triplet(
            stored_origin,
            default=np.array([0.0, 0.0, 0.0], dtype=float),
            name="Origin",
            repeat_scalar=False,
        )
        rr_raw = _read_h5_value_from_scopes(scopes, "RR", default=None)
        rr = _coerce_h5_scalar_float(rr_raw, float("nan"))
        rr_measured = bool(np.isfinite(rr) and rr > 0)
        if not rr_measured:
            rr = 1000.0
        spatial_order = _coerce_h5_text_array(
            _read_h5_value_from_scopes(scopes, "SpatialOrder", default=None),
            default=("FH", "AP", "LR"),
        )
        venc_order = _coerce_h5_text_array(
            _read_h5_value_from_scopes(scopes, "VENCOrder", "VencOrder", default=None),
            default=("FH", "AP", "LR"),
        )

        source_spatial_order, source_venc_order = list(spatial_order), list(venc_order)
        source_resolution, source_venc = np.array(resolution), np.array(VENC)
        resolution, VENC, spatial_order, venc_order = apply_input_parameters(
            parameter_overrides, resolution, VENC, spatial_order, venc_order, dual_venc_mode,
        )
        calibration_changed = (
            list(spatial_order) != source_spatial_order or list(venc_order) != source_venc_order
            or not np.allclose(resolution, source_resolution) or not np.allclose(VENC, source_venc)
        )
        if calibration_changed:
            cfg.write_cache = False

        normalized_grid = None
        if stored_grid is not None:
            if "resolution" in parameter_overrides:
                stored_grid = stored_grid.with_spacing(stored_grid.shape, resolution)
            normalized_grid = stored_grid.reoriented(spatial_order, target_spatial_order)
            origin = normalized_grid.origin
        elif image is not None and image.ndim >= 3 and min(image.shape[:3]) > 0:
            source_grid = GridSpec.axis_aligned(image.shape[:3], resolution, origin, axes=spatial_order)
            if stored_origin is not None and origin_convention == "stored_voxel_center":
                origin = source_grid.canonical_origin()

        seg_ds = _case_segmentation_dataset(handle, group)
        source_has_segmentation = seg_ds is not None
        if seg_ds is not None and bool(ignore_embedded_segmentation):
            seg_ds = None
        elif seg_ds is not None and bool(force_recompute_seg):
            seg_source = str(seg_ds.attrs.get("pingu_source", "") or "").strip().lower()
            if seg_source == "auto_segmentation":
                seg_ds = None
        segmask = None if seg_ds is None else checked_labels(seg_ds[...])

        img_complex_ds = _find_h5_dataset(group, "img_complex")
        img_ds = _find_h5_dataset(group, "img")
        if img_complex_ds is None and img_ds is not None and np.issubdtype(img_ds.dtype, np.complexfloating):
            img_complex_ds = img_ds

        meta = {
            "source_group": group_name,
            "rr_measured": rr_measured,
            "h5_group_count": len(candidate_names),
            "pingu_source_path": str(handle.attrs.get("pingu_source_path", "")),
            "source_has_segmentation": source_has_segmentation,
            "phase_is_corrected": phase_is_corrected,
            "origin_convention_raw": origin_convention,
            "origin_mm_raw": None if stored_origin is None else np.asarray(stored_origin, dtype=float).reshape(-1).tolist(),
            "spatial_order_raw": [str(x) for x in spatial_order[:3]],
            "venc_order_raw": [str(x) for x in venc_order[:3]],
            "force_recompute_seg": bool(force_recompute_seg),
            "ignore_embedded_segmentation": bool(ignore_embedded_segmentation),
            "input_parameter_overrides": parameter_overrides,
        }

        if normalized_grid is not None:
            meta["native_affine_ras"] = normalized_grid.affine.tolist()

        if seg_ds is not None and seg_ds.name + "_geometry1mm" in handle:
            meta["geometry_cache_dataset"] = seg_ds.name + "_geometry1mm"

        if correction_exclusion is not None:
            correction_exclusion = np.asarray(correction_exclusion, dtype=bool)

        if img_complex_ds is not None:
            source_exclusion = (None if correction_exclusion is None else
                _reorient_spatial_only(correction_exclusion, target_spatial_order, spatial_order))
            img_complex = read_compressed_dataset(img_complex_ds)
            if img_complex.ndim != 5 or int(img_complex.shape[-1]) not in (4, 7):
                raise ValueError(
                    f"legacy complex H5 expects XYZT4 or XYZT7 complex data (channels last), got {img_complex.shape}"
                )
            if include_joint_magnitude == "auto" and phase_is_corrected:
                include_joint_magnitude = segmask is None
            if img_complex.ndim == 5 and img_complex.shape[-1] == 7:
                loaded = _load_legacy_dual_venc_h5(
                    img_complex,
                    segmask,
                    VENC,
                    resolution,
                    origin,
                    rr,
                    spatial_order,
                    venc_order,
                    cfg,
                    progress_callback=progress_callback,
                    h5_group=group,
                    h5_scopes=scopes,
                    source_group=group_name,
                    allow_untagged_root=allow_untagged_root,
                    dual_venc_mode=dual_venc_mode,
                    reuse_existing_corr=reuse_existing_corr,
                    include_joint_magnitude=include_joint_magnitude,
                    excluded_voxels=source_exclusion,
                )
                loaded.source_group = group_name
                loaded.metadata = dict(loaded.metadata or {})
                loaded.metadata["rr_measured"] = rr_measured
                loaded.metadata["input_parameter_overrides"] = parameter_overrides
                loaded.metadata["h5_group_count"] = len(candidate_names)
                loaded.metadata["source_has_segmentation"] = source_has_segmentation
                loaded.metadata["phase_is_corrected"] = phase_is_corrected
                if phase_is_corrected:
                    for report in loaded.metadata["background_phase_correction"].values():
                        report.update(applied=True, corr_source="already_corrected", skipped_reason="")
                if normalized_grid is not None:
                    loaded.metadata["native_affine_ras"] = normalized_grid.affine.tolist()
                loaded.metadata["origin_convention_raw"] = origin_convention
                loaded.metadata["origin_mm_raw"] = meta["origin_mm_raw"]
                loaded.metadata.setdefault("h5_layout", "complex_img")
                return loaded
            cfg, cached_corr, cache_report = _prepare_background_phase_corr_cache(
                scopes, "corr", tuple(img_complex.shape[:-1]) + (3,), cfg,
                expected_source_group=group_name, allow_untagged_root=allow_untagged_root,
                reuse_existing_corr=reuse_existing_corr,
                progress_callback=_progress_prefix(progress_callback, "h5_"),
            )
            joint_magnitude = None
            if include_joint_magnitude is True or (include_joint_magnitude == "auto" and
                    (segmask is None or not (phase_is_corrected or cached_corr is not None))):
                magnitude = np.abs(img_complex[..., 0])
                for channel in range(1, 4):
                    magnitude += np.abs(img_complex[..., channel])
                joint_magnitude = _reorient_spatial_only(magnitude * .25, spatial_order, target_spatial_order)
            img_complex_corr, _stationary_mask_raw, corr_report = apply_background_phase_correction_to_complex(
                img_complex,
                config=cfg,
                progress_callback=_progress_prefix(progress_callback, "h5_"),
                source_mode="legacy_complex_h5",
                cached_corr=cached_corr,
                **({} if source_exclusion is None else {"excluded_voxels": source_exclusion}),
            )
            corr_report["cache_name"] = "corr"
            if phase_is_corrected:
                corr_report.update(applied=True, corr_source="already_corrected", skipped_reason="")
            _merge_background_phase_cache_report(corr_report, cache_report, reuse_existing_corr)
            if bool(cfg.write_cache) and bool(corr_report.get("applied", False)) and not bool(corr_report.get("cache_hit", False)):
                corr_report["cache_written"] = bool(_write_background_phase_corr_cache(
                    group,
                    "corr",
                    corr_report,
                    expected_source_group=group_name,
                    progress_callback=_progress_prefix(progress_callback, "h5_"),
                ))
            img_complex_use = img_complex_corr if bool(corr_report.get("applied", False)) else img_complex
            mag = np.abs(img_complex[..., 0]).astype(np.float32)
            flow_raw = phase_from_complex_encodings(img_complex_use[..., 0], img_complex_use[..., 1:4])
            qc = encoding_qc(img_complex, segmask)
            meta.update(encoding_qc=qc, encoding_venc=np.asarray(VENC).reshape(-1).tolist())
            sigma_raw = estimate_sigma(img_complex if preserve_source_sigma else img_complex_use,
                                       VENC) if qc["valid"] else None
            segmask_for_reorient = segmask if segmask is not None else np.zeros((1, 1, 1), dtype=np.int16)
            phase_wrapped, mag_out, seg_r, venc_new, res_new = reorient(
                mag,
                flow_raw,
                segmask_for_reorient,
                venc=VENC,
                resolution=resolution,
                spatial_order=spatial_order,
                venc_order=venc_order,
                target_spatial_order=target_spatial_order,
                target_venc_order=target_venc_order,
                return_velocity=False,
            )
            flow = (np.asarray(phase_wrapped, dtype=np.float32) / np.pi) * np.asarray(venc_new, dtype=np.float32).reshape((1, 1, 1, 1, 3))
            sigma = None if sigma_raw is None else _reorient_component_abs(
                sigma_raw,
                spatial_order=spatial_order,
                target_spatial_order=target_spatial_order,
                venc_order=venc_order,
                target_venc_order=target_venc_order,
            ).astype(np.float32)
            meta.update({
                "background_phase_correction": background_phase_report_for_metadata(corr_report),
                "force_recompute_corr": bool(getattr(cfg, "force_recompute", False)),
                "h5_layout": "complex_img",
                "sigma_source": "source_complex" if preserve_source_sigma else "working_complex",
                "spatial_order_raw": [str(x) for x in spatial_order[:3]],
                "venc_order_raw": [str(x) for x in venc_order[:3]],
            })
            loaded = normalize_loaded_case(
                flow=flow,
                mag=mag_out,
                segmentation=seg_r if segmask is not None else None,
                resolution=np.asarray(res_new, dtype=float),
                origin=origin,
                venc=np.asarray(venc_new, dtype=float),
                rr=float(rr),
                sigma=sigma,
                correction=(
                    _reorient_component_signed(
                        corr_report["corr"],
                        spatial_order=spatial_order,
                        target_spatial_order=target_spatial_order,
                        venc_order=venc_order,
                        target_venc_order=target_venc_order,
                    )
                    if isinstance(corr_report, dict) and corr_report.get("corr") is not None else None
                ),
                phase_wrapped=np.asarray(phase_wrapped, dtype=np.float32),
                tke_array=None,
                metadata=meta,
                source_format="legacy_h5",
                source_group=group_name,
                capabilities=LoaderCapabilities(
                    has_segmentation=segmask is not None,
                    has_tke=sigma is not None,
                    has_complex_source=True,
                    supports_wss=True,
                    supports_plane_metrics=True,
                ),
            )
            if joint_magnitude is not None:
                loaded.joint_magnitude["selected"] = joint_magnitude
            return loaded

        flow_ds = _find_h5_dataset(group, "flow")
        mag_ds = _find_h5_dataset(group, "mag")
        normalized_layout = flow_ds is not None and mag_ds is not None

        if normalized_layout or img_ds is not None:
            sigma_ds = _find_h5_dataset_from_scopes(scopes, "sigma")
            tke_ds = _find_h5_dataset_from_scopes(scopes, "tke_array", "tke")
            sigma = None if sigma_ds is None else read_compressed_dataset(sigma_ds, dtype=np.float32)
            tke_array = None if tke_ds is None else read_compressed_dataset(tke_ds, dtype=np.float32)
            flow_is_phase_radians = False
            if normalized_layout:
                flow_raw = read_compressed_dataset(flow_ds, dtype=np.float32)
                mag_raw = read_compressed_dataset(mag_ds, dtype=np.float32)
                layout_name = "normalized_h5"
            else:
                img = read_compressed_dataset(img_ds)
                if np.issubdtype(img.dtype, np.complexfloating):
                    raise ValueError(f"unsupported complex img layout: {path}")
                img = _normalize_real_img_layout(img)
                mag_raw = np.asarray(img[..., 0], dtype=np.float32)
                flow_raw = np.asarray(img[..., 1:4], dtype=np.float32)
                flow_is_phase_radians = _flow_looks_like_phase_radians(flow_raw, VENC)
                layout_name = "combined_img_real"
            source_shape = flow_raw.shape
            flow_raw, mag_raw, segmask_r, venc_new, res_new, sigma_r, tke_array_r = _reorient_real_valued_fields(
                mag=mag_raw,
                flow=flow_raw,
                segmask=segmask,
                sigma=sigma,
                tke_array=tke_array,
                venc=VENC,
                resolution=resolution,
                spatial_order=spatial_order,
                venc_order=venc_order,
                target_spatial_order=target_spatial_order,
                target_venc_order=target_venc_order,
                return_velocity=False,
            )
            phase_wrapped_r = None
            if flow_is_phase_radians:
                phase_wrapped_r = flow_raw
                flow_raw = np.empty_like(phase_wrapped_r)
                np.divide(phase_wrapped_r, np.pi, out=flow_raw)
                flow_raw *= np.asarray(venc_new, dtype=np.float32)
            source_pairs = [_axis_pair(axis) for axis in source_spatial_order]
            cache_shape = tuple(source_shape[source_pairs.index(_axis_pair(axis))]
                                for axis in target_spatial_order) + tuple(source_shape[3:])
            cfg, cached_corr, cache_report = _prepare_background_phase_corr_cache(
                scopes, "corr", cache_shape, cfg,
                expected_source_group=group_name, allow_untagged_root=allow_untagged_root,
                reuse_existing_corr=reuse_existing_corr,
                progress_callback=_progress_prefix(progress_callback, "h5_"),
            )
            if cached_corr is not None and (list(spatial_order) != source_spatial_order or list(venc_order) != source_venc_order):
                cached_corr = _reorient_component_signed(
                    cached_corr, target_spatial_order, source_spatial_order,
                    target_venc_order, source_venc_order,
                )
                cached_corr = _reorient_component_signed(
                    cached_corr, spatial_order, target_spatial_order, venc_order, target_venc_order,
                )
            flow_corr, _stationary_mask, corr_report = apply_background_phase_correction_to_mag_flow(
                mag_raw,
                flow_raw,
                venc_new,
                config=cfg,
                progress_callback=_progress_prefix(progress_callback, "h5_"),
                cached_corr=cached_corr,
                wrapped_input=flow_is_phase_radians,
                **({} if correction_exclusion is None else {"excluded_voxels": correction_exclusion}),
            )
            corr_report["cache_name"] = "corr"
            if phase_is_corrected:
                corr_report.update(applied=True, corr_source="already_corrected", skipped_reason="")
            _merge_background_phase_cache_report(corr_report, cache_report, reuse_existing_corr)
            if phase_wrapped_r is not None and corr_report.get("applied") and not phase_is_corrected:
                phase = np.pi * flow_corr / np.asarray(venc_new).reshape((1, 1, 1, 1, 3))
                phase_wrapped_r = np.angle(np.exp(1j * phase)).astype(np.float32)
            if bool(cfg.write_cache) and bool(corr_report.get("applied", False)) and not bool(corr_report.get("cache_hit", False)):
                corr_report["cache_written"] = bool(_write_background_phase_corr_cache(
                    group,
                    "corr",
                    corr_report,
                    expected_source_group=group_name,
                    progress_callback=_progress_prefix(progress_callback, "h5_"),
                ))
            meta.update({
                "background_phase_correction": background_phase_report_for_metadata(corr_report),
                "force_recompute_corr": bool(getattr(cfg, "force_recompute", False)),
                "h5_layout": layout_name,
                "flow_rescaled_from_pi_to_venc": bool(flow_is_phase_radians),
                "spatial_order_raw": [str(x) for x in spatial_order[:3]],
                "venc_order_raw": [str(x) for x in venc_order[:3]],
            })
            if layout_name == "combined_img_real":
                meta["flow_value_unit_raw"] = "phase_radians" if flow_is_phase_radians else "velocity"
            return normalize_loaded_case(
                flow=flow_corr,
                mag=mag_raw,
                segmentation=segmask_r,
                resolution=res_new,
                origin=origin,
                venc=venc_new,
                rr=float(rr),
                sigma=sigma_r,
                correction=corr_report.get("corr") if isinstance(corr_report, dict) else None,
                phase_wrapped=phase_wrapped_r,
                tke_array=tke_array_r,
                metadata=meta,
                source_format="normalized_h5",
                source_group=group_name,
                capabilities=LoaderCapabilities(
                    has_segmentation=segmask_r is not None,
                    has_tke=tke_array_r is not None or sigma_r is not None,
                    has_complex_source=False,
                    supports_wss=True,
                    supports_plane_metrics=True,
                ),
            )

        raise ValueError(f"unsupported h5 layout: {path}")
