import hashlib
import importlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import perf_counter
import h5py
import numpy as np
import psutil
from pingu.algorithms.data.h5_index import discover_h5_input_cases
from pingu.runtime.tasks import check_cancelled, stop_process
from nibabel.orientations import io_orientation


def _converter_module():
    source = Path(__file__).resolve().parents[3] / "third_party/4DFlow_Dicom2H5/src"
    if (source / "dicom2h5/converter.py").is_file() and str(source) not in sys.path:
        sys.path.insert(0, str(source))
    try:
        return importlib.import_module("dicom2h5.converter")
    except ImportError as exc:
        raise RuntimeError(
            "Dicom2H5 is unavailable. Run git submodule update --init "
            "third_party/4DFlow_Dicom2H5 and pip install -e "
            "third_party/4DFlow_Dicom2H5, or pip install 'pingu-mri[dicom]'."
        ) from exc


def _convert_with_patient_geometry(source, destination):
    from itertools import chain
    import pydicom

    converter = _converter_module()
    files = converter.get_filtered_dcm_files(source)
    vendor = converter.check_manufacturer(files)
    if not vendor:
        raise ValueError("Could not determine the DICOM manufacturer.")
    groups, layouts = converter.get_filtered_flow_dcm_files(files, vendor)
    with h5py.File(destination, "w") as handle:
        for name, paths in converter.deduplicate_flow_files(groups).items():
            if not paths:
                continue
            layout = layouts[name]
            try:
                data, rr, _, venc, velocity = converter.get_flow_data(
                    paths, vendor, layout, return_metadata=True)
            except (ValueError, KeyError, IndexError) as exc:
                print(f"Skipping invalid sequence group {name}: {exc}")
                continue
            if data.ndim != 5 or data.shape[-1] != 4:
                print(f"Skipping unsupported DICOM channels in group {name}: {data.shape}")
                continue
            headers = (pydicom.dcmread(path, stop_before_pixels=True) for path in paths)
            first = next(headers)
            try:
                spatial = acquisition_geometry(chain((first,), headers), layout, data.shape)
            except (ValueError, TypeError, AttributeError, KeyError) as exc:
                raise ValueError(f"Cannot determine patient geometry for DICOM group {name}: {exc}") from exc
            metadata = converter.extract_dicom_metadata(first)
            metadata["scanner"]["Manufacturer"] = metadata["scanner"].get("Manufacturer") or vendor
            converter.write_h5_group(handle, name, data, rr, spatial["Resolution"].tolist(), venc,
                                     venc_order=velocity["VENCOrder"], spatial_metadata=spatial,
                                     dicom_metadata=metadata)
            group = handle[name]
            group["StoredAffineRAS"] = spatial["StoredAffineRAS"]
            group.attrs["OriginConvention"] = "stored_voxel_center"
            group.attrs["SliceSpacingSource"] = spatial["SliceSpacingSource"]
            del data


def _is_nms(vendor):
    name = str(vendor).strip().lower()
    return name == "nms" or "neusoft" in name


def _header_venc(header, converter, vendor):
    if _is_nms(vendor) and (0x5601, 0x1150) in header:
        return header[0x5601, 0x1150].value
    if "siemens" in vendor and "P" in getattr(header, "ImageType", ()):
        return converter.extract_siemens_venc(str(getattr(header, "SequenceName", "") or ""))
    if "philips" in vendor:
        image_type = getattr(header, "ImageType", ())
        return getattr(header, "RescaleIntercept", None) if len(image_type) > 1 and image_type[-2] == "P" else None
    if "ge" in vendor and (0x0019, 0x10CC) in header:
        return float(header[0x0019, 0x10CC].value) / 10
    if "uih" in vendor:
        private = header.get((0x0065, 0x1012))
        label = private.value if private is not None else ""
        if isinstance(label, bytes):
            label = label.decode(errors="replace")
        parsed = converter.parse_uih_flowq_label(str(label))
        if parsed is not None:
            return parsed["venc"]
        match = re.search(r"(?:VENC\s*|v)(\d+)",
                          f"{getattr(header, 'SeriesDescription', '')} {label}", re.IGNORECASE)
        return float(match.group(1)) if match else None
    return None


