from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import copy
import itertools
import sys

from scipy.ndimage import (
    binary_closing,
    binary_dilation,
    binary_erosion,
    binary_opening,
    distance_transform_edt,
    find_objects,
    gaussian_filter,
    label,
)
import numpy as np

from pingu.core.models import SkeletonParams
from pingu.io.labels import static_label_frame
from pingu.runtime.tasks import check_cancelled


SKELETON_CC_CONNECTIVITY = 3


def _normalize_label_selection(labels):
    if labels is None:
        return None
    values = [labels] if np.isscalar(labels) else list(labels)
    arr = np.asarray(values)
    return {int(x) for x in arr.ravel().tolist() if int(x) != 0}


def filter_segmask_labels(segmask_raw, labels_to_keep=None, labels_to_remove=None):
    seg = np.asarray(segmask_raw).copy()
    keep = _normalize_label_selection(labels_to_keep)
    remove = _normalize_label_selection(labels_to_remove)
    if keep is not None:
        seg[~np.isin(seg, list(keep))] = 0
    if remove:
        seg[np.isin(seg, list(remove))] = 0
    return seg


def binarize_segmask(segmask_labels):
    return (np.asarray(segmask_labels) > 0).astype(bool)


def sparse_temporal_foreground(labels):
    if labels.ndim != 4 or labels.nbytes < 16 * 1024**2:
        return None
    occupied = np.any(labels, axis=3)
    bytes_per_point = 3 * np.dtype(np.intp).itemsize + labels.shape[3] * labels.itemsize
    if np.count_nonzero(occupied) * bytes_per_point > labels.nbytes // 4:
        return None
    points = np.nonzero(occupied)
    return points, labels[points]


def temporal_group_region(labels, values, foreground):
    if foreground is None:
        return (slice(None),) * 3, np.isin(labels, values)
    points, samples = foreground
    membership = np.isin(samples, values)
    active = membership.any(axis=1)
    if not np.any(active):
        return (slice(0, 0),) * 3, np.empty((0, 0, 0, labels.shape[3]), dtype=bool)
    group_points = [axis[active] for axis in points]
    box = tuple(slice(int(axis.min()), int(axis.max()) + 1) for axis in group_points)
    shape = tuple(extent.stop - extent.start for extent in box)
    mask = np.moveaxis(np.zeros((labels.shape[3],) + shape, dtype=bool), 0, -1)
    local_points = tuple(axis - extent.start for axis, extent in zip(group_points, box))
    mask[local_points] = membership[active]
    return box, mask


def merge_segmask_to_3d(segmask_binary_4d):
    seg = np.asarray(segmask_binary_4d, dtype=bool)
    if seg.ndim == 3:
        return seg
    return np.any(seg, axis=3)


def majority_vote_labels_3d(segmask_labels, *, backend="auto"):
    if backend not in {"auto", "cpu", "cuda"}:
        raise ValueError("Temporal voting backend must be auto, cpu or cuda")
    seg = np.asarray(segmask_labels, dtype=np.int16)
    if seg.ndim == 3:
        return seg.copy()
    if seg.ndim != 4:
        raise ValueError(f'segmentation labels must be 3D or 4D, got {seg.shape}')
    if not seg.size:
        raise ValueError('need at least one array to stack')
    static = static_label_frame(seg)
    if static is not None:
        return static.copy()
    if backend == "cuda" or (backend == "auto" and seg.size >= 262_144):
        from pingu.runtime.tasks import TaskCancelled
        try:
            return vote_labels_cuda(seg)
        except TaskCancelled:
            raise
        except Exception:
            if backend == "cuda":
                raise
    return _majority_vote_labels_cpu(seg)


def _majority_vote_labels_cpu(segmask_labels):
    seg = np.asarray(segmask_labels, dtype=np.int16)
    if seg.ndim == 3:
        return seg.copy()
    if seg.ndim != 4:
        raise ValueError(f'segmentation labels must be 3D or 4D, got {seg.shape}')
    histogram = vote_labels_histogram_cpu(seg)
    if histogram is not None:
        return histogram
    labels = np.unique(seg)
    if not len(labels):
        raise ValueError('need at least one array to stack')
    out = np.full(seg.shape[:3], labels[0], dtype=np.int16)
    best = np.sum(seg == labels[0], axis=3)
    for value in labels[1:]:
        counts = np.sum(seg == value, axis=3)
        wins = counts > best
        out[wins] = value
        np.maximum(best, counts, out=best)
    return out


def _label_components(mask, connectivity=3):
    m = np.asarray(mask, dtype=bool)
    if not np.any(m):
        return np.zeros(m.shape, dtype=np.int32), 0
    struct = np.ones((3, 3, 3), dtype=bool) if connectivity in (2, 3, 26) else None
    return label(m, structure=struct)


