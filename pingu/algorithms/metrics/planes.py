import numpy as np
import os
from pingu.runtime.tasks import check_cancelled, task_scope
from pingu.runtime.resources import (
    available_cpu_cores, available_cpu_threads, cache_bytes, metric_memory_budget,
    metric_processes, recent_metric_workers,
)
from pingu.algorithms.centerline.paths import _determine_plane_forward, _vector_orientation_text
from pingu.algorithms.geometry import _build_branch_grid
from .support import (
    _ensure_flow5d,
    _PlaneProcessToken,
    _mark_plane_process_progress,
    _wait_plane_processes,
)
from .sampling import (
    _add_labeled_plane_support_meshes,
    _build_mask_phase_lookup,
    _build_plane_support_mesh_cache,
    _get_plane_metric_slice_spec,
    _sample_field_from_slice_spec,
    _target_label_for_plane,
)


def summarize_internal_consistency(plane_metrics, path_info=None, forks=None):
    unavailable = [m for m in plane_metrics if m.get("validity") == "stale" or
                   ("sample_valid_t" in m and (not m["sample_valid_t"] or not all(m["sample_valid_t"])))]
    incomplete_paths = {int(m.get("path_index", -1)) for m in unavailable}
    incomplete_labels = {int(m.get("segmentation_label", 0)) for m in unavailable}
    plane_metrics = [m for m in plane_metrics if int(m.get("path_index", -1)) not in incomplete_paths]
    by_path = {}
    for metric in plane_metrics:
        pidx = int(metric.get("path_index", -1))
        by_path.setdefault(pidx, []).append(abs(float(metric.get("netflow_mL_beat", 0.0))))
    path_ic = {}
    by_path_mean = {}
    for pidx, values in by_path.items():
        arr = np.abs(np.asarray(values, dtype=float))
        mu = float(np.mean(arr)) if len(arr) else 0.0
        by_path_mean[pidx] = mu
        if len(arr) <= 1:
            ic = None
        elif mu <= 1e-12:
            ic = 1.0 if float(np.max(arr)) <= 1e-12 else 0.0
        else:
            ic = 1.0 - float(np.mean(np.abs(arr - mu)) / mu)
        path_ic[str(int(pidx))] = None if ic is None else float(np.clip(ic, 0.0, 1.0))
    if path_info is not None:
        for pidx in range(len(path_info)):
            path_ic.setdefault(str(int(pidx)), None)
    for pidx in incomplete_paths:
        path_ic[str(pidx)] = None
    by_seg = {}
    for metric in plane_metrics:
        label = int(metric.get("segmentation_label", 0) or 0)
        if label > 0 and label not in incomplete_labels:
            by_seg.setdefault(label, []).append(abs(float(metric.get("netflow_mL_beat", 0.0))))
    segmentation_ic = {}
    for label, values in by_seg.items():
        arr = np.asarray(values, dtype=float)
        mu = float(np.mean(arr)) if len(arr) else 0.0
        if len(arr) <= 1 or mu <= 1e-12:
            ic = 1.0
        else:
            ic = 1.0 - float(np.mean(np.abs(arr - mu)) / mu)
        segmentation_ic[str(int(label))] = float(np.clip(ic, 0.0, 1.0))
    fork_items = []
    fork_ic = {}
    for fork_id, fork in enumerate(forks or []):
        left = [int(x) for x in fork.get("left", [])]
        right = [int(x) for x in fork.get("right", [])]
        sum_left = float(np.sum([abs(by_path_mean.get(x, 0.0)) for x in left]))
        sum_right = float(np.sum([abs(by_path_mean.get(x, 0.0)) for x in right]))
        missing_left = [x for x in left if x not in by_path_mean]
        missing_right = [x for x in right if x not in by_path_mean]
        if not left or not right:
            ic = None
            status = "one_sided_topology"
        elif missing_left or missing_right:
            ic = None
            status = "missing_path_metrics"
        else:
            denom = sum_left + sum_right
            if denom <= 1e-12:
                ic = 1.0
            else:
                ic = 1.0 - 2.0 * abs(sum_left - sum_right) / denom
            ic = float(np.clip(ic, 0.0, 1.0))
            status = "ok"
        fork_ic[str(int(fork_id))] = ic
        item = {
            "fork_id": int(fork_id),
            "left": left,
            "right": right,
            "crosspoint": fork.get("crosspoint", [0.0, 0.0, 0.0]),
            "node": int(fork.get("node", -1)),
            "ic": ic,
            "status": status,
        }
        if path_info is not None:
            item["left_dirs"] = [path_info[x].get("direction_text", "") for x in left if 0 <= x < len(path_info)]
            item["right_dirs"] = [path_info[x].get("direction_text", "") for x in right if 0 <= x < len(path_info)]
        fork_items.append(item)
    return {"path_ic": path_ic, "segmentation_label_ic": segmentation_ic,
            "fork_ic": fork_ic, "forks": fork_items}


