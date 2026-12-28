from dataclasses import replace
from datetime import datetime
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import os
import re
import stat
import tempfile
import unicodedata

import h5py
import numpy as np

from pingu.runtime.tasks import check_cancelled


def save_volume_h5(path, payload, *, workspace=None):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".pingu-", suffix=".h5", delete=False) as temp:
        staged = Path(temp.name)
    try:
        with h5py.File(staged, "w") as out:
            out.attrs["schema"] = "pingu.volume.v1"
            out.attrs["kind"] = target.stem
            if workspace is not None:
                out.attrs["Resolution"] = workspace.resolution
                out.attrs["Origin"] = workspace.origin
                out.attrs["RR_ms"] = float(workspace.rr)
                out.attrs["source_group"] = str(workspace.input_state.source_group or "")
            for key, value in payload.items():
                check_cancelled()
                if isinstance(value, str):
                    out.create_dataset(key, data=value, dtype=h5py.string_dtype("utf-8"))
                    continue
                array = np.asarray(value)
                if array.dtype.hasobject:
                    raise TypeError(f"Non-numeric field in volume export: {key}")
                options = {}
                if array.nbytes >= 64 * 1024 and array.ndim:
                    options = dict(compression="gzip", compression_opts=1, shuffle=True)
                out.create_dataset(key, data=array, **options)
        check_cancelled()
        if target.exists():
            os.chmod(staged, stat.S_IMODE(target.stat().st_mode))
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    return str(target)


def read_volume_field(path, key, selection=()):
    if Path(path).suffix.lower() == ".npz":
        with np.load(path, allow_pickle=False) as fields:
            return fields[key][selection]
    with h5py.File(path, "r") as fields:
        dataset = fields[key]
        if h5py.check_string_dtype(dataset.dtype) is not None:
            return dataset.asstr()[selection]
        return dataset[selection]


def publish_video(temporary, target):
    target = Path(target)
    if os.name != "nt":
        mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o644
        os.chmod(temporary, mode | stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    os.replace(temporary, target)


def atomic_json_write(path, payload):
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".pingu-", suffix=".json", dir=target.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
        check_cancelled()
        if target.exists():
            os.chmod(temporary, stat.S_IMODE(target.stat().st_mode))
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return str(target)


_RECEIPT = ".pingu-case"
_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_WINDOWS_DEVICE = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])$", re.I)


def _safe_component(value, limit=104):
    name = unicodedata.normalize("NFKC", str(value or ""))
    name = re.sub(r"\s+", "_", _INVALID.sub("_", name)).strip(" .")
    name = name.encode("utf8")[:limit].decode("utf8", errors="ignore").rstrip(" .") or "case"
    if _WINDOWS_DEVICE.fullmatch(name.partition(".")[0]):
        name = "_" + name
    return name


def case_venc_mode(case):
    metadata = getattr(case, "metadata", {}) or {}
    dual = metadata.get("dual_venc") or {}
    mode = str(metadata.get("dual_venc_mode") or dual.get("selected_mode") or "").lower()
    if mode in {"lv", "hv", "dv"}:
        return mode
    return "dv" if metadata.get("is_dual_venc") or dual.get("enabled") else ""


def with_case_venc_mode(case, mode):
    if mode and case_venc_mode(case):
        return replace(case, metadata={**case.metadata, "dual_venc_mode": mode})
    return case


def case_directory_name(case):
    mode = case_venc_mode(case)
    suffix = f"__{mode.upper()}" if mode else ""
    stem = Path(case.input_path).stem
    label = getattr(case, "output_name", "") or stem
    group = str(getattr(case, "source_group", "") or "").strip("/")
    discovery_token = re.sub(r"[^A-Za-z0-9._-]+", "_", group).strip("._-") or "group"
    if group and label == f"{stem}__{discovery_token}":
        label = stem
    dicom = (getattr(case, "metadata", None) or {}).get("dicom_source_directory")
    if dicom and label == stem:
        label = Path(dicom).name or stem
    if group:
        token = _safe_component(group, 40)
        if label.casefold().endswith(("__" + token).casefold()):
            label = label[:-(len(token) + 2)]
        suffix = f"__{token}" + suffix
    return _safe_component(label, 104 - len(suffix.encode("utf8"))) + suffix