def _component_counts(mask, connectivity=3):
    lab, n = _label_components(mask, connectivity=connectivity)
    counts = np.bincount(lab.ravel(), minlength=int(n) + 1)
    if counts.size:
        counts[0] = 0
    return lab, counts


def component_volume_threshold_mm3(mask_3d, resolution, mode="absolute", min_volume_mm3=50.0, rel_min_ratio=0.01, connectivity=3):
    _lab, counts = _component_counts(mask_3d, connectivity=connectivity)
    if counts.size <= 1 or not np.any(counts[1:] > 0):
        return 0.0
    voxel_volume = float(np.prod(np.asarray(resolution, dtype=float).reshape(3)))
    largest = float(np.max(counts[1:]) * voxel_volume)
    abs_min = max(0.0, float(min_volume_mm3))
    mode_name = str(mode or "absolute").strip().lower()
    if mode_name == "largest":
        return largest
    if mode_name == "relative":
        return float(max(0.0, float(rel_min_ratio)) * largest)
    if mode_name == "hybrid":
        return float(max(abs_min, max(0.0, float(rel_min_ratio)) * largest))
    return float(abs_min)


def _component_keep_mask(counts, resolution, mode="absolute", min_volume_mm3=50.0, rel_min_ratio=0.01):
    keep = np.zeros(len(counts), dtype=bool)
    if counts.size <= 1 or not np.any(counts[1:] > 0):
        return keep
    mode_name = str(mode or "absolute").strip().lower()
    if mode_name == "largest":
        keep[int(np.argmax(counts[1:]) + 1)] = True
        return keep
    voxel_volume = float(np.prod(np.asarray(resolution, dtype=float).reshape(3)))
    largest = float(np.max(counts[1:]) * voxel_volume)
    abs_min = max(0.0, float(min_volume_mm3))
    if mode_name == "relative":
        threshold_mm3 = max(0.0, float(rel_min_ratio)) * largest
    elif mode_name == "hybrid":
        threshold_mm3 = max(abs_min, max(0.0, float(rel_min_ratio)) * largest)
    else:
        threshold_mm3 = abs_min
    keep = counts.astype(float) * voxel_volume + 1e-12 >= float(threshold_mm3)
    keep[0] = False
    return keep


def _filter_large_components_cuda(mask, resolution, mode, minimum, ratio, connectivity):
    if mask.size < 262_144 or str(mode).strip().lower() == "largest":
        return None
    try:
        import cupy as cp
        from cupyx.scipy.ndimage import label as cuda_label
        structure = np.ones((3, 3, 3), dtype=bool) if connectivity in (2, 3, 26) else None
        labels, count = cuda_label(cp.asarray(np.ascontiguousarray(mask)), structure=structure)
        counts = cp.asnumpy(cp.bincount(labels.ravel(), minlength=count + 1))
        counts[0] = 0
        keep = _component_keep_mask(counts, resolution, mode, minimum, ratio)
        return cp.asnumpy(cp.asarray(keep)[labels])
    except (ImportError, RuntimeError, MemoryError):
        return None


def filter_connected_components(mask_3d, resolution, mode="absolute", min_volume_mm3=50.0,
                                rel_min_ratio=0.01, connectivity=3, *, use_cuda=True):
    m = np.asarray(mask_3d, dtype=bool)
    if m.ndim != 3:
        raise ValueError(f"connected-component filtering expects a 3D mask, got {m.shape}")
    m = np.ascontiguousarray(m)
    region = _component_bbox(m)
    if region is None:
        return np.zeros(m.shape, dtype=bool)
    cropped = m[region]
    retained = None
    if use_cuda:
        retained = _filter_large_components_cuda(cropped, resolution, mode, min_volume_mm3, rel_min_ratio, connectivity)
    if retained is None:
        lab, counts = _component_counts(cropped, connectivity=connectivity)
        keep = _component_keep_mask(counts, resolution, mode, min_volume_mm3, rel_min_ratio)
        retained = keep[lab]
    if cropped.shape == m.shape:
        return retained
    output = np.zeros(m.shape, dtype=bool)
    output[region] = retained
    return output