def apply_internal_consistency_to_metrics(plane_metrics, path_info=None, forks=None):
    metrics = [dict(metric) for metric in plane_metrics]
    qc = summarize_internal_consistency(metrics, path_info=path_info, forks=forks)
    for metric in metrics:
        pidx = str(int(metric.get("path_index", -1)))
        path_ic = qc["path_ic"].get(pidx, None)
        metric["path_ic"] = None if path_ic is None else float(path_ic)
        seg_label = str(int(metric.get("segmentation_label", 0) or 0))
        metric["segmentation_label_ic"] = float(qc.get("segmentation_label_ic", {}).get(seg_label, 1.0))
        rel = []
        for fork in qc.get("forks", []):
            pid = int(metric.get("path_index", -1))
            if pid in fork.get("left", []) or pid in fork.get("right", []):
                role = "incoming" if pid in fork.get("left", []) else "outgoing"
                fork_ic_value = fork.get("ic", 1.0)
                rel.append({
                    "fork_id": int(fork.get("fork_id", -1)),
                    "role": role,
                    "ic": None if fork_ic_value is None else float(fork_ic_value),
                })
        metric["fork_ic"] = rel
    return metrics, qc


def _prepare_noise_keep_mask(noise_keep_mask, flow_shape):
    if noise_keep_mask is None:
        return None
    keep = np.asarray(noise_keep_mask, dtype=bool)
    if keep.ndim == 3:
        keep = keep[..., np.newaxis]
    if (keep.ndim != 4 or keep.shape[:3] != tuple(flow_shape[:3])
            or keep.shape[3] not in (1, int(flow_shape[3]))):
        raise ValueError("noise_keep_mask must use the velocity XYZ grid with one or T frames")
    return keep


