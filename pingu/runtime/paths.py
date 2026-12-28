from functools import lru_cache
import hashlib
import os
from pathlib import Path


def portable_root():
    value = os.environ.get("PINGU_PORTABLE_ROOT", "").strip()
    return Path(value).expanduser().resolve() if value else None


def default_config_dir(*, prefer_portable=True) -> Path:
    from importlib.metadata import PackageNotFoundError, files

    root = portable_root() if prefer_portable else None
    if root is not None:
        return root / "configs"
    package_parent = Path(__file__).resolve().parents[2]
    repo_configs = package_parent / "configs"
    for directory in (repo_configs, package_parent / "share" / "pingu" / "configs"):
        if (directory / "labels.json").is_file():
            return directory
    try:
        installed_files = files("pingu-mri") or ()
    except PackageNotFoundError:
        return repo_configs
    for entry in installed_files:
        if entry.parts[-4:] == ("share", "pingu", "configs", "labels.json"):
            installed_labels = Path(entry.locate()).resolve()
            if installed_labels.is_file():
                return installed_labels.parent
    return repo_configs


def portable_models_dir():
    value = os.environ.get("PINGU_MODELS_DIR", "").strip()
    if value:
        return Path(value).expanduser().resolve()
    root = portable_root()
    return root / "models" if root is not None else None


def portable_model_folder(profile):
    root = portable_models_dir()
    return root / profile if root is not None else None


JOINT_MODEL_VERSION = "v1"
JOINT_MODEL_PROFILE = f"joint-{JOINT_MODEL_VERSION}"
JOINT_MODEL_CHECKPOINT = Path("fold_all/checkpoint_final.pth")
JOINT_MODEL_FILES = {
    JOINT_MODEL_CHECKPOINT: "402d029402af855c7deefba98d7288002c054034c801f1e1854450b4f16a6a8a",
    Path("plans.json"): "cd6a61d412270c18962b80fb50f1417c98ff006a41a4b272d729f269d1fcc2c0",
    Path("dataset.json"): "662d76ca594afac2f503c1a6209a2dd51f6400b3df570f42d6a5bbb0f5193195",
}


@lru_cache(maxsize=24)
def _verified_model_digest(path, size, mtime_ns, ctime_ns):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def model_file_digest(path):
    path = Path(path).resolve()
    info = path.stat()
    return _verified_model_digest(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def verify_joint_model(folder, *, checkpoint=None):
    folder = Path(folder).expanduser().resolve()
    for relative, expected in JOINT_MODEL_FILES.items():
        path = Path(checkpoint).expanduser().resolve() if checkpoint is not None and relative == JOINT_MODEL_CHECKPOINT else folder / relative
        if not path.is_file():
            raise FileNotFoundError(f"Model {JOINT_MODEL_VERSION} inference file is missing: {path}")
        if model_file_digest(path) != expected:
            raise ValueError(f"Expected the locked model {JOINT_MODEL_VERSION} inference file: {path}")
    return Path(checkpoint).expanduser().resolve() if checkpoint is not None else folder / JOINT_MODEL_CHECKPOINT


def joint_checkpoint_path():
    override = os.environ.get("PINGU_JOINT_CHECKPOINT", "").strip()
    if override:
        checkpoint = Path(override).expanduser().resolve()
        return verify_joint_model(checkpoint.parent.parent, checkpoint=checkpoint)
    portable = portable_model_folder(JOINT_MODEL_PROFILE)
    bundled = Path(__file__).resolve().parents[1] / "segmodel" / JOINT_MODEL_PROFILE
    return verify_joint_model(portable if portable is not None else bundled)
