from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os

from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import h5py
import nibabel as nib
import numpy as np

from pingu.algorithms.data.h5_index import (
    _case_segmentation_dataset,
    _coerce_h5_text_array,
    _discover_h5_data_group_names,
    _find_h5_attr,
    _find_h5_dataset,
    _is_h5_data_group_candidate,
    _read_h5_value_from_scopes,
    _resolve_h5_data_group,
    _stored_patient_grid,
)
from pingu.algorithms.data.normalization import _reorient_spatial_only
from pingu.io.grid import CANONICAL_AXES, GridSpec
from pingu.io.labels import checked_labels, label_time_view, static_label_frame
from pingu.runtime.resources import available_cpu_threads, bounded_workers
from pingu.runtime.tasks import check_cancelled, current_cancellation_token, task_scope


def segmentation_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def collapse_segmentation_to_3d(segmentation):
    seg = np.asarray(segmentation, dtype=np.int16)
    if seg.ndim == 3:
        return seg.copy()
    if seg.ndim != 4:
        raise ValueError(f"segmentation must be 3D or 4D, got shape={seg.shape}")
    return np.max(seg, axis=3).astype(np.int16)


def broadcast_segmentation_to_time(labels_3d, time_count):
    labels = np.asarray(labels_3d, dtype=np.int16)
    if labels.ndim != 3:
        raise ValueError(f"labels_3d must be 3D, got shape={labels.shape}")
    nt = max(1, int(time_count))
    return label_time_view(labels, nt)


def normalize_segmentation_volume(segmentation, spatial_shape=None, time_count=1):
    seg = checked_labels(segmentation)
    if spatial_shape is not None and tuple(seg.shape[:3]) != tuple(int(x) for x in spatial_shape):
        raise ValueError(
            f"segmentation spatial shape mismatch: got {seg.shape[:3]} expected {tuple(spatial_shape)}"
        )
    if seg.ndim == 3:
        return label_time_view(seg, max(1, int(time_count)))
    if seg.ndim != 4:
        raise ValueError(f"segmentation must be 3D or 4D, got shape={seg.shape}")
    nt = max(1, int(time_count))
    if seg.shape[3] == nt:
        return label_time_view(seg, nt)
    if seg.shape[3] == 1:
        return label_time_view(seg, nt)
    if nt == 1:
        return seg.copy()
    raise ValueError(f"segmentation time count mismatch: got {seg.shape[3]} expected {nt}")


def _collect_h5_datasets(handle):
    datasets = []

    def _visitor(name, obj):
        if isinstance(obj, h5py.Dataset):
            datasets.append((name, obj))

    handle.visititems(_visitor)
    return datasets


def _load_segmentation_from_h5(path):
    with h5py.File(path, "r") as f:
        preferred = []
        for name, ds in _collect_h5_datasets(f):
            lname = name.lower()
            if lname.rsplit('/', 1)[-1] in ('segmentation', 'segmask', 'seg'):
                preferred.append((name, ds))
        if preferred:
            selected = preferred[0]
            if len(preferred) > 1:
                raise ValueError('The H5 contains several segmentation datasets. Export the intended mask as a separate file.')
        else:
            datasets = _collect_h5_datasets(f)
            selected = datasets[0] if len(datasets) == 1 else None
        if selected is not None:
            name, dataset = selected
            group = dataset.parent
            scopes = (group,) if group == f or _is_h5_data_group_candidate(f) else (group, f)
            def metadata(key):
                value = _find_h5_attr(dataset, key)
                return _read_h5_value_from_scopes(scopes, key) if value is None else value

            spacing, origin, axes = (metadata(key) for key in ('Resolution', 'Origin', 'SpatialOrder'))
            geometry = {}
            dataset_affine = _find_h5_attr(dataset, "StoredAffineRAS")
            grid = (_stored_patient_grid(group, dataset.shape[:3]) if dataset_affine is None
                    else GridSpec(dataset.shape[:3], dataset_affine))
            if grid is not None:
                geometry["affine"] = grid.affine.tolist()
                spacing, origin = grid.spacing, grid.origin
            if spacing is not None:
                geometry['resolution'] = np.asarray(spacing, dtype=float).reshape(3).tolist()
            if origin is not None:
                geometry['origin'] = np.asarray(origin, dtype=float).reshape(3).tolist()
            if axes is not None:
                geometry['spatial_order'] = _coerce_h5_text_array(axes, CANONICAL_AXES).tolist()
                convention = _coerce_h5_text_array(metadata('OriginConvention'), ('canonical_voxel_center',))
                if convention.size != 1 or convention[0].lower() not in ('canonical_voxel_center', 'stored_voxel_center'):
                    raise ValueError('Unsupported segmentation H5 OriginConvention')
                geometry['origin_convention'] = convention[0].lower()
            saved = dataset.attrs.get('provenance_json', f.attrs.get('provenance_json', '{}'))
            try:
                saved = json.loads(saved)
            except (TypeError, ValueError):
                saved = None
            if isinstance(saved, dict) and saved.get('grid'):
                geometry['grid'] = saved['grid']
            return dataset[...], name, geometry
    raise ValueError(f"could not find a segmentation dataset in {path}")


