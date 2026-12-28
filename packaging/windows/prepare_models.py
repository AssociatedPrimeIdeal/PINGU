import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pingu.runtime.paths import (
    JOINT_MODEL_VERSION, JOINT_MODEL_FILES, JOINT_MODEL_PROFILE,
    joint_checkpoint_path, verify_joint_model,
)


def prepare_model_archive(output, folder=None):
    checkpoint = verify_joint_model(folder) if folder is not None else joint_checkpoint_path()
    model = checkpoint.parent.parent
    manifest = {
        "schema_version": 4,
        "profile": JOINT_MODEL_PROFILE,
        "model_version": JOINT_MODEL_VERSION,
        "files": {path.as_posix(): digest for path, digest in JOINT_MODEL_FILES.items()},
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".part")
    def entry(name):
        info = zipfile.ZipInfo(name)
        info.create_system = 3
        return info

    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(entry("models/manifest.json"), json.dumps(manifest, indent=2) + "\n")
        for relative in sorted(JOINT_MODEL_FILES):
            source = checkpoint if relative.name == checkpoint.name else model / relative
            name = f"models/{JOINT_MODEL_PROFILE}/{relative.as_posix()}"
            with source.open("rb") as original, archive.open(entry(name), "w") as target:
                shutil.copyfileobj(original, target, length=8 * 1024 * 1024)
    temporary.replace(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Package the v1 checkpoint for a portable build.")
    parser.add_argument("--model", type=Path, help="Verified v1 model directory")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(prepare_model_archive(args.output, args.model))