def preview_dicom_input(dicom_directory, progress_callback=None):
    converter = _converter_module()
    import pydicom
    files = converter.get_filtered_dcm_files(str(dicom_directory))
    series = {}
    tags = ["SeriesInstanceUID", "SeriesDescription", "Manufacturer", "NumberOfFrames",
            "NumberOfTemporalPositions", "TemporalPositionIdentifier", "MRVelocityEncodingSequence",
            "VelocityEncodingMaximumValue", "SharedFunctionalGroupsSequence",
            "PerFrameFunctionalGroupsSequence", "ImageOrientationPatient", "SOPInstanceUID",
            "ImageType", "SequenceName", "TriggerTime", "RescaleIntercept",
            (0x0019, 0x0010), (0x0019, 0x10CC), (0x0065, 0x0010), (0x0065, 0x1012),
            (0x2001, 0x0010), (0x2001, 0x1008), (0x5601, 0x1116), (0x5601, 0x1150)]
    for index, file in enumerate(files):
        check_cancelled()
        if progress_callback and index % 64 == 0:
            progress_callback({"message": "Reading DICOM headers…", "current": index, "total": len(files)})
        try:
            header = pydicom.dcmread(file, stop_before_pixels=True, specific_tags=tags, force=True)
        except (OSError, ValueError, pydicom.errors.InvalidDicomError):
            continue
        uid = str(getattr(header, "SeriesInstanceUID", ""))
        if not uid:
            continue
        row = series.setdefault(uid, {
            "description": str(getattr(header, "SeriesDescription", "")) or "Unnamed series",
            "vendor": str(getattr(header, "Manufacturer", "")),
            "objects": set(), "venc": set(), "phases": set(), "trigger_times": set(),
            "phase_count": None, "direction": None,
        })
        object_id = str(getattr(header, "SOPInstanceUID", "") or file)
        if object_id in row["objects"]:
            continue
        row["objects"].add(object_id)
        phase = getattr(header, "TemporalPositionIdentifier", None)
        if phase is not None:
            row["phases"].add(str(phase))
        vendor = str(row["vendor"]).lower()
        trigger = getattr(header, "TriggerTime", None)
        if "philips" in vendor and (0x2001, 0x1008) in header:
            trigger = header[0x2001, 0x1008].value
        if trigger is not None:
            row["trigger_times"].add(str(trigger))
        count = getattr(header, "NumberOfTemporalPositions", None)
        if _is_nms(vendor) and (0x5601, 0x1116) in header:
            count = header[0x5601, 0x1116].value
        if count is not None:
            row["phase_count"] = int(count)
        if row["direction"] is None:
            orientation = converter.get_image_orientation_patient(header)
            if orientation is not None:
                row["direction"] = [round(float(value), 3) for value in orientation]
        try:
            value = converter.canonical_venc(_header_venc(header, converter, vendor))
        except (AttributeError, TypeError, ValueError):
            value = None
        if value is not None and np.isfinite(value) and value > 0:
            row["venc"].add(value)
        for element in header.iterall():
            if element.keyword == "VelocityEncodingMaximumValue" and element.value is not None:
                try:
                    standard_venc = abs(float(element.value))
                except (TypeError, ValueError):
                    continue
                if np.isfinite(standard_venc) and standard_venc > 0:
                    row["venc"].add(standard_venc)
            elif element.keyword == "TemporalPositionIndex" and element.value is not None:
                row["phases"].add(str(element.value))
            elif element.keyword == "NominalCardiacTriggerDelayTime" and element.value is not None:
                row["trigger_times"].add(str(element.value))
    if not series:
        raise ValueError("No DICOM series were found. Choose a folder containing the original flow DICOM files.")
    return [{"description": row["description"], "vendor": row["vendor"], "direction": row["direction"],
             "objects": len(row["objects"]), "venc": sorted(row["venc"]),
             "phases": row["phase_count"] or len(row["phases"]) or len(row["trigger_times"]) or None}
            for row in series.values()]


def _converted_cases(root, target, seconds=None):
    cases = discover_h5_input_cases(target)
    for case in cases:
        case.input_path = str(target)
        case.metadata.update({"dicom_backend": "dicom2h5", "dicom_source_directory": str(root),
                              "converted_h5": str(target), "dicom_conversion_seconds": seconds})
    return cases