def load_segmentation_file(path, spatial_shape=None, time_count=1):
    path = str(path)
    lower_path = path.lower()
    ext = ".nii.gz" if lower_path.endswith(".nii.gz") else os.path.splitext(path)[1].lower()
    dataset_name = ""
    geometry = {}
    if ext == ".npy":
        arr = np.load(path, allow_pickle=False)
    elif ext == ".npz":
        with np.load(path, allow_pickle=False) as payload:
            keys = list(payload.keys())
            if not keys:
                raise ValueError(f"npz file has no arrays: {path}")
            dataset_name = next((key for key in ('segmentation', 'segmask', 'labels', 'arr_0') if key in keys), keys[0])
            arr = payload[dataset_name]
    elif ext in (".h5", ".hdf5"):
        arr, dataset_name, geometry = _load_segmentation_from_h5(path)
    elif ext in (".nii", ".nii.gz"):
        image = nib.load(path)
        arr = np.asanyarray(image.dataobj)
        if arr.ndim not in (3, 4):
            raise ValueError(f"NIfTI segmentation must be 3D or 4D, got shape={arr.shape}")
        dataset_name = "nifti"
        unit, _ = image.header.get_xyzt_units()
        affine = image.affine.copy()
        affine[:3] *= {'meter': 1000., 'micron': .001}.get(unit, 1.)
        grid = GridSpec(arr.shape[:3], affine)
        geometry.update(resolution=grid.spacing.tolist(), origin=grid.origin.tolist(), affine=grid.affine.tolist())
    elif ext == '.nrrd':
        try:
            import nrrd
        except ImportError as exc:
            raise ValueError('Install pynrrd to import an NRRD segmentation.') from exc
        values, nrrd_header = nrrd.read(path, index_order='F')
        if values.ndim not in (3, 4):
            raise ValueError(f"NRRD segmentation must be 3D or 4D, got shape={values.shape}")
        directions = np.array([
            direction if direction is not None else (np.nan, np.nan, np.nan)
            for direction in nrrd_header.get('space directions', ())
        ], dtype=float)
        space = str(nrrd_header.get('space', '')).lower()
        if (directions.shape != (values.ndim, 3)
                or space not in ('right-anterior-superior', 'left-posterior-superior', 'ras', 'lps')):
            raise ValueError('NRRD segmentation must declare three spatial directions in RAS or LPS.')
        spatial = np.isfinite(directions).all(axis=1)
        if spatial.sum() != 3 or not np.isnan(directions[~spatial]).all():
            raise ValueError('NRRD segmentation must declare three spatial axes and at most one non-spatial phase axis.')
        arr = np.moveaxis(values, np.flatnonzero(spatial), (0, 1, 2))
        affine = np.eye(4, dtype=float)
        affine[:3, :3] = directions[spatial].T
        affine[:3, 3] = nrrd_header.get('space origin', (0., 0., 0.))
        units = nrrd_header.get("space units", ["mm"] * 3)
        millimetres = {"mm": 1., "millimeter": 1., "millimeters": 1., "millimetre": 1., "millimetres": 1.,
                       "cm": 10., "centimeter": 10., "centimeters": 10., "m": 1000., "meter": 1000.,
                       "meters": 1000., "um": .001, "µm": .001, "micron": .001, "microns": .001}
        scales = [millimetres.get(str(unit).strip().lower()) for unit in units]
        if len(scales) != 3 or None in scales:
            raise ValueError(f"Unrecognized NRRD spatial units: {units}")
        affine[:3] *= np.asarray(scales)[:, None]
        if space in ('left-posterior-superior', 'lps'):
            affine[:2] *= -1
        grid = GridSpec(arr.shape[:3], affine)
        dataset_name = 'nrrd'
        geometry.update(resolution=grid.spacing.tolist(), origin=grid.origin.tolist(), affine=grid.affine.tolist())
    else:
        raise ValueError(f"unsupported segmentation file type: {path}")

    seg = normalize_segmentation_volume(arr, spatial_shape=spatial_shape, time_count=time_count)
    provenance = {
        "source": "import",
        "path": os.path.abspath(path),
        "dataset": dataset_name,
        "created_at": segmentation_timestamp(),
    }
    provenance.update(geometry)
    return seg, provenance


