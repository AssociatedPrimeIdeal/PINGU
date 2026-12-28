from dataclasses import dataclass
from pathlib import Path
import hashlib
import inspect
import json
import logging
import os
import uuid
import zipfile

from scipy.ndimage import affine_transform, find_objects
import numpy as np
import pyvista as pv

from pingu.io.labels import checked_labels, label_time_view, static_label_frame
from pingu.runtime.tasks import check_cancelled


SCHEMA = 'pingu.geometry_grid.v1'
QUANTITATIVE_POLICY = 'native_measurement_1mm_topology_v3'


@dataclass(frozen=True)
class MeasurementSegmentation:
    binary: object
    labels: object
    labels_3d: object
    branches: object
    spacing: np.ndarray
    source: str


def measurement_segmentation(ws, *, manual_planes=None):
    binary, labels, voted = ws.segmask_binary, ws.segmask_labels, ws.segmask_labels_3d
    if binary is None and ws.segmask_raw is not None:
        labels = ws.segmask_raw
        binary = np.asarray(labels) > 0
        from pingu.algorithms.centerline.preprocess import majority_vote_labels_3d
        voted = majority_vote_labels_3d(labels)
    if binary is None and ws.segmentation_analysis_binary is not None:
        binary, labels, voted = (ws.segmentation_analysis_binary, ws.segmentation_analysis_labels,
                                 ws.segmentation_analysis_labels_3d)
    if binary is None and ws.flow_raw is not None and manual_planes is not None:
        explicit = any(
            operation.get('mode') == 'replace' and len(operation.get('polygon', [])) >= 3
            for plane in manual_planes
            for operations in (getattr(plane, 'roi_edit_operations', {}) or {}).values()
            for operation in operations)
        if explicit:
            return MeasurementSegmentation(np.broadcast_to(False, ws.flow_raw.shape[:4]),
                None, None, None, np.asarray(ws.resolution, float), 'manual_contours')
    source = ('auto_native_labels' if ws.segmentation.active_source == 'auto'
              else 'input_native_labels')
    return MeasurementSegmentation(binary, labels, voted, ws.branch_labels,
                                   np.asarray(ws.resolution, float), source)


def retain_native_measurement_masks(ws, specs, *, voted_labels=None):
    from pingu.algorithms.centerline.preprocess import (filter_segmask_labels, filter_4d_labeled_components,
                             majority_vote_labels_3d, filter_connected_components,
                             sparse_temporal_foreground, temporal_group_region, filter_temporal_group)
    labels = filter_segmask_labels(ws.segmask_raw)
    if ws.segmentation.cleanup_4d_components and labels.ndim == 4:
        labels = filter_4d_labeled_components(labels, ws.resolution,
            mode=ws.segmentation.cleanup_4d_mode,
            min_volume_mm3=ws.segmentation.cleanup_4d_min_volume_mm3)
    voted = (np.asarray(voted_labels) if voted_labels is not None and not ws.segmentation.cleanup_4d_components
             else majority_vote_labels_3d(labels))
    count = max(1, int(ws.time_count()))
    temporal = labels if labels.ndim == 4 else np.broadcast_to(labels[..., None], labels.shape+(count,))
    foreground = sparse_temporal_foreground(temporal)
    binary = np.zeros(temporal.shape, bool)
    retained = np.zeros_like(voted)
    for spec in specs:
        name, values = str(spec['name']), spec['labels']
        params = ws.skeleton_params.params_for_group(name)
        region, group = temporal_group_region(temporal, values, foreground)
        stable = np.isin(voted, values)
        if params.remove_small_cc:
            options = dict(mode=params.cc_filter_mode, min_volume_mm3=params.min_cc_volume_mm3,
                           rel_min_ratio=params.cc_rel_min_ratio)
            stable = filter_connected_components(stable, ws.resolution, **options)
            filter_temporal_group(group, ws.resolution, **options)
        binary[region] |= group
        retained[stable] = voted[stable]
        if name in ws.multilabel_groups:
            if group.shape != temporal.shape:
                native = np.zeros(temporal.shape, dtype=bool)
                native[region] = group
                group = native
            ws.multilabel_groups[name].update(segmask_binary=group, segmask_3d=stable, clean_mask_3d=stable)
    ws.segmask_labels, ws.segmask_labels_3d = labels, retained
    ws.segmask_binary, ws.segmask_3d = binary, retained > 0


def migrate_measurement_results(ws):
    previous = ws.segmentation_geometry.get('quantitative_policy')
    if previous == QUANTITATIVE_POLICY or not ws.segmentation_geometry:
        return False
    if not previous and np.allclose(ws.resolution, 1.):
        return False
    from pingu.core.models import DerivedResults, StepId, ObjectKind
    reason = 'Measurement segmentation now uses the native acquisition grid'
    for plane in ws.planes:
        if plane.metrics:
            plane.metrics = dict(plane.metrics, validity='stale', stale_reason=reason)
    for state in ws.multilabel_groups.values():
        for plane in state.get('planes', []):
            if plane.metrics:
                plane.metrics = dict(plane.metrics, validity='stale', stale_reason=reason)
    ws.derived = DerivedResults(plane_qc=ws.derived.plane_qc)
    for step in (StepId.COMPUTE_PLANE_METRICS, StepId.COMPUTE_DERIVED_METRICS,
                 StepId.COMPUTE_PWV, StepId.GENERATE_STREAMLINES, StepId.PLANE_STREAMLINES):
        ws.pipeline.completed.pop(step.value, None)
        ws.pipeline.skipped.pop(step.value, None)
    for uid,obj in list(ws.scene_objects.items()):
        if obj.kind == ObjectKind.METRIC:
            ws.scene_objects.pop(uid)
    ws.input_state.metadata['measurement_policy_migrated_from'] = previous or 'legacy_1mm_geometry'
    return True