def filter_temporal_group(group, resolution, **options):
    from pingu.runtime.resources import available_cpu_threads, bounded_workers
    from pingu.runtime.tasks import current_cancellation_token, task_scope

    frames = group.shape[3]
    if not group.size or not frames:
        return
    voxels = group[..., 0].size
    workers = bounded_workers(min(8, available_cpu_threads(), frames), 24 * voxels)
    if workers <= 1 or voxels < 8192:
        for frame in range(frames):
            check_cancelled()
            group[..., frame] = filter_connected_components(group[..., frame], resolution, **options)
        return
    token = current_cancellation_token()

    def process(frame):
        with task_scope(token):
            check_cancelled()
            group[..., frame] = filter_connected_components(group[..., frame], resolution, use_cuda=False, **options)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for _ in executor.map(process, range(frames)):
            check_cancelled()


def remove_small_cc_from_binary_mask(segmask_binary, resolution, min_cc_volume_mm3):
    seg = np.asarray(segmask_binary, dtype=bool).copy()
    if seg.ndim == 3:
        mask_3d = seg
    elif seg.ndim == 4:
        mask_3d = np.any(seg, axis=3)
    else:
        return seg
    resolution = np.asarray(resolution, dtype=float).reshape(3)
    voxel_volume = float(np.prod(resolution))
    lab, counts = _component_counts(mask_3d)
    remove = counts.astype(float) * voxel_volume < float(min_cc_volume_mm3)
    if remove.size:
        remove[0] = False
    remove_mask = remove[lab]
    if np.any(remove_mask):
        seg[remove_mask] = False
    return seg


def filter_labeled_components(segmask_labels_3d, resolution, mode="absolute", min_volume_mm3=50.0, rel_min_ratio=0.01):
    labels = np.asarray(segmask_labels_3d, dtype=np.int16).copy()
    if labels.ndim != 3:
        raise ValueError(f"labeled mask must be 3D, got {labels.shape}")
    for label_value in sorted(int(x) for x in np.unique(labels) if int(x) != 0):
        mask = labels == int(label_value)
        cleaned = filter_connected_components(
            mask,
            resolution,
            mode=mode,
            min_volume_mm3=min_volume_mm3,
            rel_min_ratio=rel_min_ratio,
        )
        labels[mask & ~np.asarray(cleaned, dtype=bool)] = 0
    return labels


def filter_4d_labeled_components(segmask_labels_4d, resolution, mode="absolute", min_volume_mm3=50.0, connectivity=3):
    labels = np.asarray(segmask_labels_4d, dtype=np.int16)
    if labels.ndim != 4:
        raise ValueError(f"4D labeled mask must be XYZT, got {labels.shape}")
    out = labels.copy()
    mode_name = str(mode or "absolute").strip().lower()
    if mode_name not in {"absolute", "largest"}:
        raise ValueError(f"unsupported 4D component cleanup mode: {mode!r}")
    for t in range(labels.shape[3]):
        check_cancelled()
        frame = np.ascontiguousarray(labels[..., t])
        minimum = int(frame.min(initial=0))
        indexed = frame
        if minimum < 0:
            indexed = np.where(frame != 0, frame.astype(np.int32) - minimum + 1, 0)
        for index, region in enumerate(find_objects(indexed) if frame.size else (), 1):
            if region is None:
                continue
            check_cancelled()
            label_value = index + minimum - 1 if minimum < 0 else index
            mask = frame[region] == label_value
            cleaned = filter_connected_components(
                mask, resolution, mode=mode_name,
                min_volume_mm3=float(min_volume_mm3), connectivity=connectivity,
            )
            out[region + (t,)][mask & ~cleaned] = 0
    return out


def _component_bbox(mask):
    array = np.asarray(mask, dtype=bool)
    extents = [np.flatnonzero(np.any(array, axis=axes))
               for axes in ((1, 2), (0, 2), (0, 1))]
    if not extents[0].size:
        return None
    return tuple(slice(int(indices[0]), int(indices[-1]) + 1) for indices in extents)


def _preprocess_single_component(mask_3d, params):
    m = np.asarray(mask_3d, dtype=bool).copy()
    if not np.any(m):
        return m
    if getattr(params, "dilation_iters", 0) > 0:
        m = binary_dilation(m, iterations=int(params.dilation_iters)).astype(bool)
    if getattr(params, "erosion_iters", 0) > 0:
        m = binary_erosion(m, iterations=int(params.erosion_iters)).astype(bool)
    if params.do_closing:
        m = binary_closing(m).astype(bool)
    if params.do_opening:
        m = binary_opening(m).astype(bool)
    if getattr(params, "closing_iters", 0) > 0:
        m = binary_closing(m, iterations=int(params.closing_iters)).astype(bool)
    if getattr(params, "opening_iters", 0) > 0:
        m = binary_opening(m, iterations=int(params.opening_iters)).astype(bool)
    if params.gaussian_enabled and params.gaussian_sigma > 0:
        m = gaussian_filter(m.astype(float), sigma=params.gaussian_sigma) > 0.5
    return m.astype(bool)