def segmentation_alignment(labels, provenance, target):
    if 'affine' in provenance:
        source = GridSpec(labels.shape[:3], provenance['affine'])
    elif any(key in provenance for key in ('resolution', 'origin', 'spatial_order')):
        spacing = provenance.get('resolution', target.spacing)
        origin = provenance.get('origin', target.origin)
        axes = provenance.get('spatial_order', CANONICAL_AXES)
        if provenance.get('origin_convention') == 'canonical_voxel_center':
            offset = GridSpec.axis_aligned(labels.shape[:3], spacing, (0., 0., 0.), axes=axes).canonical_origin()
            origin = np.asarray(origin) - offset
        source = GridSpec.axis_aligned(labels.shape[:3], spacing, origin, axes=axes)
    elif labels.shape[:3] == target.shape:
        return 'assumed_same_grid', target
    else:
        raise ValueError('This mask has no physical geometry. Use a matching label array or export it with an affine.')
    if source.matches(target):
        return 'same_grid', source
    transform = source.transform_from(target)
    matrix = transform[:3, :3]
    integer = np.rint(matrix).astype(int)
    if (np.allclose(matrix, integer, atol=1e-5, rtol=0)
            and np.all(np.abs(integer).sum(axis=0) == 1)
            and np.all(np.abs(integer).sum(axis=1) == 1)):
        axes = np.argmax(np.abs(integer), axis=0)
        flipped = integer[axes, np.arange(3)] < 0
        offset = np.zeros(3, dtype=float)
        offset[axes[flipped]] = np.asarray(source.shape)[axes[flipped]] - 1
        if (tuple(np.asarray(source.shape)[axes]) == target.shape
                and np.allclose(transform[:3, 3], offset, atol=1e-4, rtol=0)):
            return 'reorient', source
    return 'resample', source


def align_segmentation(labels, source, target, mode):
    if mode in ('same_grid', 'assumed_same_grid'):
        return labels
    transform = source.transform_from(target)
    if mode == 'reorient':
        axes = np.argmax(np.abs(transform[:3, :3]), axis=0)
        aligned = np.transpose(labels, (*axes, *range(3, labels.ndim)))
        flipped = np.flatnonzero(transform[axes, np.arange(3)] < 0)
        return np.flip(aligned, axis=tuple(flipped))
    if mode != 'resample':
        raise ValueError(f'Unknown segmentation alignment {mode!r}')
    from scipy.ndimage import affine_transform

    def sample(frame):
        return affine_transform(frame, transform, output_shape=target.shape,
                                order=0, mode='grid-constant', cval=0, prefilter=False)

    static = static_label_frame(labels)
    if static is not None:
        result = sample(static)
    else:
        result = np.empty(target.shape + (labels.shape[3],), dtype=np.int16)
        for phase in range(labels.shape[3]):
            result[..., phase] = sample(labels[..., phase])
    if np.any(labels) and not np.any(result):
        raise ValueError('The imported foreground does not overlap any target voxel centres. Check its affine and registration.')
    return label_time_view(result, labels.shape[3], copy=False) if labels.ndim == 4 else result


def _export_grid(shape, resolution, origin, affine):
    if affine is not None:
        return GridSpec(shape, affine)
    spacing = np.asarray(resolution if resolution is not None else (1., 1., 1.), dtype=float).reshape(-1)[:3]
    translation = np.asarray(origin if origin is not None else (0., 0., 0.), dtype=float).reshape(-1)[:3]
    return GridSpec.axis_aligned(shape, np.where(np.isfinite(spacing) & (spacing > 0), spacing, 1.),
                                 np.where(np.isfinite(translation), translation, 0.))