def _convert_in_child(root, temporary, progress_callback):
    check_cancelled()
    command = [
        sys.executable, "-c",
        "import sys; sys.path.insert(0, sys.argv.pop(1)); "
        "from pingu.algorithms.data.dicom import _convert_with_patient_geometry; "
        "_convert_with_patient_geometry(sys.argv[1], sys.argv[2])",
        str(Path(__file__).resolve().parents[3]), str(root), temporary,
    ]
    options = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
               if os.name == "nt" else {"start_new_session": True})
    parent = psutil.Process()
    started = perf_counter()
    next_update = 0.0
    next_memory_check = 0.0
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=errors, **options)
        try:
            while process.poll() is None:
                check_cancelled()
                now = perf_counter()
                if now >= next_memory_check:
                    resident = parent.memory_info().rss
                    for child in parent.children(recursive=True):
                        try:
                            resident += child.memory_info().rss
                        except psutil.NoSuchProcess:
                            continue
                    if resident > 64_000_000_000:
                        raise MemoryError("DICOM conversion exceeded the 64 GB process-tree memory limit")
                    next_memory_check = now + 0.25
                if progress_callback is not None and now >= next_update:
                    progress_callback({"stage": "dicom_conversion", "message": "Converting DICOM to H5…",
                                       "current": 0, "total": 0, "elapsed_sec": now - started})
                    next_update = now + 0.5
                try:
                    process.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    continue
            check_cancelled()
        except BaseException:
            stop_process(process)
            raise
        if process.returncode:
            end = errors.seek(0, os.SEEK_END)
            errors.seek(max(0, end - 8000))
            raise RuntimeError("DICOM conversion failed: " + errors.read().decode("utf-8", errors="replace"))


def convert_dicom_input(dicom_directory, output_h5, progress_callback=None):
    started = perf_counter()
    root = Path(dicom_directory).expanduser().resolve()
    target = Path(output_h5).expanduser().absolute()
    if not root.is_dir():
        raise ValueError(f"DICOM input must be a directory: {root}")
    if target.exists():
        raise FileExistsError(f"Converted H5 already exists: {target}. Load it as H5 or choose a new destination.")
    target.parent.mkdir(parents=True, exist_ok=True)
    converter = _converter_module()
    descriptor, temporary = tempfile.mkstemp(prefix=".dicom2h5-", suffix=".h5", dir=target.parent)
    os.close(descriptor)
    try:
        if progress_callback:
            progress_callback({"message": "Converting DICOM to H5...", "current": 0, "total": 0})
        pinned_converter = getattr(converter, "__name__", "") == "dicom2h5.converter"
        if pinned_converter:
            _convert_in_child(root, temporary, progress_callback)
        else:
            converter.convert_dicom_to_h5(str(root), temporary)
        check_cancelled()
        if progress_callback:
            progress_callback({"message": "Validating converted H5 geometry and calibration...", "current": 0, "total": 0})
        report = converter.validate_native_h5(temporary)
        if not report.get("valid") or not report.get("groups"):
            raise ValueError(f"Dicom2H5 produced no valid flow cases: {report.get('errors', [])}")
        with h5py.File(temporary, "r+") as handle:
            for name in report["groups"]:
                check_cancelled()
                group = handle[name] if name else handle
                for key in ("RR", "Resolution", "VENC", "Origin"):
                    value = np.asarray(group[key], dtype=float)
                    if not np.all(np.isfinite(value)) or (key != "Origin" and np.any(value <= 0)):
                        raise ValueError(f"Dicom2H5 group {name or '<root>'} has invalid {key}. Verify DICOM calibration before converting again.")
            handle.attrs["pingu_dicom_source"] = str(root)
            handle.attrs["pingu_dicom_geometry_provider"] = "patient_headers" if pinned_converter else "custom_adapter"
        cases = discover_h5_input_cases(temporary)
        if not cases or all(case.metadata.get("preview", {}).get("errors") for case in cases):
            errors = [error for case in cases for error in case.metadata.get("preview", {}).get("errors", [])]
            raise ValueError("Dicom2H5 produced no loadable flow cases. " + " ".join(errors))
        check_cancelled()
        try:
            os.link(temporary, target)
        except OSError:
            if os.name != "nt":
                raise
            os.rename(temporary, target)
        cases = _converted_cases(root, target, perf_counter() - started)
        if progress_callback:
            progress_callback({"message": f"Converted {len(cases)} H5 case(s)", "current": 1, "total": 1})
        return cases
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def converted_input_cases(dicom_directory, output_directory):
    root = Path(dicom_directory).expanduser().resolve()
    digest = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:10]
    target = Path(output_directory) / f"{root.name or 'dicom'}-{digest}.h5"
    try:
        return convert_dicom_input(root, target)
    except FileExistsError:
        return reuse_dicom_conversion(root, target)