def segmentation_digest(labels):
    array = np.asarray(labels, dtype=np.int16)
    digest = hashlib.sha256(str(array.shape).encode('ascii'))
    if array.flags.c_contiguous:
        digest.update(memoryview(array).cast('B'))
    else:
        for block in np.nditer(array, order='C', flags=['buffered', 'external_loop', 'zerosize_ok']):
            digest.update(block.tobytes())
    return digest.hexdigest()


def grid_shape(shape, spacing, target=1.0):
    spacing = np.asarray(spacing, dtype=float).reshape(3)
    if not np.all(np.isfinite(spacing)) or np.any(spacing <= 0):
        raise ValueError('Geometry spacing must be positive and finite')
    if not np.isfinite(target) or float(target) <= 0:
        raise ValueError('Geometry target spacing must be positive and finite')
    steps = (np.asarray(shape[:3])-1)*spacing/target
    tolerance = 8*np.finfo(np.float32).eps*np.maximum(1., np.abs(steps))
    steps = np.where(np.abs(steps-np.rint(steps)) <= tolerance, np.rint(steps), steps)
    return tuple((np.ceil(steps).astype(int)+1).tolist())


def resample_labels(labels, spacing, target=1.0, shape=None):
    array = np.asarray(labels)
    if array.ndim != 3:
        raise ValueError('Geometry labels must be 3-D')
    shape = grid_shape(array.shape, spacing, target) if shape is None else tuple(shape)
    if tuple(array.shape) == shape and np.allclose(spacing, target, rtol=0, atol=1e-7):
        return array.astype(np.int16, copy=True)
    return affine_transform(array, np.diag(float(target)/np.asarray(spacing)),
                            output_shape=shape, order=0, mode='constant', cval=0,
                            prefilter=False).astype(np.int16)


def save_geometry_cache(path, labels, native, native_spacing, origin, source, temporal_labels=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = dict(schema=SCHEMA, spacing_mm=[1., 1., 1.], origin_mm=np.asarray(origin).tolist(),
                    native_spacing_mm=np.asarray(native_spacing).tolist(),
                    native_shape=list(np.asarray(native).shape), native_sha256=segmentation_digest(native),
                    source=str(source), geometry_sha256=segmentation_digest(labels),
                    temporal_reduction='majority_vote_lowest_label_ties')
    arrays = dict(labels=np.asarray(labels, dtype=np.int16))
    if temporal_labels is not None:
        temporal = np.asarray(temporal_labels, dtype=np.int16)
        if temporal.ndim != 4 or temporal.shape[:3] != arrays['labels'].shape:
            raise ValueError('Temporal geometry must be XYZT on the same geometry grid')
        arrays['labels_4d'] = temporal
        metadata.update(temporal_shape=list(temporal.shape))
    temporary = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp.npz')
    try:
        from concurrent.futures import ThreadPoolExecutor
        from contextlib import ExitStack
        with ExitStack() as stack:
            digest = None
            if temporal_labels is not None:
                if temporal.flags.c_contiguous and temporal.nbytes >= 32 * 1024**2:
                    pool = stack.enter_context(ThreadPoolExecutor(max_workers=1))
                    digest = pool.submit(segmentation_digest, temporal)
                else:
                    metadata['temporal_sha256'] = segmentation_digest(temporal)
            stream = stack.enter_context(open(temporary, 'xb'))
            archive = stack.enter_context(zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED,
                                        compresslevel=1, allowZip64=True))
            for name, array in arrays.items():
                with archive.open(name+'.npy', 'w', force_zip64=True) as item:
                    np.lib.format.write_array(item, array, allow_pickle=False)
            if digest is not None:
                metadata['temporal_sha256'] = digest.result()
            with archive.open('metadata.npy', 'w', force_zip64=True) as item:
                np.lib.format.write_array(item, np.asarray(json.dumps(metadata)), allow_pickle=False)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return dict(metadata, path=str(path))


def read_geometry_cache(path, dataset=None, *, temporal=False):
    if dataset:
        import h5py
        with h5py.File(path, 'r') as file:
            data = file[dataset]
            values = file[dataset+'_4d'] if temporal and dataset+'_4d' in file else data
            return np.asarray(values, dtype=np.int16), json.loads(data.attrs['geometry_json'])
    with np.load(path, allow_pickle=False) as data:
        return data['labels_4d'] if temporal and 'labels_4d' in data else data['labels'], json.loads(str(data['metadata']))