def save_segmentation_file(path, segmentation, resolution=None, origin=None, provenance=None, *, affine=None):
    arr = checked_labels(segmentation)
    path = str(path)
    lower_path = path.lower()
    ext = ".nii.gz" if lower_path.endswith(".nii.gz") else os.path.splitext(path)[1].lower()
    if ext == ".npy":
        np.save(path, arr)
        return path
    if ext == ".npz":
        np.savez_compressed(path, segmentation=arr)
        return path
    grid = _export_grid(arr.shape[:3], resolution, origin, affine)
    if ext in (".nii", ".nii.gz"):
        image = nib.Nifti1Image(arr, grid.affine)
        image.header.set_xyzt_units('mm')
        if provenance:
            image.header["descrip"] = json.dumps(provenance, ensure_ascii=True)[:79]
        nib.save(image, path)
        return path
    if ext not in (".h5", ".hdf5"):
        raise ValueError(f"unsupported segmentation save type: {path}")
    with h5py.File(path, "w") as f:
        f["segmentation"] = arr
        if affine is not None:
            f["StoredAffineRAS"] = grid.affine
            f.attrs["OriginConvention"] = "stored_voxel_center"
        if resolution is not None or affine is not None:
            f["Resolution"] = grid.spacing.astype(np.float32)
        if origin is not None or affine is not None:
            f["Origin"] = grid.origin.astype(np.float32)
        if provenance:
            f.attrs["provenance_json"] = json.dumps(provenance, ensure_ascii=False)
    return path


def save_nifti_volume(path, volume, resolution=None, origin=None, *, affine=None):
    arr = np.asarray(volume)
    if arr.ndim not in (3, 4):
        raise ValueError(f"NIfTI volume must be 3D or 4D, got shape={arr.shape}")
    grid = _export_grid(arr.shape[:3], resolution, origin, affine)
    image = nib.Nifti1Image(np.asarray(arr, dtype=np.float32), grid.affine)
    image.header.set_xyzt_units("mm")
    nib.save(image, str(path))
    return str(path)