def compute_plane_metrics(flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR=1000.0,
                          branch_labels_3d=None, path_info=None, forks=None,
                          paths=None, return_qc=False, segmentation_labels_3d=None,
                          segmentation_labels_4d=None, skip_support_mesh=False,
                          progress_callback=None, sampling_context=None, flow_spacing=None,
                          noise_keep_mask=None):
    flow = _ensure_flow5d(flow_xyzt3)
    noise_keep_mask = _prepare_noise_keep_mask(noise_keep_mask, flow.shape)
    mask = np.asarray(segmask_binary_4d, dtype=bool)
    spacing = np.asarray(spacing, dtype=float).reshape(-1)[:3]
    origin = np.asarray(origin, dtype=float).reshape(-1)[:3]
    voxel_centered = flow_spacing is not None
    grid_origin = origin-0.5*spacing if voxel_centered else origin
    if flow.ndim != 5 or flow.shape[-1] != 3:
        raise ValueError(f"flow must be XYZTV, got {flow.shape}")
    if mask.ndim == 3:
        mask = np.repeat(mask[..., np.newaxis], flow.shape[3], axis=3)
    elif mask.ndim == 4 and mask.shape[3] == 1 and flow.shape[3] > 1:
        mask = np.repeat(mask, flow.shape[3], axis=3)
    if mask.shape[3] != flow.shape[3]:
        raise ValueError(f"mask time dimension {mask.shape[3]} does not match flow {flow.shape[3]}")
    Nt = int(flow.shape[3])
    if sampling_context is not None:
        sampling_context.validate(segmask_binary_4d, spacing, origin)
    branch_grid = (sampling_context.branch_grid if sampling_context is not None else
                   None if bool(skip_support_mesh) else _build_branch_grid(branch_labels_3d, spacing, grid_origin))
    mask_phase_lookup = (sampling_context.phase_lookup if sampling_context is not None else
                         _build_mask_phase_lookup(mask))
    needs_support_mesh = not bool(skip_support_mesh)
    support_mesh_cache = (
        (sampling_context.support_mesh_cache if sampling_context is not None else
         _build_plane_support_mesh_cache(mask, mask_phase_lookup, spacing, grid_origin, planes=planes))
        if needs_support_mesh else None
    )
    if support_mesh_cache is not None and sampling_context is None:
        _add_labeled_plane_support_meshes(
            support_mesh_cache, mask,
            segmentation_labels_4d if segmentation_labels_4d is not None else segmentation_labels_3d,
            planes, spacing, grid_origin
        )
    mask_static = all(int(rep_t) == 0 for rep_t in mask_phase_lookup)
    mask_template = mask[..., 0] if mask_static else None

    paths_lookup = None
    if paths is not None:
        paths_lookup = [np.asarray(p, dtype=float).reshape(-1, 3) for p in paths]

    if len(planes) == 0:
        empty_qc = {"path_ic": {}, "segmentation_label_ic": {}, "fork_ic": {}, "forks": []}
        if return_qc:
            return [], empty_qc
        return []

    results = []
    total_planes = len(planes)
    for plane_index, plane in enumerate(planes, start=1):
        check_cancelled()
        target_label = None
        if branch_labels_3d is not None:
            target_label = int(getattr(plane, "label", 0) or 0)
            if target_label <= 0:
                target_label = _target_label_for_plane(plane, branch_labels_3d, spacing, origin)
        pp = None
        if paths_lookup is not None:
            pi = int(getattr(plane, "path_index", -1))
            if 0 <= pi < len(paths_lookup):
                pp = paths_lookup[pi]
        results.append(_compute_single_plane_metric(
            (flow, mask, spacing, origin, plane, Nt, RR,
             branch_grid, target_label, path_info, pp, mask_template, mask_phase_lookup,
             support_mesh_cache, segmentation_labels_3d, segmentation_labels_4d, flow_spacing,
             noise_keep_mask),
            sampling_context=sampling_context,
        ))
        if progress_callback is not None:
            progress_callback({
                "stage": "plane_metric",
                "current": int(plane_index),
                "total": int(total_planes),
                "message": f"Calculated plane metrics ({plane_index}/{total_planes})",
            })

    results, qc = apply_internal_consistency_to_metrics(results, path_info=path_info, forks=forks)
    for plane_index, metric in enumerate(results):
        if isinstance(metric, dict):
            metric["plane_index"] = int(plane_index)
    if return_qc:
        return results, qc
    return results


