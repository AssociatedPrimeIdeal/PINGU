import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
from urllib.request import Request, urlopen


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_models(lock_path, cache):
    lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    cache = Path(cache).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / lock["asset"]
    if archive.is_file() and sha256(archive) == lock["sha256"]:
        return archive
    url = os.environ.get("PINGU_JOINT_MODEL_ARCHIVE_URL", "").strip()
    if not url:
        raise ValueError("Set PINGU_JOINT_MODEL_ARCHIVE_URL or build the archive locally with prepare_models.py")
    temporary = archive.with_suffix(".download")
    try:
        with urlopen(Request(url, headers={"User-Agent": "PINGU-model-builder"}), timeout=60) as source:
            with temporary.open("wb") as target:
                shutil.copyfileobj(source, target, length=8 * 1024 * 1024)
        if sha256(temporary) != lock["sha256"]:
            raise ValueError("v1 archive checksum mismatch")
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch the immutable portable model archive from a configured location.")
    parser.add_argument("--lock", type=Path, default=Path(__file__).with_name("models.lock.json"))
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    print(download_models(args.lock, args.cache), flush=True)