def save_segmentation_to_source_h5(path, segmentation, resolution=None, origin=None, provenance=None, dataset_name="segmask", source_spatial_order=None, source_group=None):
    native_internal = np.asarray(segmentation, dtype=np.int16)
    source_order = tuple(str(x).upper() for x in (source_spatial_order or ()))
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".h5", ".hdf5"):
        raise ValueError(f"source segmentation cache requires an H5 input: {path}")
    with h5py.File(path, "r+") as handle:
        group, group_name = _resolve_h5_data_group(handle, source_group=source_group)
        image = _find_h5_dataset(group, "img_complex", "flow", "img")
        raw_grid = _stored_patient_grid(group, image.shape[:3]) if image is not None else None
        if raw_grid is not None and not source_order:
            axes = _read_h5_value_from_scopes((group, handle), "SpatialOrder")
            source_order = tuple(_coerce_h5_text_array(axes, ("FH", "AP", "LR")))
        arr = native_internal
        if source_order and source_order != CANONICAL_AXES:
            arr = _reorient_spatial_only(arr, CANONICAL_AXES, source_order)
        arr = np.ascontiguousarray(arr, dtype=np.int16)
        if raw_grid is not None and arr.shape[:3] != raw_grid.shape:
            raise ValueError("The segmentation does not match the selected acquisition's stored voxel grid")
        target_name = str(dataset_name or "segmask")
        if "/" in target_name or target_name in {".", ".."}:
            raise ValueError("Segmentation cache names must be local to the selected H5 group")
        existing = _find_h5_dataset(group, "segmask", "segmentation", "seg", target_name)
        if existing is not None:
            target_name = existing.name.rsplit("/", 1)[-1]
        geometry_name = target_name + "_geometry1mm"
        names = (target_name, geometry_name, geometry_name + "_4d")
        staged = handle.create_group(None)
        ds = staged.create_dataset(target_name, data=arr, compression="gzip")
        geometry_path = (provenance or {}).get("geometry_cache_path")
        if geometry_path:
            from pingu.algorithms.geometry import read_geometry_cache, segmentation_digest
            try:
                labels, info = read_geometry_cache(geometry_path)
                if info.get("native_sha256") == segmentation_digest(native_internal):
                    info["origin_mm"] = np.asarray(origin if origin is not None else (0, 0, 0)).tolist()
                    geometry = staged.create_dataset(geometry_name, data=labels, compression="gzip")
                    geometry.attrs["geometry_json"] = json.dumps(info)
                    temporal, _ = read_geometry_cache(geometry_path, temporal=True)
                    if temporal.ndim == 4:
                        staged.create_dataset(geometry_name+"_4d", data=temporal, compression="gzip")
            except (OSError, KeyError, ValueError) as error:
                ds.attrs["geometry_cache_status"] = f"not_embedded: {error}"
        ds.attrs["pingu_source"] = "auto_segmentation"
        ds.attrs["pingu_created_at"] = segmentation_timestamp()
        ds.attrs["pingu_source_group"] = group_name or "/"
        if source_order:
            ds.attrs["SpatialOrder"] = np.asarray(source_order, dtype="S4")
        if raw_grid is not None:
            ds.attrs["StoredAffineRAS"] = raw_grid.affine
            ds.attrs["Resolution"] = raw_grid.spacing
            ds.attrs["Origin"] = raw_grid.origin
            ds.attrs["OriginConvention"] = "stored_voxel_center"
            file_axes = _read_h5_value_from_scopes((group, handle), "SpatialOrder")
            ds.attrs["SpatialOrder"] = np.asarray(_coerce_h5_text_array(file_axes, ("FH", "AP", "LR")), dtype="S4")
        else:
            if resolution is not None:
                ds.attrs["Resolution"] = np.asarray(resolution, dtype=np.float32).reshape(3)
            if origin is not None:
                ds.attrs["Origin"] = np.asarray(origin, dtype=np.float32).reshape(3)
        if provenance:
            ds.attrs["provenance_json"] = json.dumps(provenance, ensure_ascii=False)
        handle.flush()

        previous = {name: group[name] for name in names if name in group}
        published = []
        inherited_links = []
        try:
            if existing is not None and group is handle:
                for child_name in _discover_h5_data_group_names(handle):
                    if not child_name:
                        continue
                    child = handle[child_name]
                    if _case_segmentation_dataset(handle, child) != existing:
                        continue
                    for name, original in previous.items():
                        if name not in child:
                            child[name] = original
                            inherited_links.append((child, name))
            for name in names:
                if name in previous:
                    del group[name]
                if name in staged:
                    group[name] = staged[name]
                    published.append(name)
            handle.flush()
        except Exception:
            for child, name in reversed(inherited_links):
                del child[name]
            for name in published:
                del group[name]
            for name, original in previous.items():
                if name not in group:
                    group[name] = original
            raise
    return path


def compute_reference_scalar(mag, flow, scalar_name):
    scalar_name = str(scalar_name or "pcmra").lower()
    mag_arr = np.asarray(mag, dtype=np.float32)
    if mag_arr.ndim == 3:
        mag_arr = mag_arr[..., None]
    if scalar_name == "mag":
        return np.mean(mag_arr, axis=3).astype(np.float32)
    if flow is None:
        raise ValueError(f"{scalar_name} requires flow data")
    flow_arr = np.asarray(flow, dtype=np.float32)
    if flow_arr.ndim != 5:
        raise ValueError(f"flow must be XYZT3, got shape={flow_arr.shape}")
    speed = np.linalg.norm(flow_arr, axis=-1)
    pcmra = mag_arr * speed
    if scalar_name == "pcmra":
        return np.mean(pcmra, axis=3).astype(np.float32)
    if scalar_name == "pcmra_std":
        return np.std(pcmra, axis=3).astype(np.float32)
    raise ValueError(f"unsupported reference scalar: {scalar_name}")


_SPATIAL = np.ones((3, 3, 3), dtype=bool)
_SPACETIME = np.zeros((3, 3, 3, 3), dtype=bool)
_SPACETIME[..., 1] = _SPATIAL
_SPACETIME[1, 1, 1, :] = True
COMPONENT_MODES = (("Per-frame 3D", "3d"), ("Cardiac-cycle 4D", "4d"))


def _connect_cycle_endpoints(components, count):
    first, last = components[..., 0], components[..., -1]
    links = (first != 0) & (last != 0) & (first != last)
    if not links.any():
        return components, count
    graph = coo_matrix((np.ones(np.count_nonzero(links), dtype=bool), (first[links], last[links])),
                       shape=(count + 1, count + 1))
    groups, ids = connected_components(graph, directed=False)
    return ids[components], groups - 1