def _compute_single_plane_metric(args, sampling_context=None):
    (flow, mask, spacing, origin, plane, Nt, RR, branch_grid, target_label,
     path_info, path_points, mask_template, mask_phase_lookup,
     support_mesh_cache, segmentation_labels_3d, segmentation_labels_4d, flow_spacing,
     noise_keep_mask) = args
    normal = np.asarray(plane.normal, dtype=float).reshape(3)
    normal = normal / (np.linalg.norm(normal) + 1e-12)

    forward_sign, forward_sign_source, local_tangent, ntc = _determine_plane_forward(
        plane, path_points, path_info, eps=0.1,
    )

    peakv_abs = 0.0
    peakv_fwd = 0.0
    peakv_rev = 0.0
    flowrate = []        
    flowrate_fwd = []     
    flowrate_rev = []     
    area = []
    effective_area = []
    noise_support = [None] * Nt
    cut_support = [None] * Nt
    meanv_t = []         
    meanv_fwd_t = []     
    meanv_rev_t = []     
    slice_cache = sampling_context.slice_cache(plane) if sampling_context is not None else {}
    roi_source_frame_t = []
    roi_carried_forward_t = []
    roi_interpolated_t, roi_source_frames_t, roi_interpolation_weight_t, roi_resolution_t = [], [], [], []
    sample_valid = []
    peak_abs_t, peak_forward_t, peak_reverse_t = [], [], []

    for t in range(Nt):
        check_cancelled()
        sample_valid.append(False)
        peak_abs_t.append(0.0)
        peak_forward_t.append(0.0)
        peak_reverse_t.append(0.0)
        slice_spec = _get_plane_metric_slice_spec(
            slice_cache, mask, mask_phase_lookup, support_mesh_cache, plane, t,
            spacing, origin, branch_grid=branch_grid, target_label=target_label,
            segmentation_labels_3d=segmentation_labels_3d,
            segmentation_labels_4d=segmentation_labels_4d, voxel_centered=flow_spacing is not None,
        )
        roi_source_frame_t.append(None if slice_spec is None else slice_spec["roi_source_frame"])
        roi_carried_forward_t.append(False if slice_spec is None else slice_spec["roi_carried_forward"])
        provenance = slice_cache.get('_roi_frame_provenance', {}).get(t, {})
        roi_interpolated_t.append(provenance.get('mode') == 'interpolated')
        roi_source_frames_t.append(provenance.get('source_frames', []))
        roi_interpolation_weight_t.append(provenance.get('weight'))
        roi_resolution_t.append(provenance.get('mode', 'missing'))
        if slice_spec is None:
            flowrate.append(0.0); flowrate_fwd.append(0.0); flowrate_rev.append(0.0)
            meanv_t.append(0.0); meanv_fwd_t.append(0.0); meanv_rev_t.append(0.0)
            area.append(0.0)
            effective_area.append(0.0)
            continue
        vec = np.asarray(
            _sample_field_from_slice_spec(flow[..., t, :], mask.shape[:3], "flow", slice_spec,
                                          field_spacing=flow_spacing, mask_spacing=spacing, origin=origin),
            dtype=float,
        )
        ca = np.asarray(slice_spec["areas"], dtype=float).reshape(-1)
        area.append(float(np.sum(ca)) if len(ca) else 0.0)
        if vec.ndim != 2 or vec.shape[1] != 3 or len(vec) != len(ca):
            flowrate.append(0.0); flowrate_fwd.append(0.0); flowrate_rev.append(0.0)
            meanv_t.append(0.0); meanv_fwd_t.append(0.0); meanv_rev_t.append(0.0)
            effective_area.append(0.0)
            continue

        ids = np.asarray(slice_spec["cell_ids"], dtype=np.int64)
        cut_support[t] = {"shape": list(mask.shape[:3]), "spacing": np.asarray(spacing).tolist(),
                          "offset": 0. if flow_spacing is not None else .5,
                          "ids": np.unique(ids).tolist(), "excluded": []}
        if noise_keep_mask is not None:
            keep = np.asarray(_sample_field_from_slice_spec(
                noise_keep_mask[..., min(t, noise_keep_mask.shape[3] - 1)],
                mask.shape[:3], "noise_support", slice_spec,
                field_spacing=flow_spacing, mask_spacing=spacing, origin=origin,
            ), dtype=bool).reshape(-1)
            if keep.size != ca.size:
                raise ValueError("Noise keep-mask samples do not match plane cut cells")
            noise_support[t] = {"roi_mm2": area[-1], "excluded_mm2": float(np.sum(ca[~keep])),
                                "cells": int(keep.size), "excluded_cells": int(np.count_nonzero(~keep))}
            cut_support[t]["excluded"] = np.unique(ids[~keep]).tolist()
            vec, ca = vec[keep], ca[keep]

        proj = np.dot(vec, normal)
        proj_fwd = proj * float(forward_sign)
        pos_mask = proj_fwd > 0.0
        neg_mask = proj_fwd < 0.0

        area_t = float(np.sum(ca)) if len(ca) else 0.0
        effective_area.append(area_t)
        sample_valid[t] = bool(area_t > 0 and np.all(np.isfinite(vec)) and np.all(np.isfinite(ca)))

        fr = float(np.sum(proj * ca) / 100.0) if area_t > 0.0 else 0.0
        if area_t > 0.0:
            fr_fwd = float(np.sum(proj_fwd[pos_mask] * ca[pos_mask]) / 100.0)
            fr_rev = float(-np.sum(proj_fwd[neg_mask] * ca[neg_mask]) / 100.0)
            mv = float(np.sum(proj * ca) / area_t)
            mv_fwd = float(np.sum(np.where(pos_mask, proj_fwd, 0.0) * ca) / area_t)
            mv_rev = float(-np.sum(np.where(neg_mask, proj_fwd, 0.0) * ca) / area_t)
        else:
            fr_fwd = fr_rev = 0.0
            mv = mv_fwd = mv_rev = 0.0

        if len(proj):
            peak_abs_t[t] = float(np.max(np.abs(proj)))
            peakv_abs = max(peakv_abs, peak_abs_t[t])
        if len(proj_fwd):
            if np.any(pos_mask):
                peak_forward_t[t] = float(np.max(proj_fwd[pos_mask]))
                peakv_fwd = max(peakv_fwd, peak_forward_t[t])
            if np.any(neg_mask):
                peak_reverse_t[t] = float(-np.min(proj_fwd[neg_mask]))
                peakv_rev = max(peakv_rev, peak_reverse_t[t])

        flowrate.append(fr)
        flowrate_fwd.append(fr_fwd)
        flowrate_rev.append(fr_rev)
        meanv_t.append(mv)
        meanv_fwd_t.append(mv_fwd)
        meanv_rev_t.append(mv_rev)

    netflow_mag = float(abs(np.mean(flowrate)) * RR / 1000.0) if len(flowrate) else 0.0
    netflow_fwd = float(np.mean(flowrate_fwd) * RR / 1000.0) if len(flowrate_fwd) else 0.0
    netflow_rev = float(np.mean(flowrate_rev) * RR / 1000.0) if len(flowrate_rev) else 0.0
    net_signed = float(netflow_fwd - netflow_rev)
    reflux_frac = float(netflow_rev / netflow_fwd) if netflow_fwd > 1e-12 else 0.0
    meanv_fwd = float(np.mean(meanv_fwd_t)) if meanv_fwd_t else 0.0
    meanv_rev = float(np.mean(meanv_rev_t)) if meanv_rev_t else 0.0

    sgn = float(forward_sign)
    flowrate_signed = [float(x) * sgn for x in flowrate]
    meanv_signed_t = [float(x) * sgn for x in meanv_t]
    meanv_signed = float(np.mean(meanv_signed_t)) if meanv_signed_t else 0.0

    metric = {
        "plane_id": str(getattr(plane, "plane_id", "")),
        "geometry_revision": int(getattr(plane, "geometry_revision", 0)),
        "roi_revision": int(getattr(plane, "roi_revision", 0)),
        "sample_valid_t": sample_valid,
        "rr_ms": float(RR),
        "sample_invalid_reason_t": ["" if valid else (
            "Empty or non-finite effective ROI after noise removal" if noise_keep_mask is not None
            else "Empty or non-finite ROI support") for valid in sample_valid],
        "sampling_status": "complete" if all(sample_valid) else "partial" if any(sample_valid) else "not_assessable",
        "peakv_cm_s_t": peak_abs_t,
        "peakv_forward_cm_s_t": peak_forward_t,
        "peakv_reverse_cm_s_t": peak_reverse_t,
        "center": np.asarray(plane.center, dtype=float).tolist(),
        "normal": normal.tolist(),
        "label": int(plane.label),
        "segmentation_label": int(getattr(plane, "segmentation_label", 0) or 0),
        "path_index": int(plane.path_index),
        "distance": float(plane.distance),
        "target_branch_label": int(target_label) if target_label is not None else 0,
        "peakv_cm_s": float(peakv_abs),
        "flowrate_mL_s": [float(x) for x in flowrate],
        "netflow_mL_beat": netflow_mag,
        "meanv_cm_s": float(np.mean(meanv_t)) if meanv_t else 0.0,
        "meanv_cm_s_t": [float(x) for x in meanv_t],
        "area_mm2": [float(x) for x in area],
        "roi_area_mm2": [float(x) for x in area],
        "effective_area_mm2": [float(x) for x in effective_area],
        "noise_mask_applied": noise_keep_mask is not None,
        "noise_roi_support": noise_support if noise_keep_mask is not None else None,
        "review_cut_cells_t": cut_support,
        "roi_source_frame_t": roi_source_frame_t,
        "roi_carried_forward_t": roi_carried_forward_t,
        "roi_interpolated_t": roi_interpolated_t,
        "roi_source_frames_t": roi_source_frames_t,
        "roi_interpolation_weight_t": roi_interpolation_weight_t,
        "roi_resolution_t": roi_resolution_t,
        "flowrate_forward_mL_s": [float(x) for x in flowrate_fwd],
        "flowrate_reverse_mL_s": [float(x) for x in flowrate_rev],
        "meanv_forward_cm_s_t": [float(x) for x in meanv_fwd_t],
        "meanv_reverse_cm_s_t": [float(x) for x in meanv_rev_t],
        "flowrate_signed_mL_s": flowrate_signed,
        "meanv_signed_cm_s_t": meanv_signed_t,
        "meanv_signed_cm_s": meanv_signed,
        "netflow_forward_mL_beat": netflow_fwd,
        "netflow_reverse_mL_beat": netflow_rev,
        "net_netflow_signed_mL_beat": net_signed,
        "reflux_fraction": reflux_frac,
        "peakv_forward_cm_s": float(peakv_fwd),
        "peakv_reverse_cm_s": float(peakv_rev),
        "meanv_forward_cm_s": meanv_fwd,
        "meanv_reverse_cm_s": meanv_rev,
        "forward_sign": int(forward_sign),
        "forward_sign_source": str(forward_sign_source),
        "local_path_tangent": [float(x) for x in np.asarray(local_tangent, dtype=float).tolist()],
        "local_path_direction": _vector_orientation_text(local_tangent),
        "normal_tangent_cos": float(ntc),
        "roi_mode": "manual_polygon" if len(getattr(plane, "roi_polygon_uv_mm", []) or []) >= 3 else "automatic",
        "roi_polygon_uv_mm": [
            [float(point[0]), float(point[1])]
            for point in (getattr(plane, "roi_polygon_uv_mm", []) or [])
            if len(point) >= 2
        ],
    }
    if path_info is not None and 0 <= int(plane.path_index) < len(path_info):
        info = path_info[int(plane.path_index)]
        metric["path_direction"] = info.get("direction_text", "")
        metric["path_start_point"] = info.get("start_point", [0.0, 0.0, 0.0])
        metric["path_end_point"] = info.get("end_point", [0.0, 0.0, 0.0])
        metric["path_fork_ids"] = info.get("fork_ids", [])
        metric["path_fork_roles"] = info.get("fork_roles", [])
    if sampling_context is not None:
        sampling_context.trim()
    return metric


