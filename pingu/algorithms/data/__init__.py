import os
from pingu.case_types import (
    BackgroundPhaseCorrectionConfig,
    InputCase,
    LoadedCase,
    LoaderCapabilities,
    normalize_dicom_backend,
)
from ..phase.background import (
    apply_background_phase_correction_to_complex,
    apply_background_phase_correction_to_mag_flow,
    background_phase_correction_cache_metadata,
    background_phase_report_for_metadata,
    coerce_background_phase_correction_config,
)
from .normalization import (
    _axis_pair,
    _need_flip,
    _permute_spatial,
    _flip_axes,
    reorient,
    _reorient_spatial_only,
    _reorient_component_abs,
    _reorient_component_signed,
    _reorient_real_valued_fields,
    _flow_looks_like_phase_radians,
    _normalize_real_img_layout,
    _ensure_flow_mag_time,
    _ensure_optional_time_volume,
    _ensure_optional_sigma_time,
    normalize_loaded_case,
)
from .correction_cache import (
    _progress_prefix,
    _loader_correction_config,
    _background_phase_corr_attr_scalar,
    _read_background_phase_corr_cache,
    _read_background_phase_corr_cache_from_scopes,
    _write_background_phase_corr_cache,
)
from .h5_index import (
    _canonical_h5_key,
    _h5_member_name_map,
    _h5_attr_name_map,
    _find_h5_dataset,
    _find_h5_dataset_from_scopes,
    _find_h5_attr,
    _read_h5_value,
    _read_h5_value_from_scopes,
    _decode_h5_string,
    _coerce_h5_text_array,
    _coerce_h5_scalar_float,
    _coerce_h5_numeric_array,
    _coerce_h5_triplet,
    _h5_group_source_name,
    _is_h5_data_group_candidate,
    _h5_group_depth,
    _discover_h5_data_group_names,
    _resolve_h5_data_group,
    _h5_group_embedded_features,
    inspect_h5_input_case,
    discover_h5_input_cases,
)
from .velocity import (
    _coerce_venc_array,
    _split_dual_venc_triplets,
    _coerce_dual_venc_mode,
    _dual_venc_triplet_ratio,
    _dual_venc_correct_alias,
    _dual_alias_shift_unique_values,
)
from .h5_loader import _load_legacy_dual_venc_h5, load_h5_data
from pathlib import Path
from pingu.io.case_output import case_venc_mode
from .dicom import converted_input_cases




_H5_SUFFIXES = {".h5", ".hdf5"}


def _is_h5_path(path):
    return Path(path).suffix.lower() in _H5_SUFFIXES


def _directory_input_cases(path, dicom_h5_dir):
    h5_paths = sorted(
        entry for entry in Path(path).iterdir()
        if entry.is_file() and _is_h5_path(entry)
    )
    if h5_paths:
        return [case for entry in h5_paths for case in discover_h5_input_cases(entry)]
    return converted_input_cases(path, dicom_h5_dir or "./results/_dicom_h5")


def resolve_input_case(input_source, dicom_backend="dicom2h5", dicom_h5_dir=""):
    normalize_dicom_backend(dicom_backend)
    if isinstance(input_source, InputCase):
        if input_source.input_kind == "h5":
            return input_source
        if input_source.input_kind != "dicom":
            raise ValueError(f"unsupported input kind: {input_source.input_kind}")
        input_source = input_source.input_path

    path = os.path.abspath(os.fspath(input_source))
    if _is_h5_path(path):
        cases = discover_h5_input_cases(path)
    elif os.path.isdir(path):
        cases = _directory_input_cases(path, dicom_h5_dir)
    else:
        raise ValueError(f"input must be an H5 file or a DICOM/H5 directory: {path}")
    if not cases:
        raise ValueError(f"no supported H5 cases found: {path}")
    if len(cases) != 1:
        labels = ", ".join(case.display_name for case in cases[:3])
        raise ValueError(
            f"multiple H5 cases found in {path}: {labels}. "
            "Select a saved H5 group with InputCase, open the H5 in the GUI, or use run_batch()."
        )
    return cases[0]


def collect_input_cases(inputs, dicom_backend="dicom2h5", dicom_h5_dir=""):
    normalize_dicom_backend(dicom_backend)
    discovered = []
    seen_cases = set()
    seen_paths = set()

    def append(case):
        key = (os.path.realpath(case.input_path), str(case.source_group or ""), case_venc_mode(case))
        if key not in seen_cases:
            seen_cases.add(key)
            discovered.append(case)

    for item in inputs:
        if isinstance(item, InputCase) and item.input_kind == "h5":
            append(item)
            continue
        if isinstance(item, InputCase):
            if item.input_kind != "dicom":
                raise ValueError(f"unsupported input kind: {item.input_kind}")
            item = item.input_path
        path = os.path.abspath(os.fspath(item))
        path_key = os.path.realpath(path)
        if path_key in seen_paths:
            continue
        seen_paths.add(path_key)
        if _is_h5_path(path):
            cases = discover_h5_input_cases(path)
        elif os.path.isdir(path):
            cases = _directory_input_cases(path, dicom_h5_dir)
        else:
            raise ValueError(f"input must be an H5 file or a DICOM/H5 directory: {path}")
        for case in cases:
            append(case)
    return discovered


def load_input_data(
    input_source,
    correction_config=None,
    progress_callback=None,
    force_recompute_seg=False,
    ignore_embedded_segmentation=False,
    dual_venc_mode="dv",
    dicom_backend="dicom2h5",
    dicom_h5_dir="",
    reuse_existing_corr=False,
    preserve_source_sigma=False,
    parameter_overrides=None,
    include_joint_magnitude=False,
    correction_exclusion=None,
):
    case = resolve_input_case(input_source, dicom_backend, dicom_h5_dir)
    loaded = load_h5_data(
        case.input_path,
        correction_config=correction_config,
        progress_callback=progress_callback,
        source_group=case.source_group,
        force_recompute_seg=force_recompute_seg,
        ignore_embedded_segmentation=ignore_embedded_segmentation,
        dual_venc_mode=dual_venc_mode,
        reuse_existing_corr=reuse_existing_corr,
        preserve_source_sigma=preserve_source_sigma,
        parameter_overrides=parameter_overrides,
        include_joint_magnitude=include_joint_magnitude,
        correction_exclusion=correction_exclusion,
    )
    if case.metadata.get("dicom_backend"):
        loaded.metadata.update({
            key: case.metadata[key]
            for key in ("dicom_backend", "dicom_source_directory", "converted_h5")
            if key in case.metadata
        })
    return loaded


__all__ = [
    "reorient",
    "normalize_loaded_case",
    "inspect_h5_input_case",
    "discover_h5_input_cases",
    "load_h5_data",
    "LoadedCase",
    "LoaderCapabilities",
    "collect_input_cases",
    "resolve_input_case",
    "load_input_data",
]
