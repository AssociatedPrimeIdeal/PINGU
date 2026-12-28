"""Build PINGU.html from the same front-end modules used by docs/index.html."""
from __future__ import annotations

import argparse
import base64
import filecmp
import json
import re
import runpy
import shutil
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SOURCE = DOCS / "index.html"
DEMO = ROOT / "data/demo_data.h5"
CATALOG = "content/python/catalog.js"
SCRIPTS = re.compile(r'<script src="([^"]+)"></script>')
STYLES = re.compile(r'<link rel="stylesheet" href="([^"]+)">')
MEDIA = re.compile(r'assets/(?:images|videos)/[a-zA-Z0-9._/-]+\.(?:png|webp|webm|nii\.gz)')


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def read_file(name):
    path = (DOCS / name).resolve()
    if not path.is_relative_to(DOCS) or path.suffix not in {".js", ".css", ".json"}:
        raise ValueError(f"Unexpected handbook file: {name}")
    return path.read_text(encoding="utf-8")


def read_record(name, prefix, suffix=");"):
    text = read_file(name).strip()
    if not text.startswith(prefix) or not text.endswith(suffix):
        raise ValueError(f"Invalid content record: {name}")
    return json.loads(text[len(prefix):-len(suffix)])


def catalogue(files):
    calls, descriptions, topics = {}, {}, set()
    for name in files:
        if name.startswith("content/python/purposes/"):
            descriptions.update(read_record(name, "Object.assign(data.purposes,"))
        elif name.startswith("content/python/") and Path(name).name not in {"catalog.js", "graph.js", "tree.js"}:
            entry = read_record(name, "handbook.python(")
            topics.add(entry["topic"])
            calls.update(entry["functions"])
    collect = runpy.run_path(str(Path(__file__).with_name("python_inventory.py")))["collect"]
    content = collect(ROOT, {"functions": calls})
    items = content["items"]
    if set(items) | {"PINGUConfig"} != descriptions.keys():
        raise ValueError(f"Update function descriptions: {(set(items) | {'PINGUConfig'}) ^ descriptions.keys()}")
    for key, values in descriptions.items():
        if len(values) not in (2, 4, 6) or not all(isinstance(v, str) and v.strip() for v in values):
            raise ValueError(f"Missing bilingual explanation for {key}")
    for key, item in items.items():
        if item["home"] not in topics:
            raise ValueError(f"Missing topic for {key}")
        for target, line, kind in item.get("edges", []):
            if not item["line"] <= line <= item["end"] or [key, line, kind] not in items[target]["callers"]:
                raise ValueError(f"Check call at {item['file']}:{line}")
    guide = read_record("content/python/graph.js", "data.pythonGuide = ", ";")
    for _, _, ids in guide["stages"]:
        if missing := set(ids).difference(items):
            raise ValueError(f"Check graph links: {sorted(missing)}")
    tree = read_record("content/python/tree.js", "data.functionTree = ", ";")
    if set(tree["labels"]) != {item["module"] for item in items.values()} or set(tree["focus"]) != topics:
        raise ValueError("Update the function tree for the current source modules and topics.")
    for topic, keys in tree["focus"].items():
        rows = read_record(f"content/python/{topic}.js", "handbook.python(")["examples"]
        aliases = {content["aliases"].get(row[0], row[0]) for row in rows}
        if not keys or len(keys) != len(set(keys)) or any(
                uid not in items or (items[uid]["home"] != topic and uid not in aliases)
                or items[uid]["owner"] for uid in keys):
            raise ValueError(f"Check the key functions for {topic}")
    return "data.catalog = " + compact(content) + ";\n", topics


def references(topics):
    book = json.loads(read_file("content/references.json"))
    groups = {c["id"] for c in book["categories"]}
    ids, links = set(), set()
    for p in book["papers"]:
        link = p.get("doi") or p.get("url", "")
        if (p["id"] in ids or link.lower() in links or not link.startswith(("10.", "https://"))
                or p["category"] not in groups or not p["topics"] or set(p["topics"]) - topics
                or len(p["note"]) != 2 or not all(p["note"])):
            raise ValueError(f"Check reference {p['id']}")
        ids.add(p["id"])
        links.add(link.lower())
    if {p["category"] for p in book["papers"]} != groups:
        raise ValueError("Empty reference category")
    return book


def inline_asset(match):
    name = match.group(0)
    src = (DOCS / name).resolve()
    if not src.is_relative_to(DOCS / "assets"):
        raise ValueError(name)
    mime = {".png": "image/png", ".webp": "image/webp", ".webm": "video/webm", ".gz": "application/gzip"}[src.suffix]
    return f"data:{mime};base64," + base64.b64encode(src.read_bytes()).decode("ascii")


def build(output=None, *, with_demo=False, refresh=False):
    html = SOURCE.read_text(encoding="utf-8")
    files = SCRIPTS.findall(html)
    if len(files) != len(set(files)) or CATALOG not in files:
        raise ValueError("Check the scripts in docs/index.html")
    catalog, topics = catalogue(files)
    refs = references(topics)
    # Browsers restrict JSON fetches on file URLs. Keep a small file-only fallback in the entry page.
    html = re.sub(r'<script type="application/json" id="reference-data">.*?</script>',
                  lambda _: '<script type="application/json" id="reference-data">' + compact(refs) + "</script>", html, flags=re.S)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]

    def edition(page, demo):
        fields = {"version": version}
        if demo:
            fields["demo"] = {"file": demo, "bytes": DEMO.stat().st_size}
        return re.sub(r'<script id="edition">.*?</script>', lambda _: '<script id="edition">Object.assign(data,' + compact(fields) + ');</script>', page)

    sources = {f: (catalog if f == CATALOG else read_file(f)) for f in files}
    for asset in MEDIA.findall(sources["content/media.js"]):
        if not (DOCS / asset).is_file():
            raise FileNotFoundError(asset)
    if refresh:
        (DOCS / CATALOG).write_text(catalog, encoding="utf-8")
        SOURCE.write_text(edition(html, "../data/demo_data.h5"), encoding="utf-8")
    if not output:
        return
    output = Path(output).resolve()
    if output.suffix.lower() != ".html" or output.is_relative_to(DOCS):
        raise ValueError("Choose an offline HTML destination outside docs/.")
    output.parent.mkdir(parents=True, exist_ok=True)
    if with_demo:
        target = output.with_name(DEMO.name)
        if target.exists() and not filecmp.cmp(DEMO, target, shallow=False):
            raise FileExistsError(target)
        if not target.exists():
            shutil.copyfile(DEMO, target)
    html = edition(html, DEMO.name if with_demo else None)
    html = html.replace('<html lang="en">', '<html lang="en" data-bundled>')
    html = MEDIA.sub(inline_asset, html)
    html = STYLES.sub(lambda m: "<style>" + read_file(m[1]) + "</style>", html)
    sources["content/media.js"] = MEDIA.sub(inline_asset, sources["content/media.js"])
    html = SCRIPTS.sub(lambda m: "<script>" + sources[m[1]].replace("</script", r"<\/script") + "</script>", html)
    output.write_text(html, encoding="utf-8")


def on_post_build(config, **kwargs):
    build(Path(config.site_dir) / "index.html", with_demo=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--with-demo", action="store_true", help="Copy demo_data.h5 alongside the offline HTML.")
    parser.add_argument("--refresh", action="store_true", help="Update the Python index and the file-only reference snapshot.")
    args = parser.parse_args()
    if not (args.output or args.refresh):
        parser.error("Use --refresh, --output, or both.")
    build(args.output, with_demo=args.with_demo, refresh=args.refresh)