def prepare_segmentation_geometry(ws, *, display=False):
    from pingu.algorithms.centerline.preprocess import majority_vote_labels_3d
    working = None
    if display:
        working = (ws.segmentation.working_labels_4d if ws.segmentation.working_labels_4d is not None
                   else ws.segmentation.working_labels_3d)
    native = working if working is not None else ws.segmask_raw
    if native is None:
        return None, np.ones(3), {'source': 'unavailable'}
    native = np.asarray(native, dtype=np.int16)
    provenance = ws.get_active_segmentation_provenance()
    candidates = []
    if provenance.get('geometry_cache_path'):
        candidates.append((provenance['geometry_cache_path'], None))
    metadata = provenance.get('metadata', {})
    if metadata.get('geometry_cache_dataset'):
        candidates.append((ws.paths.flow_path, metadata['geometry_cache_dataset']))
    signature = (id(native), tuple(native.shape),
                 int(ws.segmentation.revision), tuple(np.asarray(ws.resolution)),
                 tuple(np.asarray(ws.origin)), tuple(candidates), working is not None)
    cache_name = '_segmentation_preview_grid_cache' if working is not None else '_segmentation_geometry_cache'
    previous = getattr(ws, cache_name, None)
    if previous is not None and previous[0] == signature:
        labels, spacing, receipt, temporal = previous[1]
        return labels, spacing, dict(receipt, memory_cache_hit=True)
    labels, temporal, receipt = None, None, None
    if working is not None:
        temporal = native
        labels = majority_vote_labels_3d(temporal)
        receipt = dict(schema=SCHEMA, source='working_1mm_labels', cache_hit=False)
    digest = None
    rejection = []
    restored_labels = getattr(ws, 'segmentation_labels_1mm_3d', None)
    restored_info = getattr(ws, 'segmentation_geometry', {})
    if working is None and restored_labels is not None and restored_info.get('native_sha256'):
        digest = segmentation_digest(native)
        if (restored_info['native_sha256'] == digest
                and tuple(restored_labels.shape) == grid_shape(native.shape, ws.resolution)
                and np.allclose(restored_info.get('native_spacing_mm', ws.resolution), ws.resolution)
                and np.allclose(restored_info.get('origin_mm', ws.origin), ws.origin)):
            labels = restored_labels
            temporal = getattr(ws, 'segmentation_labels_1mm', None)
            receipt = dict(restored_info, snapshot_cache_hit=True)
    if working is None and labels is None:
        for path, dataset in candidates:
            try:
                candidate, info = read_geometry_cache(path, dataset)
                digest = digest or segmentation_digest(native)
                expected = grid_shape(native.shape, ws.resolution, 1.)
                if (info.get('schema') != SCHEMA or info.get('native_sha256') != digest
                        or tuple(candidate.shape) != expected
                        or not np.allclose(info['native_spacing_mm'], ws.resolution)
                        or not np.allclose(info['origin_mm'], ws.origin)):
                    raise ValueError('receipt does not match active segmentation/geometry')
                if info.get('geometry_sha256') and info['geometry_sha256'] != segmentation_digest(candidate):
                    raise ValueError('geometry cache checksum mismatch')
                temporal_candidate, _ = read_geometry_cache(path, dataset, temporal=True)
                if temporal_candidate.ndim == 4:
                    expected_time = native.shape[3] if native.ndim == 4 else 1
                    if temporal_candidate.shape != expected+(expected_time,):
                        raise ValueError('temporal geometry shape does not match active segmentation')
                    if info.get('temporal_sha256') and info['temporal_sha256'] != segmentation_digest(temporal_candidate):
                        raise ValueError('temporal geometry checksum mismatch')
                    temporal = temporal_candidate
                elif native.ndim == 3:
                    temporal = candidate
                elif static_label_frame(native) is not None or np.all(native == native[..., :1]):
                    temporal = np.broadcast_to(candidate[..., None], candidate.shape+(native.shape[3],))
                labels, receipt = candidate, dict(info, cache_hit=True)
                break
            except (OSError, KeyError, ValueError, TypeError) as error:
                rejection.append(str(error))
    if labels is None:
        temporal, resampling = resample_label_linear(native, ws.resolution, return_info=True)
        labels = majority_vote_labels_3d(temporal)
        receipt = dict(resampling, schema=SCHEMA, source='native_labels_linear_argmax',
                       origin_mm=np.asarray(ws.origin).tolist(), cache_hit=False)
    elif temporal is None:
        temporal, resampling = resample_label_linear(native, ws.resolution, return_info=True)
        receipt['temporal_fallback'] = dict(resampling, reason='legacy_model_cache_has_no_temporal_labels')
    receipt['temporal_source'] = ('model_geometry_cache' if receipt.get('cache_hit') and 'temporal_fallback' not in receipt
                                  else 'per_label_linear_argmax')
    receipt['rejected_caches'] = rejection
    receipt['shape'] = list(labels.shape)
    receipt.setdefault('native_sha256', digest or segmentation_digest(native))
    receipt.setdefault('native_spacing_mm', np.asarray(ws.resolution).tolist())
    receipt.setdefault('origin_mm', np.asarray(ws.origin).tolist())
    spacing = np.ones(3)
    setattr(ws, cache_name, (signature, (labels, spacing, receipt, temporal)))
    if working is None:
        ws.segmentation_labels_1mm = temporal
        ws.segmentation_labels_1mm_3d = labels
        ws.segmentation_geometry = dict(receipt)
    return labels, spacing, receipt


