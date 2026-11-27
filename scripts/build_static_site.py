"""
Builds a static copy of the landing page for GitHub Pages (or any static host).

The FastAPI app serves assets from /static/...; a project page on GitHub Pages lives under
/<repo>/, so absolute paths are rewritten to relative ones. The page is marked as a static
preview, which makes the workstation and sign-in buttons explain how to run the backend instead
of calling an API that is not there. Everything on the landing page, including the real model
showcase, works without a backend.

    python -m scripts.build_static_site --out site
"""

import argparse
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "backend" / "app" / "static"
TEXT_FILES = {".html", ".js", ".css", ".json"}
SKIP = {"__probe.js", "__probe.html", "__frame.html"}


def rewrite(text: str) -> str:
    # "/static/x" and '/static/x' and `/static/x` -> "static/x"
    return re.sub(r"""(["'`(])/static/""", r"\1static/", text)


def build(out: Path) -> None:
    out = out.resolve()
    # The output folder is deleted and rebuilt, so refuse anything that could hold real files.
    if out in (ROOT, ROOT.parent, STATIC) or ROOT.is_relative_to(out) or STATIC.is_relative_to(out):
        raise SystemExit(f"Refusing to use {out} as output: it contains the project.")
    if out.exists():
        if not (out / ".nojekyll").exists():
            raise SystemExit(f"{out} exists and was not created by this script; choose an empty or new folder.")
        shutil.rmtree(out)
    (out / "static").mkdir(parents=True)

    for src in STATIC.rglob("*"):
        if src.is_dir() or src.name in SKIP:
            continue
        rel = src.relative_to(STATIC)
        if rel.as_posix() == "index.html":
            continue
        dst = out / "static" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT_FILES:
            dst.write_text(rewrite(src.read_text(encoding="utf-8")), encoding="utf-8")
        else:
            shutil.copy2(src, dst)

    html = rewrite((STATIC / "index.html").read_text(encoding="utf-8"))
    html = html.replace("<html lang=\"en\">", "<html lang=\"en\" data-static-preview=\"true\">", 1)
    if 'data-static-preview="true"' not in html:
        raise SystemExit("Could not mark index.html as a static preview (<html lang=\"en\"> not found).")
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")  # serve files as-is

    leftovers = [p for p in out.rglob("*") if p.suffix in TEXT_FILES and re.search(r"""["'`(]/static/""", p.read_text(encoding="utf-8"))]
    if leftovers:
        raise SystemExit(f"Absolute /static/ paths remain in: {leftovers}")
    files = sum(1 for p in out.rglob("*") if p.is_file())
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"Built {out}: {files} files, {size / 1024:.0f} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "site")
    build(ap.parse_args().out)