def _compute_plane_metrics_process_chunk(
    indexed_planes, flow, mask, spacing, origin, RR, branch_labels_3d,
    path_info, paths, segmentation_labels_3d, segmentation_labels_4d,
    progress_path, flow_spacing=None, noise_keep_mask=None, fields=None,
):
    indices, planes = zip(*indexed_planes)

    def mark_progress(_payload):
        _mark_plane_process_progress(progress_path)

    with task_scope(_PlaneProcessToken(progress_path)):
        metrics, _, pixels = _measure_group(
            flow, mask, spacing, origin, planes, RR, branch_labels_3d, path_info,
            None, paths, segmentation_labels_3d, segmentation_labels_4d,
            mark_progress if progress_path else None, flow_spacing, noise_keep_mask, fields,
        )
    return list(zip(indices, metrics, pixels if fields is not None else [None] * len(indices)))


def _measure_group(flow, mask, spacing, origin, planes, rr, branches, path_info, forks, paths,
                   labels_3d, labels_4d, progress_callback, flow_spacing, noise_keep_mask, fields):
    from .sampling import PlaneSamplingContext
    from .plane_derived import augment_plane_metrics_with_derived

    labels = dict(branch_labels_3d=branches, segmentation_labels_3d=labels_3d,
                  segmentation_labels_4d=labels_4d)
    context = PlaneSamplingContext(mask, spacing, origin, planes,
                                   voxel_centered=flow_spacing is not None, **labels) if fields is not None else None
    try:
        metrics, qc = compute_plane_metrics(
            flow, mask, spacing, origin, planes, RR=rr, paths=paths, path_info=path_info,
            forks=forks, return_qc=True, flow_spacing=flow_spacing, noise_keep_mask=noise_keep_mask,
            sampling_context=context, progress_callback=progress_callback if fields is None else None, **labels)
        if fields is None:
            return metrics, qc, []
        check_cancelled()
        metrics, pixels = augment_plane_metrics_with_derived(
            metrics, planes, mask, spacing, origin, sampling_context=context, field_spacing=flow_spacing,
            progress_callback=progress_callback, use_multithread=False, **labels, **fields)
        return metrics, qc, pixels
    finally:
        if context is not None:
            context.close()