def segmentation_geometry_data(ws, *, display=False):
    prepare_segmentation_geometry(ws, display=display)
    preview = display and (ws.segmentation.working_labels_4d is not None or ws.segmentation.working_labels_3d is not None)
    cached = getattr(ws, '_segmentation_preview_grid_cache' if preview else '_segmentation_geometry_cache', None)
    return None if cached is None else cached[1][3]


def prepare_skeleton_geometry(ws):
    labels, spacing, receipt = prepare_segmentation_geometry(ws)
    ws.skeleton_params.geometry_spacing_mm = 1.
    processed = getattr(ws, 'segmentation_analysis_labels_3d', None)
    if processed is not None and processed.shape == labels.shape:
        labels = processed
    return labels, spacing, receipt


def labels_on_flow_grid(labels, ws):
    source = np.asarray(labels)
    static = static_label_frame(source)
    static_phases = source.shape[3] if source.ndim == 4 and static is not None else None
    if static_phases is not None:
        source = static
    field = ws.flow_raw if ws.flow_raw is not None else ws.segmask_raw
    shape = tuple(np.asarray(field).shape[:3])
    if source.shape[:3] == shape and np.allclose(ws.resolution, 1.):
        result = source.copy()
        return label_time_view(result, static_phases, copy=False) if static_phases is not None else result
    matrix = np.diag(np.asarray(ws.resolution, float))
    if source.ndim == 3:
        result = affine_transform(source, matrix, output_shape=shape, order=0, mode='constant', cval=0, prefilter=False)
        return label_time_view(result, static_phases, copy=False) if static_phases is not None else result
    output = np.empty(shape+(source.shape[3],), source.dtype)
    for frame in range(source.shape[3]):
        output[..., frame] = affine_transform(source[..., frame], matrix, output_shape=shape,
                                              order=0, mode='constant', cval=0, prefilter=False)
    return output


def bind_segmentation_geometry(ws, source, labels, provenance, directory):
    from pingu.algorithms.centerline.preprocess import majority_vote_labels_3d
    fine = np.asarray(labels, dtype=np.int16)
    native = labels_on_flow_grid(fine, ws)
    path = Path(directory) / ('segmentation_geometry_' + uuid.uuid4().hex + '.npz')
    save_geometry_cache(path, majority_vote_labels_3d(fine), native, ws.resolution,
                        ws.origin, source, temporal_labels=fine if static_label_frame(fine) is None else None)
    info = dict(provenance, geometry_cache_path=str(path), geometry_source='imported_or_edited_1mm')
    ws.set_segmentation_source(source, native, provenance=info)
    return native


def field_on_geometry_grid(field, ws, shape):
    source = np.asarray(field)
    trailing = source.shape[3:]
    output = np.empty(tuple(shape)+trailing, dtype=np.float32)
    for index in np.ndindex(trailing):
        output[(slice(None),)*3+index] = affine_transform(
            source[(slice(None),)*3+index], np.diag(1./np.asarray(ws.resolution)),
            output_shape=shape, order=1, mode='nearest', prefilter=False)
    return output


_GEOMETRY_ARRAY_FIELDS = ('segmentation_labels_1mm', 'segmentation_labels_1mm_3d',
    'segmentation_analysis_labels', 'segmentation_analysis_labels_3d',
    'segmentation_analysis_binary', 'segmentation_analysis_mask', 'geometry_branch_labels')
_GROUP_GEOMETRY_FIELDS = ('geometry_labels_3d', 'geometry_binary', 'geometry_mask_3d',
                         'geometry_clean_mask_3d', 'geometry_branch_labels')


def pack_geometry_arrays(ws):
    import base64, io
    arrays = {name: getattr(ws, name) for name in _GEOMETRY_ARRAY_FIELDS if getattr(ws, name, None) is not None}
    for index, name in enumerate(ws.group_order):
        for field in _GROUP_GEOMETRY_FIELDS:
            value = ws.multilabel_groups.get(name, {}).get(field)
            if value is not None:
                arrays[f'group_{index}__{field}'] = value
    if not arrays:
        return None
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **arrays)
    return base64.b64encode(buffer.getvalue()).decode('ascii')


def restore_geometry_arrays(ws, payload):
    import base64, io
    ws._segmentation_geometry_cache = None
    ws._segmentation_preview_grid_cache = None
    for field in _GEOMETRY_ARRAY_FIELDS:
        setattr(ws, field, None)
    if not payload:
        return
    with np.load(io.BytesIO(base64.b64decode(payload)), allow_pickle=False) as data:
        for field in _GEOMETRY_ARRAY_FIELDS:
            if field in data:
                setattr(ws, field, data[field])
        for index, name in enumerate(ws.group_order):
            state = ws.multilabel_groups.get(name, {})
            for field in _GROUP_GEOMETRY_FIELDS:
                key = f'group_{index}__{field}'
                if key in data:
                    state[field] = data[key]
    if ws.segmentation_geometry.get('quantitative_policy') != QUANTITATIVE_POLICY:
        for field in ('segmentation_analysis_labels', 'segmentation_analysis_labels_3d',
                      'segmentation_analysis_binary', 'segmentation_analysis_mask'):
            setattr(ws, field, None)