def case_output_id(case, entrypoint):
    metadata = getattr(case, "metadata", None) or {}
    source = metadata.get("dicom_source_directory") or case.input_path
    path = os.path.normcase(os.path.realpath(source))
    identity = (entrypoint, path, str(getattr(case, "source_group", "") or "").strip("/"),
                case_venc_mode(case))
    preview = metadata.get("preview") or {}
    if metadata.get("dicom_source_directory") and preview.get("stored_affine_ras") is not None:
        identity += (preview.get("shape"), preview["stored_affine_ras"])
    return hashlib.sha256(json.dumps(identity, separators=(",", ":")).encode("utf8")).hexdigest()


def case_directory_owner(directory):
    if directory.is_symlink():
        return None
    try:
        return (directory / _RECEIPT).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None


def case_output_directory(root, name, identity, *, reserve=False):
    root = Path(root).expanduser()
    names = [name, *(f"{name}__{identity[:n]}" for n in (8, 16, 32, 64))]
    if reserve:
        root.mkdir(parents=True, exist_ok=True)
    try:
        entries = {entry.name.casefold(): entry for entry in root.iterdir()}
    except FileNotFoundError:
        entries = {}
    for candidate in names:
        existing = entries.get(candidate.casefold())
        if existing is not None and case_directory_owner(existing) == identity:
            return str(existing)
    for candidate in names:
        if candidate.casefold() in entries:
            continue
        directory = root / candidate
        if not reserve:
            return str(directory)
        staged = root / f".pingu-case-{uuid4().hex}"
        staged.mkdir()
        receipt = staged / _RECEIPT
        try:
            receipt.write_text(identity + "\n", encoding="ascii")
            try:
                staged.rename(directory)
            except OSError:
                if not directory.exists():
                    raise
                if case_directory_owner(directory) == identity:
                    return str(directory)
                continue
        finally:
            if staged.exists():
                receipt.unlink(missing_ok=True)
                staged.rmdir()
        return str(directory)
    raise FileExistsError(f"No free case directory for {name!r} under {root}")


def video_summary_target(directory, case):
    root = Path(directory)
    path = root / "summary.json"
    identities = {case_output_id(case, entry) for entry in ("gui", "cli")} if case else set()
    owner = case_directory_owner(root)
    separate = (owner is not None and owner not in identities) or path.is_symlink()
    data = {}
    if not separate and path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Invalid case summary")
            recorded = data.get("source_case_id")
            if recorded:
                separate = recorded not in identities
            elif data.get("input"):
                from pingu.case_types import InputCase
                old = InputCase(data["input"], data.get("input_kind", "h5"),
                                source_group=data.get("source_group"),
                                metadata={"dual_venc": data.get("dual_venc") or {}})
                separate = case_output_id(old, "cli") not in identities
            elif data and not owner:
                separate = True
        except (OSError, ValueError, TypeError, AttributeError):
            separate = True
    if separate:
        path = Path(timestamped_export_path(root, "video_summary.json"))
        data = {}
    if case and not data:
        data.update(input=str(case.input_path), source_case_id=case_output_id(case, "gui"),
                    source_group=getattr(case, "source_group", None))
    data["output_dir"] = str(directory)
    return str(path), data


def timestamped_export_path(directory, filename, *, now=None):
    filename = Path(filename)
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    stem = f"{filename.stem}_{stamp}"
    base = Path(directory) / f"{stem}{filename.suffix}"
    index = 2
    while base.exists():
        base = Path(directory) / f"{stem}_{index:02}{filename.suffix}"
        index += 1
    return str(base)