def skeleton_morphology_enabled(params):
    return (params.do_closing or params.do_opening
            or any(getattr(params, name, 0) > 0 for name in (
                "dilation_iters", "erosion_iters", "closing_iters", "opening_iters"))
            or (params.gaussian_enabled and params.gaussian_sigma > 0))


def preprocess_mask_for_skeleton(mask_3d, params=None, resolution=None, *, return_details=False,
                                 post_morphology=None):
    if params is None:
        params = SkeletonParams()
    m = np.asarray(mask_3d, dtype=bool).copy()
    if resolution is None:
        resolution = np.array([1.0, 1.0, 1.0])
    resolution = np.asarray(resolution, dtype=float).reshape(3)
    component_options = dict(
        mode=getattr(params, "cc_filter_mode", "absolute"),
        min_volume_mm3=getattr(params, "min_cc_volume_mm3", 200.0),
        rel_min_ratio=getattr(params, "cc_rel_min_ratio", 0.10),
        connectivity=SKELETON_CC_CONNECTIVITY,
    )
    remove_components = getattr(params, "remove_small_cc", False)
    if post_morphology is None and not skeleton_morphology_enabled(params):
        out = filter_connected_components(m, resolution, **component_options) if remove_components else m
        if return_details:
            return out, {"morphology_mask": m if remove_components else m.copy(),
                         "retained_source_mask": out.copy()}
        return out
    out = np.zeros_like(m, dtype=bool)
    bbox = _component_bbox(m)
    if bbox is not None:
        halo = (1 + int(getattr(params, "dilation_iters", 0))
                + int(getattr(params, "erosion_iters", 0))
                + 2 * (int(bool(params.do_closing)) + int(bool(params.do_opening))
                       + int(getattr(params, "closing_iters", 0))
                       + int(getattr(params, "opening_iters", 0))))
        if params.gaussian_enabled:
            halo += int(np.ceil(4 * params.gaussian_sigma))
        region = tuple(slice(max(0, sl.start - halo), min(m.shape[k], sl.stop + halo))
                       for k, sl in enumerate(bbox))
        padded = np.pad(m[region], halo)
        local = _preprocess_single_component(padded, params)
        out[region] = local[tuple(slice(halo, -halo) for _ in range(3))]
    if post_morphology is not None:
        out = np.asarray(post_morphology(out), dtype=bool)
    morphology_mask = out.copy()
    if remove_components:
        out = filter_connected_components(out, resolution, **component_options)
    if not return_details:
        return out.astype(bool)
    retained_source = np.zeros_like(m)
    source_labels, _ = _label_components(m, connectivity=SKELETON_CC_CONNECTIVITY)
    for component_id, region in enumerate(find_objects(source_labels), start=1):
        if region is None:
            continue
        source = source_labels[region] == component_id
        anchors = source & morphology_mask[region]
        if not np.any(anchors):
            continue
        surviving = anchors & out[region]
        if not np.any(surviving):
            continue
        if np.array_equal(anchors, surviving):
            retained_source[region] |= source
        else:
            nearest = distance_transform_edt(~anchors, sampling=resolution,
                                             return_distances=False, return_indices=True)
            retained_source[region] |= source & out[region][tuple(nearest)]
    return out.astype(bool), {"morphology_mask": morphology_mask,
                              "retained_source_mask": retained_source}


def largest_connected_component(mask, connectivity=3):
    m = np.asarray(mask).astype(bool)
    if not m.any():
        return m
    struct = np.ones((3, 3, 3), dtype=bool) if connectivity in (2, 3, 26) else None
    lab, n = label(m, structure=struct)
    if n <= 1:
        return m
    cnt = np.bincount(lab.ravel())
    cnt[0] = 0
    return lab == cnt.argmax()


def _contact_samples(labels, pairs, connectivity, mask=None):
    pairs = sorted({tuple(sorted(map(int, pair))) for pair in pairs})
    if not pairs:
        return
    labels = np.asarray(labels)
    values = np.unique(pairs)
    count = len(values)
    codes = np.asarray([np.searchsorted(values, a) * count + np.searchsorted(values, b)
                        for a, b in pairs])
    support = np.isin(labels, values)
    if mask is not None:
        support &= np.asarray(mask, dtype=bool)
    points = np.argwhere(support)
    first = labels[tuple(points.T)]
    for offset in itertools.product((-1, 0, 1), repeat=3):
        if offset <= (0, 0, 0) or (connectivity == 6 and sum(map(abs, offset)) != 1):
            continue
        neighbors = points + offset
        inside = np.all((neighbors >= 0) & (neighbors < labels.shape), axis=1)
        source, target = points[inside], neighbors[inside]
        a, b = first[inside], labels[tuple(target.T)]
        eligible = (a != b) & np.isin(b, values)
        if mask is not None:
            eligible &= np.asarray(mask)[tuple(target.T)]
        source, target, a, b = source[eligible], target[eligible], a[eligible], b[eligible]
        actual = (np.searchsorted(values, np.minimum(a, b)) * count
                  + np.searchsorted(values, np.maximum(a, b)))
        selected = np.isin(actual, codes)
        if np.any(selected):
            yield source[selected], target[selected], np.column_stack((
                np.minimum(a[selected], b[selected]), np.maximum(a[selected], b[selected])))