_LOG = logging.getLogger(__name__)
_CUPY_KERNEL = None
_TRITON_KERNEL = None
_CUDA_SOURCE = r'''
extern "C" __global__ void label_linear(
    const short* source, short* output, const long long count,
    const int sx, const int sy, const int sz, const int ty, const int tz,
    const double dx, const double dy, const double dz) {
    const long long index = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (index >= count) return;
    const double x = (index / ((long long)ty * tz)) * dx;
    const double y = ((index / tz) % ty) * dy;
    const double z = (index % tz) * dz;
    if (x > sx-1 || y > sy-1 || z > sz-1) { output[index] = 0; return; }
    const int ax = (int)x, ay = (int)y, az = (int)z;
    const double fx=x-ax, fy=y-ay, fz=z-az;
    short labels[8]; double weights[8];
    for (int c=0; c<8; ++c) {
        const int cx=min(ax+c/4, sx-1), cy=min(ay+(c/2)%2, sy-1), cz=min(az+c%2, sz-1);
        labels[c]=source[((long long)cx*sy+cy)*sz+cz];
        weights[c]=(c/4 ? fx : 1.-fx)*((c/2)%2 ? fy : 1.-fy)*(c%2 ? fz : 1.-fz);
    }
    float best=-1.f; short selected=32767;
    for (int c=0; c<8; ++c) {
        double score=0.;
        for (int j=0; j<8; ++j) if (labels[c]==labels[j]) score+=weights[j];
        const float rounded=(float)score;
        if (rounded>best || (rounded==best && labels[c]<selected)) { best=rounded; selected=labels[c]; }
    }
    output[index]=selected;
}
'''


def _cpu_frame(labels, scale, shape):
    best = affine_transform((labels == 0).astype(np.float32), np.diag(scale), output_shape=shape,
                            order=1, mode='constant', cval=1., prefilter=False)
    result = np.zeros(shape, np.int16)
    objects = find_objects(labels)
    for value in np.unique(labels):
        check_cancelled()
        if value == 0:
            continue
        box = objects[int(value)-1]
        lo = np.maximum(0, np.asarray([s.start for s in box])-1)
        hi = np.minimum(labels.shape, np.asarray([s.stop for s in box])+1)
        first = np.maximum(0, np.ceil((lo-1)/scale).astype(int))
        stop = np.minimum(shape, np.floor(hi/scale).astype(int)+1)
        source_slices = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
        target_slices = tuple(slice(int(a), int(b)) for a, b in zip(first, stop))
        field = (labels[source_slices] == value).astype(np.float32)
        sampled = affine_transform(field, np.diag(scale), offset=first*scale-lo,
                                   output_shape=tuple(stop-first), order=1, mode='constant', cval=0., prefilter=False)
        old, selected = best[target_slices], result[target_slices]
        use = sampled > old
        old[use], selected[use] = sampled[use], value
    return result


def _cupy_frame(labels, scale, shape):
    global _CUPY_KERNEL
    import sys
    if sys.platform == 'win32':
        try:
            import torch
        except ImportError:
            pass
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount() < 1:
        raise RuntimeError('CUDA device unavailable')
    if _CUPY_KERNEL is None:
        _CUPY_KERNEL = cp.RawKernel(_CUDA_SOURCE, 'label_linear', options=('--fmad=false',))
    source = cp.asarray(np.ascontiguousarray(labels), dtype=cp.int16)
    output = cp.empty(shape, dtype=cp.int16)
    count = int(np.prod(shape, dtype=np.int64))
    _CUPY_KERNEL(((count+255)//256,), (256,), (source, output, np.int64(count),
        *map(np.int32, labels.shape), np.int32(shape[1]), np.int32(shape[2]), *map(np.float64, scale)))
    return cp.asnumpy(output)


