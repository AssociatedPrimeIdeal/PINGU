from base64 import b64encode
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image


@lru_cache(maxsize=1)
def penguin_uri():
    path = Path(__file__).resolve().parents[1] / "ui" / "assets" / "pingu-logo.png"
    with Image.open(path) as source:
        icon = source.convert("RGBA")
    icon.thumbnail((64, 64), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    icon.save(buffer, format="PNG", optimize=True)
    return "data:image/png;base64," + b64encode(buffer.getvalue()).decode("ascii")