def _run_plane_metric_processes(
    flow, mask, spacing, origin, planes, RR, branch_labels_3d, path_info,
    paths, segmentation_labels_3d, segmentation_labels_4d, max_workers,
    progress_callback, flow_spacing=None, noise_keep_mask=None, fields=None, *, worker_bytes,
):
    import tempfile
    from joblib import delayed
    worker_count = max(1, min(int(max_workers), len(planes)))
    indexed = list(enumerate(planes))
    chunks = [indexed[offset::worker_count] for offset in range(worker_count)]
    with tempfile.TemporaryDirectory(prefix="pingu_plane_metrics_") as progress_dir:
        progress_path = os.path.join(progress_dir, "progress.log")
        open(progress_path, "ab").close()
        def calculate():
            with metric_processes(worker_count, worker_bytes) as parallel:
                return parallel(
                    delayed(_compute_plane_metrics_process_chunk)(
                        chunk, flow, mask, spacing, origin, RR, branch_labels_3d,
                        path_info, paths, segmentation_labels_3d, segmentation_labels_4d, progress_path, flow_spacing,
                        noise_keep_mask, fields,
                    ) for chunk in chunks if chunk
                )
        chunk_results = _wait_plane_processes(calculate, progress_path, len(planes), progress_callback)
    results = [None] * len(planes)
    pixels = [None] * len(planes) if fields is not None else []
    for chunk in chunk_results:
        for index, metric, payload in chunk:
            results[index] = metric
            metric["plane_index"] = index
            if payload is not None:
                pixels[index] = payload
                payload["plane_index"] = index
    return results, pixels