def reuse_dicom_conversion(dicom_directory, output_h5, progress_callback=None):
    root = Path(dicom_directory).expanduser().resolve()
    target = Path(output_h5).expanduser().absolute()
    def inspect(path):
        with h5py.File(path, "r") as handle:
            if handle.attrs.get("pingu_dicom_source") != str(root):
                raise ValueError("This H5 was not saved by PINGU for the selected DICOM folder. Choose a new output name, or open it as H5.")
            cases = _converted_cases(root, path)
            custom = handle.attrs.get("pingu_dicom_geometry_provider", "") == "custom_adapter"
            has_geometry = all("StoredAffineRAS" in handle[case.source_group or "/"] for case in cases)
        return cases, custom or has_geometry

    cases, current = inspect(target)
    if not current:
        upgraded = target.with_name(f"{target.stem}.geometry-v2{target.suffix}")
        if progress_callback:
            progress_callback({"message": f"Reconstructing DICOM geometry in {upgraded.name}. Previous labels and caches remain in {target.name}.",
                               "current": 0, "total": 0})
        try:
            cases = convert_dicom_input(root, upgraded, progress_callback=progress_callback)
        except FileExistsError:
            cases, current = inspect(upgraded)
            if not current:
                raise ValueError(f"The geometry-upgrade destination {upgraded} lacks a calibrated grid. Choose a new H5 name.")
        for case in cases:
            case.metadata["previous_dicom_conversion"] = str(target)
    if not cases or all(case.metadata.get("preview", {}).get("errors") for case in cases):
        raise ValueError("The saved conversion contains no loadable 4D Flow cases. Choose a new output name to reconvert.")
    return cases


_GEOMETRY_TOLERANCE_MM = 0.01


def _attribute(ds, frame, macro, name):
    shared = getattr(ds, "SharedFunctionalGroupsSequence", ())
    for group in (frame, shared[0] if shared else None):
        sequence = getattr(group, macro, ())
        if sequence and hasattr(sequence[0], name):
            return getattr(sequence[0], name)
    return getattr(ds, name, None)


def _frame_order(ds, layout, shape):
    if layout == 0:
        if "philips" in str(ds.Manufacturer).lower():
            key = float(ds[(0x2001, 0x100A)].value)
        elif _is_nms(ds.Manufacturer):
            key = int(ds[0x5601, 0x1110].value)
        else:
            key = float(getattr(ds, "SliceLocation", 0))
        yield key, None
        return
    frames = getattr(ds, "PerFrameFunctionalGroupsSequence", ())
    if not frames or len(frames) != int(ds.NumberOfFrames):
        raise ValueError("Enhanced DICOM has incomplete per-frame geometry")
    if layout == 1:
        if len(frames) != shape[3]:
            raise ValueError("Enhanced DICOM slice has a different phase count from its H5 array")
        key = int(frames[-1].FrameContentSequence[0].InStackPositionNumber)
        for frame in frames:
            yield key, frame
        return
    if layout != 2:
        raise ValueError(f"Unknown Dicom2H5 frame layout {layout}")
    velocity = "DelRec" in str(ds.ProtocolName)
    blocks = 3 if velocity else 2
    count = shape[2] * shape[3]
    if len(frames) != blocks * count:
        raise ValueError("Enhanced DICOM volume frame count disagrees with its H5 array")
    start = (blocks - 1) * count if velocity else 0
    for index, frame in enumerate(frames[start:start + count]):
        yield index // shape[3], frame


def _vector(value, length, name):
    result = np.asarray(value, dtype=np.float64)
    if result.shape != (length,) or not np.isfinite(result).all():
        raise ValueError(f"Missing or invalid DICOM {name}; cannot locate the acquired grid")
    return result