def label_contact_counts(labels, pairs, connectivity=26):
    counts = {}
    for _, _, contacts in _contact_samples(labels, pairs, connectivity):
        values, frequencies = np.unique(contacts, axis=0, return_counts=True)
        for pair, frequency in zip(values, frequencies):
            key = tuple(map(int, pair))
            counts[key] = counts.get(key, 0) + int(frequency)
    return counts


def cut_label_pair_contacts(mask, labels, pairs, connectivity=26):
    result = np.asarray(mask, dtype=bool).copy()
    for source, target, _ in _contact_samples(labels, pairs, connectivity, mask):
        result[tuple(source.T)] = False
        result[tuple(target.T)] = False
    return result


def merge_groups_on_contacts(specs, configured, label_map, labels, params_for_group, *, independent_labels=()):
    parents = list(range(len(specs)))

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    owners = {name: index for index, spec in enumerate(specs) for name in spec['source_groups']}
    rules, evidence = [], []
    for name, config in configured.items():
        for target, raw_pairs in config.get('merge_contacts', {}).items():
            if name not in owners or target not in owners or owners[name] == owners[target]:
                continue
            left, right = owners[name], owners[target]
            pairs = []
            for raw_pair in raw_pairs:
                if not isinstance(raw_pair, (list, tuple)) or len(raw_pair) != 2:
                    raise ValueError('merge_contacts entries must be pairs of label names or IDs')
                try:
                    a, b = (int(label_map.get(value, value)) for value in raw_pair)
                except (TypeError, ValueError):
                    continue
                if a in independent_labels or b in independent_labels:
                    continue
                if ((a in specs[left]['labels'] and b in specs[right]['labels']) or
                        (b in specs[left]['labels'] and a in specs[right]['labels'])):
                    pairs.append(tuple(sorted((a, b))))
            rules.append((left, right, pairs))
            connectivity = params_for_group(specs[min(left, right)]['name']).graph_connectivity
            contacts = label_contact_counts(labels, pairs, connectivity)
            if contacts:
                a, b = sorted((root(left), root(right)))
                parents[b] = a
                evidence.extend({'groups': [name, target], 'labels': list(pair),
                                 'neighbor_count': count, 'connectivity': connectivity}
                                for pair, count in sorted(contacts.items()))
    result = []
    for index, spec in enumerate(specs):
        if root(index) != index:
            continue
        members = [i for i in range(len(specs)) if root(i) == index]
        merged = copy.deepcopy(spec)
        if len(members) > 1:
            allowed = {pair for a, b, pairs in rules if a in members and b in members for pair in pairs}
            blocked = {tuple(sorted((a, b))) for i, j in itertools.combinations(members, 2)
                       for a in specs[i]['labels'] for b in specs[j]['labels']} - allowed
            merged['labels'] = sorted({value for i in members for value in specs[i]['labels']})
            merged['source_groups'] = [name for i in members for name in specs[i]['source_groups']]
            merged['contact_merge'] = {
                'source_groups': copy.deepcopy([specs[i] for i in members]),
                'allowed_label_pairs': [list(pair) for pair in sorted(allowed)],
                'blocked_label_pairs': [list(pair) for pair in sorted(blocked)],
                'contacts': [row for row in evidence if all(name in merged['source_groups'] for name in row['groups'])],
            }
        result.append(merged)
    return result