def _label_boxes(labels):
    whole = tuple(slice(0, size) for size in labels.shape)
    if labels.dtype.kind in "biu":
        low, high = int(labels.min(initial=0)), int(labels.max(initial=0))
        if high - low <= 65535:
            offset = 1 - low if low < 0 else 0
            indexed = np.where(labels != 0, labels.astype(np.int32) + offset, 0) if offset else labels
            return [(index - offset, bounds if labels.ndim == 3 else bounds[:3] + (whole[-1],))
                    for index, bounds in enumerate(ndi.find_objects(indexed), start=1) if bounds is not None]
    return [(value, whole) for value in np.unique(labels) if value != 0]


def _label_contact_halo(labels, bounds, value, spacetime):
    halo = tuple(slice(max(0, bound.start - 1), min(labels.shape[axis], bound.stop + 1))
                 if axis < 3 else bound for axis, bound in enumerate(bounds))
    inside = tuple(slice(bound.start - expanded.start, bound.stop - expanded.start)
                   for bound, expanded in zip(bounds, halo))
    neighbors = labels[halo]
    other = (neighbors != 0) & (neighbors != value)
    return ndi.maximum_filter(other, size=(3, 3, 3, 1) if spacetime else 3,
                              mode="constant")[inside]


def _remove_components(labels, cleaned, voxel_volume, threshold):
    spacetime = labels.ndim == 4
    foreground = labels != 0
    extents = [np.flatnonzero(foreground.any(axis=tuple(j for j in range(labels.ndim) if j != i)))
               for i in range(3)]
    if not extents[0].size:
        return 0
    box = tuple(slice(axis[0], axis[-1] + 1) for axis in extents)
    if spacetime:
        box += (slice(None),)
    local = labels[box]
    output = cleaned[box]
    removed = 0
    for label, bounds in _label_boxes(local):
        check_cancelled()
        components, count = ndi.label(local[bounds] == label, _SPACETIME if spacetime else _SPATIAL)
        if not count:
            continue
        if spacetime:
            components, count = _connect_cycle_endpoints(components, count)
            sizes = np.zeros(count + 1, dtype=np.intp)
            for frame in range(components.shape[-1]):
                check_cancelled()
                np.maximum(sizes, np.bincount(components[..., frame].ravel(), minlength=count + 1),
                           out=sizes)
        else:
            sizes = np.bincount(components.ravel(), minlength=count + 1)

        drop = sizes * voxel_volume < threshold
        drop[0] = False
        if not drop.any():
            continue
        touching = _label_contact_halo(local, bounds, label, spacetime)
        drop[components[touching & drop[components]]] = False
        erase = drop[components]
        output[bounds][erase] = 0
        removed += int(np.count_nonzero(erase))
    return removed


def remove_transient_islands(labels, spacing, max_volume_mm3=200.0, *, mode="3d"):
    labels = np.asarray(labels)
    voxel_volume = float(np.prod(spacing))
    threshold = float(max_volume_mm3)
    if not np.isfinite(threshold) or threshold < 0 or not np.isfinite(voxel_volume) or voxel_volume <= 0:
        raise ValueError("Cleanup requires nonnegative volume and positive finite voxel spacing")
    if mode not in {"3d", "4d"}:
        raise ValueError("Component cleanup mode must be '3d' or '4d'")
    if labels.ndim not in (3, 4) or not labels.size or voxel_volume >= threshold:
        return labels, 0
    cleaned = labels.copy()
    if labels.ndim == 3 or mode == "4d":
        return cleaned, _remove_components(labels, cleaned, voxel_volume, threshold)
    frames = labels.shape[-1]
    frame_size = labels[..., 0].size
    workers = bounded_workers(min(8, available_cpu_threads(), frames), frame_size * 20)
    token = current_cancellation_token()

    def clean_frame(frame):
        with task_scope(token):
            check_cancelled()
            return _remove_components(labels[..., frame], cleaned[..., frame], voxel_volume, threshold)

    if workers <= 1 or frame_size < 131072:
        return cleaned, sum(map(clean_frame, range(frames)))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return cleaned, sum(executor.map(clean_frame, range(frames)))