def acquisition_geometry(headers, layout, shape):
    positions = {}
    frame_corners = []
    row_end, col_end = shape[0] - 1, shape[1] - 1
    indices = np.array([[0, 0], [row_end, 0], [0, col_end], [row_end, col_end]])
    geometry = None
    for ds in headers:
        if (int(ds.Rows), int(ds.Columns)) != tuple(shape[:2]):
            raise ValueError("DICOM row and column counts disagree with the assembled H5 array")
        if str(getattr(ds, "AnatomicalOrientationType", "BIPED")) != "BIPED":
            raise ValueError("Patient RAS conversion requires BIPED anatomical orientation")
        for key, frame in _frame_order(ds, layout, shape):
            iop = _vector(_attribute(ds, frame, "PlaneOrientationSequence", "ImageOrientationPatient"),
                          6, "ImageOrientationPatient")
            spacing = _vector(_attribute(ds, frame, "PixelMeasuresSequence", "PixelSpacing"), 2, "PixelSpacing")
            point = _vector(_attribute(ds, frame, "PlanePositionSequence", "ImagePositionPatient"),
                            3, "ImagePositionPatient")
            if geometry is None:
                if np.any(spacing <= 0) or not np.allclose(iop.reshape(2, 3) @ iop.reshape(2, 3).T,
                                                            np.eye(2), atol=1e-4, rtol=0):
                    raise ValueError("DICOM pixel spacing must be positive and IOP vectors orthonormal")
                geometry = iop, spacing
                single_step = _attribute(ds, frame, "PixelMeasuresSequence", "SpacingBetweenSlices")
                step_source = "SpacingBetweenSlices"
                if single_step is None:
                    single_step = _attribute(ds, frame, "PixelMeasuresSequence", "SliceThickness")
                    step_source = "SingleSliceThickness"
            elif (not np.allclose(iop, geometry[0], atol=1e-4, rtol=0)
                    or not np.allclose(spacing, geometry[1], atol=1e-4, rtol=0)):
                raise ValueError("DICOM frame orientation or pixel spacing changes within one acquisition")
            if not np.isfinite(key):
                raise ValueError("DICOM slice ordering key is nonfinite")
            first = positions.setdefault(key, point)
            if np.linalg.norm(first - point) > _GEOMETRY_TOLERANCE_MM:
                raise ValueError("DICOM frames at the same assembled slice have different patient positions")
            offsets = indices @ np.stack((iop[3:] * spacing[0], iop[:3] * spacing[1]))
            frame_corners.append((key, point + offsets))
    if len(positions) != shape[2] or geometry is None:
        raise ValueError("DICOM slice positions disagree with the number of assembled slices")
    ordered_keys = sorted(positions)
    points = np.array([positions[key] for key in ordered_keys])
    iop, spacing = geometry
    column = iop[:3] / np.linalg.norm(iop[:3])
    row = iop[3:] - (iop[3:] @ column) * column
    row /= np.linalg.norm(row)
    normal = np.cross(column, row)
    if len(points) > 1:
        step = (points[-1] - points[0]) / (len(points) - 1)
        expected = points[0] + np.arange(len(points))[:, None] * step
        if (np.max(np.linalg.norm(expected - points, axis=1)) > _GEOMETRY_TOLERANCE_MM
                or abs(normal @ step) < 1e-5):
            raise ValueError("DICOM slice positions do not form a regular 3D affine grid")
        step = normal * (step @ normal)
        centres = points[0] + np.arange(len(points))[:, None] * step
        drift = np.max(np.linalg.norm(centres - points, axis=1))
        if drift > _GEOMETRY_TOLERANCE_MM:
            raise ValueError(f"DICOM slice shear: the orthogonal grid misses slice positions by {drift:.4f} mm")
        step_source = "ImagePositionPatient"
    else:
        distance = float(single_step) if single_step is not None else np.nan
        if not np.isfinite(distance) or distance <= 0:
            raise ValueError("Single-slice DICOM requires finite positive spacing or slice thickness")
        step = normal * distance
    offsets = indices @ np.stack((row * spacing[0], column * spacing[1]))
    corners = {key: points[0] + index * step + offsets for index, key in enumerate(ordered_keys)}
    for key, observed in frame_corners:
        error = np.max(np.linalg.norm(observed - corners[key], axis=1))
        if error > _GEOMETRY_TOLERANCE_MM:
            raise ValueError(f"DICOM orthogonal grid misses frame voxel centres by {error:.4f} mm")
    affine = np.eye(4)
    affine[:3, :3] = np.column_stack((row * spacing[0], column * spacing[1], step))
    affine[:3, 3] = points[0]
    resolution = np.linalg.norm(affine[:3, :3], axis=0)
    rotation_lps = affine[:3, :3] / resolution
    affine[:2, :] *= -1
    labels = ("LR", "PA", "FH")
    axes = [labels[int(index)][::int(sign)] for index, sign in io_orientation(affine)]
    return {"StoredAffineRAS": affine, "SpatialOrder": axes, "Resolution": resolution,
            "Origin": affine[:3, 3], "ImageOrientationPatient": iop,
            "SliceDirectionLPS": rotation_lps[:, 2], "RotationMatrix": rotation_lps,
            "SliceSpacingSource": step_source}


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python -m pingu.algorithms.data.dicom INPUT OUTPUT")
    _convert_with_patient_geometry(sys.argv[1], sys.argv[2])