_MIB = 1024 ** 2


def _plane_workload(input_bytes, wss_surfaces, active_voxels):
    walls = [] if wss_surfaces is None else [w for w in wss_surfaces if w is not None]
    worker_bytes = max(192 * _MIB, int(input_bytes), 160 * _MIB + 96 * active_voxels)
    points = sum(int(getattr(w, "n_points", 0)) for w in walls)
    if walls:
        worker_bytes += max(128 * _MIB, cache_bytes(walls) + 96 * points)
    return worker_bytes, bool(walls), points


def _plane_seconds(planes, phases, workers, *, walls, points, warm):
    work = planes * phases
    if workers == 1:
        return .001 * phases + .0201 * work if walls else .058 * phases + .01 * work
    startup = 1.25 if not warm else min(1.25, .12 * abs(workers - warm))
    if walls:
        scale = min(3., max(.5, points / (15000 * phases))) if points else 1.
        return (startup + .0175 * phases + .000124 * work + .0252 * work / workers
                + workers * (.0363 + .00794 * phases * scale))
    longest = (planes + workers - 1) // workers
    return (startup + .097 + .0131 * phases + .00569 * work / workers + .00978 * longest * phases
            + .021 * workers + .00345 * planes)


def plane_metric_worker_count(plane_count, phase_count, input_bytes, *, worker_limit=0,
                              wss_surfaces=None, active_voxels=0):
    work = plane_count * phase_count
    if plane_count < 4 or work < 160 or (input_bytes < 32 * _MIB and work < 1024):
        return 1
    worker_bytes, walls, points = _plane_workload(input_bytes, wss_surfaces, active_voxels)
    if not walls and phase_count <= 4 and work < 240:
        return 1
    cap = min(8 if walls else 20, plane_count, available_cpu_threads(), available_cpu_cores(),
              metric_memory_budget() // worker_bytes)
    if worker_limit and int(worker_limit) > 0:
        cap = min(cap, int(worker_limit))
    if cap < 2:
        return 1
    warm = min(cap, recent_metric_workers())
    times = [_plane_seconds(plane_count, phase_count, n, walls=walls, points=points, warm=warm)
             for n in range(1, cap + 1)]
    threshold = min(times) * 1.10
    return next(n for n, seconds in enumerate(times, 1) if seconds <= threshold)


def compute_plane_metrics_multithread(flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR=1000.0,
                                       branch_labels_3d=None, path_info=None, forks=None,
                                       paths=None, return_qc=False, max_workers=None,
                                       segmentation_labels_3d=None, segmentation_labels_4d=None,
                                       progress_callback=None, flow_spacing=None, noise_keep_mask=None,
                                       *, worker_limit=0):
    results, qc, _ = measure_plane_set(
        flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR,
        branch_labels_3d=branch_labels_3d, path_info=path_info, forks=forks, paths=paths,
        max_workers=max_workers, worker_limit=worker_limit, segmentation_labels_3d=segmentation_labels_3d,
        segmentation_labels_4d=segmentation_labels_4d, progress_callback=progress_callback,
        flow_spacing=flow_spacing, noise_keep_mask=noise_keep_mask)
    return (results, qc) if return_qc else results


def measure_plane_set(flow_xyzt3, segmask_binary_4d, spacing, origin, planes, RR, *,
                      branch_labels_3d=None, path_info=None, forks=None, paths=None,
                      segmentation_labels_3d=None, segmentation_labels_4d=None,
                      progress_callback=None, flow_spacing=None, noise_keep_mask=None,
                      max_workers=None, worker_limit=0, fields=None):
    flow = _ensure_flow5d(flow_xyzt3)
    noise_keep_mask = _prepare_noise_keep_mask(noise_keep_mask, flow.shape)
    mask = np.asarray(segmask_binary_4d, dtype=bool)
    spacing = np.asarray(spacing, dtype=float).reshape(-1)[:3]
    origin = np.asarray(origin, dtype=float).reshape(-1)[:3]
    if flow.ndim != 5 or flow.shape[-1] != 3:
        raise ValueError(f"flow must be XYZTV, got {flow.shape}")
    if mask.ndim == 3:
        mask = np.repeat(mask[..., np.newaxis], flow.shape[3], axis=3)
    elif mask.ndim == 4 and mask.shape[3] == 1 and flow.shape[3] > 1:
        mask = np.repeat(mask, flow.shape[3], axis=3)
    if len(planes) == 0:
        empty_qc = {"path_ic": {}, "segmentation_label_ic": {}, "fork_ic": {}, "forks": []}
        return [], empty_qc, []

    input_bytes = flow.nbytes + mask.nbytes
    walls = (fields or {}).get("wss_surfaces")
    active = 0
    if max_workers is None:
        if len(planes) >= 4 and len(planes) * flow.shape[3] >= 160:
            active = np.count_nonzero(mask)
        max_workers = plane_metric_worker_count(
            len(planes), flow.shape[3], input_bytes, worker_limit=worker_limit,
            wss_surfaces=walls, active_voxels=active)
    elif int(max_workers) > 1:
        active = np.count_nonzero(mask)
    if int(max_workers) > 1:
        from joblib.externals.loky.process_executor import TerminatedWorkerError
        try:
            results, pixels = _run_plane_metric_processes(
                flow, mask, spacing, origin, planes, RR, branch_labels_3d,
                path_info, paths, segmentation_labels_3d, segmentation_labels_4d,
                max_workers, progress_callback, flow_spacing, noise_keep_mask, fields,
                worker_bytes=_plane_workload(input_bytes, walls, active)[0],
            )
        except TerminatedWorkerError:
            if progress_callback is not None:
                progress_callback({"stage": "plane_metric", "current": 0, "total": len(planes),
                                   "message": "A plane worker exited. Retrying serially…"})
            max_workers = 1
    if int(max_workers) <= 1:
        return _measure_group(
            flow, mask, spacing, origin, planes, RR, branch_labels_3d, path_info, forks, paths,
            segmentation_labels_3d, segmentation_labels_4d, progress_callback, flow_spacing, noise_keep_mask, fields)
    results, qc = apply_internal_consistency_to_metrics(results, path_info=path_info, forks=forks)
    return results, qc, pixels