def _make_triton_kernel():
    global tl
    import triton
    import triton.language as tl
    @triton.jit
    def sample(INPUT, OUTPUT, SX: tl.constexpr, SY: tl.constexpr, SZ: tl.constexpr,
               TY: tl.constexpr, TZ: tl.constexpr, DX: tl.constexpr, DY: tl.constexpr, DZ: tl.constexpr,
               N: tl.constexpr, BLOCK: tl.constexpr):
        index = tl.program_id(0)*BLOCK+tl.arange(0, BLOCK)
        valid = index < N
        x = (index//(TY*TZ)).to(tl.float64)*DX
        y = ((index//TZ)%TY).to(tl.float64)*DY
        z = (index%TZ).to(tl.float64)*DZ
        inside = valid & (x <= SX-1) & (y <= SY-1) & (z <= SZ-1)
        ax, ay, az = tl.floor(x).to(tl.int32), tl.floor(y).to(tl.int32), tl.floor(z).to(tl.int32)
        fx, fy, fz = x-ax, y-ay, z-az
        best = tl.full((BLOCK,), -1., tl.float32)
        selected = tl.full((BLOCK,), 32767, tl.int32)
        for c in tl.static_range(8):
            cx, cy, cz = tl.minimum(ax+c//4, SX-1), tl.minimum(ay+(c//2)%2, SY-1), tl.minimum(az+c%2, SZ-1)
            candidate = tl.load(INPUT+(cx*SY+cy)*SZ+cz, mask=inside, other=0).to(tl.int32)
            score = tl.full((BLOCK,), 0., tl.float64)
            for j in tl.static_range(8):
                ox, oy, oz = tl.minimum(ax+j//4, SX-1), tl.minimum(ay+(j//2)%2, SY-1), tl.minimum(az+j%2, SZ-1)
                value = tl.load(INPUT+(ox*SY+oy)*SZ+oz, mask=inside, other=0).to(tl.int32)
                wx = fx if j//4 else 1.-fx
                wy = fy if (j//2)%2 else 1.-fy
                wz = fz if j%2 else 1.-fz
                score += tl.where(value == candidate, wx*wy*wz, 0.)
            rounded = score.to(tl.float32)
            update = (rounded > best) | ((rounded == best) & (candidate < selected))
            selected, best = tl.where(update, candidate, selected), tl.maximum(best, rounded)
        tl.store(OUTPUT+index, tl.where(inside, selected, 0).to(tl.int16), mask=valid)
    return sample


def _triton_frame(labels, scale, shape):
    global _TRITON_KERNEL
    import torch, triton
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA device unavailable')
    if _TRITON_KERNEL is None:
        _TRITON_KERNEL = _make_triton_kernel()
    source = torch.as_tensor(np.ascontiguousarray(labels), device='cuda')
    output = torch.empty(shape, dtype=torch.int16, device='cuda')
    count = int(np.prod(shape, dtype=np.int64))
    _TRITON_KERNEL[(triton.cdiv(count, 128),)](source, output, *labels.shape, shape[1], shape[2],
                                            *tuple(scale), count, 128, enable_fp_fusion=False)
    return output.cpu().numpy()


def resample_label_linear(labels, spacing, target=1., shape=None, *, backend='gpu', return_info=False):
    array = np.asarray(labels)
    if not np.issubdtype(array.dtype, np.integer):
        raise ValueError('Segmentation label IDs must be integers in [0, 32767]')
    array = checked_labels(array)
    static = static_label_frame(array)
    static_phases = array.shape[3] if array.ndim == 4 and static is not None else None
    if static_phases is not None:
        array = static
    spacing = np.asarray(spacing, float).reshape(3)
    expected = grid_shape(array.shape, spacing, target)
    shape = expected if shape is None else tuple(map(int, shape))
    if shape != expected:
        raise ValueError('Target shape does not match the physical label grid')
    if backend not in {'gpu', 'cpu'}:
        raise ValueError('Label resampling backend must be gpu or cpu')
    array = np.asarray(array, np.int16)
    info = dict(method='per_label_linear_argmax', requested_backend=backend,
                spacing_mm=[float(target)]*3, native_spacing_mm=spacing.tolist(), fallback_reasons=[])
    if array.shape[:3] == shape and np.allclose(spacing, target, rtol=0, atol=1e-7):
        result, info['backend'] = array.copy(), 'identity'
    else:
        candidates = [('cupy_cuda', _cupy_frame), ('triton_cuda', _triton_frame)] if backend == 'gpu' else []
        candidates.append(('cpu_roi', _cpu_frame))
        frames = array.shape[3] if array.ndim == 4 else 1
        result = (np.moveaxis(np.empty((frames,)+shape, np.int16), 0, -1)
                  if array.ndim == 4 else np.empty(shape, np.int16))
        selected = None
        for frame in range(frames):
            check_cancelled()
            source = array[..., frame] if array.ndim == 4 else array
            remaining = candidates if selected is None else [selected]+[c for c in candidates if c != selected]
            for name, function in remaining:
                try:
                    sampled = function(source, float(target)/spacing, shape)
                except Exception as error:
                    if name == 'cpu_roi':
                        raise
                    info['fallback_reasons'].append(f'{name}: {type(error).__name__}: {error}')
                    continue
                selected = (name, function)
                if array.ndim == 4:
                    result[..., frame] = sampled
                else:
                    result[...] = sampled
                break
            info['backend'] = selected[0]
        if info['backend'] == 'cpu_roi' and backend == 'gpu':
            _LOG.info('CUDA label resampling unavailable; using CPU label-linear interpolation: %s', info['fallback_reasons'])
    if static_phases is not None:
        result = label_time_view(result, static_phases, copy=False)
    return (result, info) if return_info else result


_EXTRACT_SURFACE_SUPPORTS_ALGORITHM = (
    "algorithm" in inspect.signature(pv.UnstructuredGrid.extract_surface).parameters
)


def _extract_surface(dataset):
    if _EXTRACT_SURFACE_SUPPORTS_ALGORITHM:
        return dataset.extract_surface(algorithm="dataset_surface")
    return dataset.extract_surface()


def build_multilabel_surface(labels_3d, spacing, origin=(0, 0, 0)):
    labels = np.asarray(labels_3d, dtype=np.int32)
    foreground = labels > 0
    indices = [np.flatnonzero(foreground.any(axis=axes)) for axes in ((1, 2), (0, 2), (0, 1))]
    if not indices[0].size:
        return None
    lower = np.asarray([axis[0] for axis in indices])
    box = tuple(slice(axis[0], axis[-1] + 1) for axis in indices)
    labels = labels[box]
    origin = np.asarray(origin).reshape(-1)[:3] + lower * np.asarray(spacing).reshape(-1)[:3]
    grid = pv.ImageData()
    grid.dimensions = np.array(labels.shape) + 1
    grid.spacing = tuple(float(x) for x in np.asarray(spacing).reshape(-1)[:3])
    grid.origin = tuple(float(x) for x in np.asarray(origin).reshape(-1)[:3])
    grid.cell_data["label"] = labels.flatten(order="F")
    threshed = grid.threshold(0.5, scalars="label")
    if threshed.n_cells == 0:
        return None
    surf = _extract_surface(threshed)
    return surf


def build_multilabel_surface_t(labels_4d, t, spacing, origin=(0, 0, 0)):
    return build_multilabel_surface(
        np.asarray(labels_4d)[..., int(t)], spacing, origin)


def build_binary_surface_t(mask_4d, t, spacing, origin=(0, 0, 0)):
    mask_xyz = np.asarray(mask_4d)[..., int(t)] > 0
    return build_surface_from_mask3d(mask_xyz, spacing, origin)


def build_surface_from_mask3d(mask_xyz, spacing, origin=(0, 0, 0), smooth_iter=1000):
    mask_xyz = np.asarray(mask_xyz) > 0
    grid = pv.ImageData()
    grid.dimensions = mask_xyz.shape
    grid.spacing = tuple(float(x) for x in np.asarray(spacing).reshape(-1)[:3])
    grid.origin = tuple(float(x) for x in np.asarray(origin).reshape(-1)[:3])
    grid.point_data["values"] = mask_xyz.astype(np.float32).ravel(order="F")
    th = grid.threshold(0.1, scalars="values")
    surf = _extract_surface(th)
    if smooth_iter > 0 and surf.n_points > 0:
        surf = surf.smooth(n_iter=smooth_iter)
    return surf



def build_cell_mask_surface(mask_xyz, spacing, origin=(0, 0, 0), *, smooth_iter=80):
    mask_xyz = np.asarray(mask_xyz, dtype=bool)
    if not np.any(mask_xyz):
        return None
    mask_grid = create_uniform_grid(mask_xyz.astype(np.uint8), spacing, origin=origin, name="mask")
    support = mask_grid.threshold(0.1, scalars="mask")
    if support is None or support.n_cells == 0:
        return None

    surface = _extract_surface(support)
    if surface is None or surface.n_points == 0:
        return None
    if int(smooth_iter) > 0:
        surface = surface.triangulate().smooth(n_iter=int(smooth_iter))
    return surface


def sample_volume_on_existing_surface(field_xyz, surface, spacing, origin=(0, 0, 0), *, name="field"):
    field_xyz = np.asarray(field_xyz, dtype=np.float32)
    if field_xyz.ndim != 3:
        raise ValueError(f"{name} must be XYZ, got {field_xyz.shape}")
    if surface is None or surface.n_points == 0:
        return None

    scalar_grid = create_uniform_grid(field_xyz, spacing, origin=origin, name=name)
    scalar_grid = scalar_grid.cell_data_to_point_data(pass_cell_data=False)
    sampled = surface.sample(scalar_grid)
    if sampled is None or sampled.n_points == 0:
        return None
    return sampled


def sample_volume_on_surface(field_xyz, mask_xyz, spacing, origin=(0, 0, 0), *, name="field", smooth_iter=80):
    field_xyz = np.asarray(field_xyz, dtype=np.float32)
    mask_xyz = np.asarray(mask_xyz, dtype=bool)
    if field_xyz.ndim != 3:
        raise ValueError(f"{name} must be XYZ, got {field_xyz.shape}")
    if field_xyz.shape != mask_xyz.shape:
        raise ValueError(f"{name} shape {field_xyz.shape} does not match mask {mask_xyz.shape}")
    surface = build_cell_mask_surface(mask_xyz, spacing, origin=origin, smooth_iter=smooth_iter)
    return sample_volume_on_existing_surface(field_xyz, surface, spacing, origin=origin, name=name)


def _build_branch_grid(branch_labels_3d, spacing, origin):
    if branch_labels_3d is None:
        return None
    branch_labels_3d = np.asarray(branch_labels_3d, dtype=np.int16)
    branch_grid = pv.ImageData()
    branch_grid.dimensions = np.array(branch_labels_3d.shape) + 1
    branch_grid.spacing = tuple(np.asarray(spacing, dtype=float).reshape(-1)[:3])
    branch_grid.origin = tuple(np.asarray(origin, dtype=float).reshape(-1)[:3])
    branch_grid.cell_data["branch_id"] = branch_labels_3d.reshape(-1, order="F")
    return branch_grid


def _select_connected_region(poly, ref_point=None):
    if poly is None or poly.n_cells == 0:
        return None
    poly = poly.compute_cell_sizes(area=True)
    conn = poly.connectivity()
    if conn.n_cells == 0 or "RegionId" not in conn.cell_data:
        return poly
    region_ids = np.asarray(conn.cell_data["RegionId"]).copy()
    areas = np.asarray(conn.cell_data["Area"]).copy() if "Area" in conn.cell_data else np.ones(conn.n_cells, dtype=float)
    centers = None
    ref = None
    if ref_point is not None:
        ref = np.asarray(ref_point, dtype=float).reshape(1, 3)
        cc = conn.cell_centers()
        centers = np.asarray(cc.points, dtype=float).copy() if cc is not None and cc.n_points == conn.n_cells else None

    best_region = None
    best_key = None
    for rid in np.unique(region_ids):
        mask = region_ids == rid
        s = float(np.sum(areas[mask]))
        if centers is not None and ref is not None and np.any(mask):
            region_centers = centers[mask]
            d = float(np.min(np.linalg.norm(region_centers - ref, axis=1)))
            key = (d, -s, int(rid))
        else:
            key = (0.0, -s, int(rid))
        if best_key is None or key < best_key:
            best_key = key
            best_region = int(rid)
    if best_region is None:
        return None
    out = conn.extract_cells(np.where(region_ids == best_region)[0])
    if out is None or out.n_cells == 0:
        return None
    return out.compute_cell_sizes(area=True)


def _slice_branch_region(mesh, normal, center_world, branch_grid, target_label):
    pg = mesh.slice(normal=np.asarray(normal, dtype=float), origin=center_world)
    if pg is None or pg.n_cells == 0:
        return None
    pg = pg.compute_cell_sizes(area=True)
    if branch_grid is None or target_label is None or int(target_label) <= 0:
        return pg
    centers = pg.cell_centers().sample(branch_grid)
    branch_ids = np.asarray(centers.point_data.get("branch_id", []))
    keep = np.where(branch_ids == int(target_label))[0]
    if not len(keep):
        return None
    pg = pg.extract_cells(keep)
    if pg is None or pg.n_cells == 0:
        return None
    return pg.compute_cell_sizes(area=True)


def extract_plane_cross_section(mask_xyz, plane, spacing, origin, branch_grid=None, target_label=None):
    mask_xyz = np.asarray(mask_xyz, dtype=bool)
    if not np.any(mask_xyz):
        return None
    mesh = create_uniform_grid(mask_xyz, spacing, origin=origin)
    mesh = mesh.threshold(0.1)
    if mesh.n_cells == 0:
        return None
    plane_center_world = (
        np.asarray(plane.center, dtype=float).reshape(3)
        + np.asarray(origin, dtype=float).reshape(3)
    )
    pg = _slice_branch_region(mesh, plane.normal, plane_center_world, branch_grid, target_label)
    if pg is None:
        return None
    return _select_connected_region(pg, ref_point=plane_center_world)


def create_uniform_field_grid(field, spacing, origin=(0, 0, 0), name="field"):
    field = np.asarray(field)
    if field.ndim < 3:
        raise ValueError(f"{name} must have at least 3 spatial dimensions, got {field.shape}")
    mesh = pv.ImageData()
    mesh.dimensions = np.array(field.shape[:3]) + 1
    mesh.spacing = tuple(np.asarray(spacing, dtype=float).reshape(-1)[:3])
    mesh.origin = tuple(np.asarray(origin, dtype=float).reshape(-1)[:3])
    if field.ndim == 3:
        mesh.cell_data[name] = field.flatten(order="F")
    else:
        mesh.cell_data[name] = field.reshape(-1, field.shape[-1], order="F")
    return mesh


def create_vector_volume_from_flow(flow_xyz3, spacing, origin=(0, 0, 0), scale=1.0):
    flow_xyz3 = np.asarray(flow_xyz3, dtype=np.float32)
    nx_, ny_, nz_, _ = flow_xyz3.shape
    grid = pv.ImageData(
        dimensions=(nx_, ny_, nz_),
        spacing=tuple(np.asarray(spacing, dtype=float).reshape(-1)[:3].tolist()),
        origin=tuple(np.asarray(origin, dtype=float).reshape(-1)[:3].tolist()),
    )
    vec = (flow_xyz3 * float(scale)).reshape(-1, 3, order="F")
    grid.point_data["vector"] = vec
    grid.point_data["speed"] = np.linalg.norm(vec, axis=1)
    grid.set_active_vectors("vector")
    return grid


def create_uniform_grid(mask, spacing, origin=(0, 0, 0), name="mask"):
    mesh = pv.ImageData()
    mesh.dimensions = np.array(mask.shape) + 1
    mesh.spacing = tuple(np.asarray(spacing, dtype=float).reshape(-1)[:3])
    mesh.origin = tuple(np.asarray(origin, dtype=float).reshape(-1)[:3])
    mesh.cell_data[name] = np.asarray(mask).flatten(order="F")
    return mesh


def create_uniform_vector(u, v, w, spacing, origin=(0, 0, 0)):
    vel = np.sqrt(u**2 + v**2 + w**2)
    mesh = pv.ImageData()
    mesh.dimensions = np.array(u.shape) + 1
    mesh.spacing = tuple(np.asarray(spacing, dtype=float).reshape(-1)[:3])
    mesh.origin = tuple(np.asarray(origin, dtype=float).reshape(-1)[:3])
    mesh.cell_data["u"] = u.flatten(order="F")
    mesh.cell_data["v"] = v.flatten(order="F")
    mesh.cell_data["w"] = w.flatten(order="F")
    mesh.cell_data["vector"] = np.stack([u.flatten(order="F"), v.flatten(order="F"), w.flatten(order="F")], axis=1)
    mesh.cell_data["Velocity"] = vel.flatten(order="F")
    mesh.set_active_scalars("Velocity")
    return mesh