def vote_labels_histogram_cpu(labels, *, chunk_bytes=32 * 1024 ** 2):
    labels = np.asarray(labels, dtype=np.int16)
    if labels.ndim != 4 or not labels.size:
        raise ValueError("Temporal histogram voting requires nonempty XYZT labels")
    low, high = int(labels.min()), int(labels.max())
    label_count = high - low + 1
    if label_count > 256:
        return None
    frames = int(labels.shape[3])
    bytes_per_voxel = 8 * (frames + label_count + 6)
    chunk = max(1, min(65_536, int(chunk_bytes) // bytes_per_voxel))
    spatial_shape = labels.shape[:3]
    voxels = int(np.prod(spatial_shape))
    result = np.empty(spatial_shape, dtype=np.int16)
    output = result.reshape(-1)
    flat = labels.reshape(voxels, frames) if labels.flags.c_contiguous else None
    for first in range(0, voxels, chunk):
        last = min(first + chunk, voxels)
        if flat is None:
            coordinates = np.unravel_index(np.arange(first, last), spatial_shape)
            encoded = labels[coordinates].astype(np.int64)
        else:
            encoded = flat[first:last].astype(np.int64)
        encoded -= low
        encoded += np.arange(last - first, dtype=np.int64)[:, None] * label_count
        counts = np.bincount(encoded.reshape(-1), minlength=(last - first) * label_count)
        output[first:last] = counts.reshape(last - first, label_count).argmax(axis=1) + low
    return result


_SOURCE = r'''
extern "C" __global__ void temporal_mode(const short* source, short* output,
                                         const long long voxels, const int frames,
                                         const long long voxel_stride, const long long frame_stride) {
    const long long voxel = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (voxel >= voxels) return;
    const long long start = voxel * voxel_stride;
    short best = 32767;
    int best_count = -1;
    for (int t = 0; t < frames; ++t) {
        const short candidate = source[start + t * frame_stride];
        if (best_count >= 0 && candidate == best) continue;
        int count = 0;
        for (int j = 0; j < frames; ++j) count += source[start + j * frame_stride] == candidate;
        if (count > best_count || (count == best_count && candidate < best)) {
            best_count = count;
            best = candidate;
        }
        if (best_count > frames / 2) break;
    }
    output[voxel] = best;
}
'''


@lru_cache(maxsize=1)
def _kernel():
    if sys.platform == 'win32':
        try:
            import torch
        except ImportError:
            pass
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount() < 1:
        raise RuntimeError('CUDA device unavailable')
    return cp.RawKernel(_SOURCE, 'temporal_mode', options=('--std=c++11',))


def vote_labels_cuda(labels, *, chunk_bytes=64 * 1024 ** 2):
    kernel = _kernel()
    import cupy as cp
    labels = np.asarray(labels, np.int16)
    if labels.ndim != 4 or not labels.size:
        raise ValueError('CUDA temporal mode requires nonempty XYZT labels')
    free, _ = cp.cuda.runtime.memGetInfo()
    budget = min(int(chunk_bytes), int(free)//8)
    row_bytes = int(np.prod(labels.shape[1:], dtype=np.int64)) * 2
    if row_bytes * 2 > free or budget < 1024:
        raise RuntimeError('Insufficient free CUDA memory for temporal voting')
    rows = max(1, budget // max(row_bytes, 1))
    result = np.empty(labels.shape[:3], np.int16)
    phase_major = np.moveaxis(labels, -1, 0).flags.c_contiguous
    frames = labels.shape[3]
    with cp.cuda.Stream(non_blocking=True):
        for first in range(0, labels.shape[0], rows):
            check_cancelled()
            last = min(first + rows, labels.shape[0])
            slab = labels[first:last]
            output = cp.empty(slab.shape[:3], dtype=cp.int16)
            count = int(output.size)
            if phase_major:
                data = np.moveaxis(slab, -1, 0)
                voxel_stride, frame_stride = 1, count
            else:
                data = slab
                voxel_stride, frame_stride = frames, 1
            source = cp.asarray(np.ascontiguousarray(data))
            kernel(((count + 255)//256,), (256,),
                   (source, output, np.int64(count), np.int32(frames),
                    np.int64(voxel_stride), np.int64(frame_stride)))
            result[first:last] = cp.asnumpy(output)
    return result


def _fraction(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def build_segmentation_preprocess_qc(raw, vote_input, voted, retained, processed,
                                    *, resolution, label_map=None, label_groups=None,
                                    group_specs=(), processed_groups=None, temporal_group_mask=None,
                                    morphology_groups=None):
    raw = np.asarray(raw)
    source = np.asarray(vote_input)
    same_input = raw is source
    if raw.ndim == 3:
        raw = raw[..., None]
    if same_input:
        source = raw
    elif source.ndim == 3:
        source = source[..., None]
    voted, retained = np.asarray(voted), np.asarray(retained)
    processed = np.asarray(processed, dtype=bool)
    names = {int(value): str(name) for name, value in dict(label_map or {}).items()}
    groups = {}
    for name, config in dict(label_groups or {}).items():
        for value in config.get("labels", []):
            groups.setdefault(int(value), []).append(str(name))
    for spec in group_specs:
        for value in spec["labels"]:
            groups[int(value)] = [str(spec["name"])]

    def destinations(winners, denominator):
        values, counts = np.unique(winners, return_counts=True)
        return [{"label": int(value), "label_name": names.get(int(value), "background" if int(value) == 0 else f"label_{value}"),
                 "voxel_count": int(count), "fraction": _fraction(int(count), denominator)}
                for value, count in zip(values, counts)]

    records = []
    boxed = _label_support_boxes(raw, source, voted, retained)
    if boxed is None:
        values = sorted(set(int(value) for value in np.unique(raw) if int(value) > 0)
                        | set(int(value) for value in np.unique(source) if int(value) > 0))
        boxes = None
    else:
        values, boxes = boxed
    for value in values:
        if boxes is None:
            raw_presence = raw == value
            presence = raw_presence if same_input else source == value
            support = np.any(raw_presence, axis=3) | np.any(presence, axis=3)
            support |= (voted == value) | (retained == value)
            region = find_objects(support, max_label=1)[0]
            raw_presence = raw_presence[region]
            presence = raw_presence if same_input else presence[region]
        else:
            region = boxes[value]
            raw_presence = raw[region] == value
            presence = raw_presence if same_input else source[region] == value
        voted_local, retained_local = voted[region], retained[region]
        union = np.any(presence, axis=3)
        raw_union = union if same_input else np.any(raw_presence, axis=3)
        active = union | raw_union | (voted_local == value) | (retained_local == value)
        raw_presence = raw_presence[active]
        presence = raw_presence if same_input else presence[active]
        union = union[active]
        raw_union_count = int(np.count_nonzero(raw_union))
        union_count = int(np.count_nonzero(union))
        raw_counts = np.count_nonzero(raw_presence, axis=0)
        counts = raw_counts if same_input else np.count_nonzero(presence, axis=0)
        voted_local, retained_local = voted_local[active], retained_local[active]
        winner, kept = voted_local == value, retained_local == value
        processed_for_label = processed[region][active]
        if processed_groups is not None and groups.get(value):
            processed_for_label = np.zeros(voted_local.shape, dtype=bool)
            for group in groups[value]:
                if group in processed_groups:
                    processed_for_label |= np.asarray(processed_groups[group], dtype=bool)[region][active]
        voted_count, kept_count = int(np.count_nonzero(winner)), int(np.count_nonzero(kept))
        union_lost = union & ~winner
        lost_count = int(np.count_nonzero(union_lost))
        component_removed = int(np.count_nonzero(winner & ~kept))
        morphology_removed = int(np.count_nonzero(kept & ~processed_for_label))
        morphology_for_label = None
        if morphology_groups is not None:
            morphology_for_label = np.zeros(voted_local.shape, dtype=bool)
            for group in groups.get(value, []):
                if group in morphology_groups:
                    morphology_for_label |= np.asarray(morphology_groups[group], dtype=bool)[region][active]
            component_removed = int(np.count_nonzero(winner & morphology_for_label & ~processed_for_label))
            morphology_removed = int(np.count_nonzero(winner & ~morphology_for_label))
        component_input = voted_count if morphology_for_label is None else int(np.count_nonzero(winner & morphology_for_label))
        morphology_input = kept_count if morphology_for_label is None else voted_count
        temporal_local = None if temporal_group_mask is None else np.asarray(temporal_group_mask)[region][active]
        phases = []
        for phase_index in range(source.shape[3]):
            current = presence[..., phase_index]
            original_count, count = int(raw_counts[phase_index]), int(counts[phase_index])
            overlap = int(np.count_nonzero(current & winner))
            removed = count - overlap
            cleanup_removed = 0 if same_input else original_count - int(np.count_nonzero(raw_presence[..., phase_index] & current))
            loss = current & ~winner
            background = int(np.count_nonzero(loss & (voted_local == 0)))
            phase_component_removed = int(np.count_nonzero(current & winner & ~kept))
            phase_component_input = overlap
            if morphology_for_label is not None:
                phase_component_input = int(np.count_nonzero(current & winner & morphology_for_label))
                phase_component_removed = int(np.count_nonzero(current & winner & morphology_for_label & ~processed_for_label))
            temporal_kept = None if temporal_local is None else int(np.count_nonzero(
                current & temporal_local[:, min(phase_index, temporal_local.shape[1] - 1)]
            ))
            phases.append({
                "phase_index": int(phase_index),
                "input_voxels": original_count, "vote_input_voxels": count,
                "cleanup_removed_voxels": cleanup_removed,
                "cleanup_removed_fraction": _fraction(cleanup_removed, original_count),
                "vote_overlap_voxels": overlap, "vote_removed_voxels": removed,
                "vote_removed_fraction": _fraction(removed, count),
                "vote_added_voxels": voted_count - overlap,
                "vote_removed_to_background_voxels": background,
                "vote_removed_to_other_labels_voxels": removed - background,
                "vote_destinations": destinations(voted_local[loss], count),
                "component_removed_voxels": phase_component_removed,
                "component_removed_fraction": _fraction(phase_component_removed, phase_component_input),
                "retained_overlap_voxels": int(np.count_nonzero(current & kept)),
                "temporal_group_retained_voxels": temporal_kept,
                "temporal_group_removed_voxels": None if temporal_kept is None else count - temporal_kept,
                "temporal_group_removed_fraction": None if temporal_kept is None else _fraction(count - temporal_kept, count),
            })
        if not union_count:
            status = "removed_by_4d_cleanup"
        elif not voted_count:
            status = "removed_by_majority_vote"
        elif morphology_for_label is not None and not component_input:
            status = "removed_by_skeleton_preprocessing"
        elif not kept_count:
            status = "removed_by_group_component_filter"
        elif not np.any(kept & processed_for_label):
            status = "removed_by_skeleton_preprocessing"
        elif lost_count or component_removed or morphology_removed or np.any(raw_counts != counts):
            status = "partial_loss"
        else:
            status = "retained"
        records.append({
            "label": value, "label_name": names.get(value, f"label_{value}"),
            "group_names": groups.get(value, []), "status": status,
            "input_union_voxels": raw_union_count, "vote_input_union_voxels": union_count,
            "voted_voxels": voted_count, "retained_group_voxels": kept_count,
            "skeleton_input_voxels": int(np.count_nonzero(kept & processed_for_label)),
            "vote_removed_union_voxels": lost_count,
            "vote_removed_union_fraction": _fraction(lost_count, union_count),
            "vote_destinations": destinations(voted_local[union_lost], union_count),
            "component_removed_voxels": component_removed,
            "component_removed_fraction": _fraction(component_removed, component_input),
            "morphology_removed_voxels": morphology_removed,
            "morphology_removed_fraction": _fraction(morphology_removed, morphology_input),
            "phases": phases,
        })
    return {
        "schema": "pingu.segmentation_preprocess_qc.v1",
        "spatial_shape": list(voted.shape), "phase_count": int(source.shape[3]),
        "voxel_volume_mm3": float(np.prod(np.asarray(resolution, dtype=float))),
        "voting": {"method": "per_voxel_most_frequent_label", "background_included": True,
                   "tie_break": "lowest_numeric_label", "affects": "3d_topology_and_group_label_availability",
                   "source_4d_labels_unchanged": True},
        "denominators": {
            "vote_removed_union_fraction": "spatial union of this label in the voting input",
            "phase_vote_removed_fraction": "this label in this phase of the voting input",
            "phase_cleanup_removed_fraction": "this label in this phase before 4D cleanup",
            "component_removed_fraction": "this label after morphology" if morphology_groups is not None else "this label in the voted 3D volume",
            "phase_component_removed_fraction": "this phase's label voxels that survived voting and morphology" if morphology_groups is not None else "this phase's label voxels that survived voting",
            "morphology_removed_fraction": "this label in the voted 3D volume" if morphology_groups is not None else "this label after merged-group component filtering",
            "phase_temporal_group_removed_fraction": "this phase's label in the voting input, compared with the downstream temporal group mask",
        },
        "labels": records,
    }


def _label_support_boxes(raw, source, voted, retained):
    arrays = (raw, source, voted, retained)
    if any(array.dtype.kind not in "iub" for array in arrays):
        return None
    largest = int(raw.max(initial=0))
    if raw is not source:
        largest = max(largest, int(source.max(initial=0)))
    if largest > 4096:
        return None
    if largest <= 0:
        return [], {}
    raw_boxes = find_objects(raw, max_label=largest)
    source_boxes = raw_boxes if source is raw else find_objects(source, max_label=largest)
    voted_boxes = find_objects(voted, max_label=largest)
    retained_boxes = find_objects(retained, max_label=largest)
    values, boxes = [], {}
    for index in range(largest):
        if raw_boxes[index] is None and source_boxes[index] is None:
            continue
        regions = [region[:3] for region in (
            raw_boxes[index], source_boxes[index], voted_boxes[index], retained_boxes[index]
        ) if region is not None]
        value = index + 1
        values.append(value)
        boxes[value] = tuple(
            slice(min(region[axis].start for region in regions),
                  max(region[axis].stop for region in regions))
            for axis in range(3)
        )
    return values, boxes
