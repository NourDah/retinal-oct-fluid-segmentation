"""Rasterise the thesis figures so they can be embedded in the .docx.

WHY A RASTERISER AT ALL
-----------------------
The nine figures are SVGs generated from the result files by
`figures/make_figures.py`, and until now the Word document carried a bordered
placeholder reading "insert figures/NAME.svg here". That left nine manual
steps between a re-analysis and a correct document, and a manual step that has
to be repeated is a manual step that will eventually be skipped. The figures
are now embedded by the build, so the document cannot go out with a figure
that disagrees with the table beside it.

Word accepts SVG directly only from 2016 onward and stores a raster fallback
beside it in any case, so the simplest thing that is correct everywhere is a
high-resolution PNG. At 3000 px across a 15.92 cm text column that is about
480 dots per inch -- comfortably above what print needs, and the figures are
flat vector drawings that compress to a couple of hundred kilobytes each.

HOW
---
Headless Edge, which is present on this machine and renders SVG exactly as the
browser does, so what the figures look like in the browser is what they look
like in the thesis. The SVG is wrapped in a minimal page that pins its width
and strips the body margin, and the window is sized to the figure's own aspect
ratio so the screenshot is the figure and nothing else.

Renders are cached against the SVG's modification time: a build that changes
no figure re-renders none of them.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

EDGE = Path(r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
EDGE_ALT = Path(r"C:/Program Files/Microsoft/Edge/Application/msedge.exe")

TARGET_WIDTH_PX = 2400          # see the note below
# 1800 px was ~290 dpi across the thesis text column, which was fine for the
# thesis and one short of the journal. JMI reduces a two-column figure to
# 6 3/4 in and asks for 300-600 ppi at that printed size, so the floor is
# 2025 px; 1800 px prints at 267. At 2400 a journal figure is 355 ppi and a
# thesis figure 383, both inside the window, and no figure exceeds the 2-3 MB
# per-file limit. The cache key carries the width, so raising this
# re-renders everything once.
CACHE_NAME = "render_cache.json"

PAGE = ("<!doctype html><meta charset=\"utf-8\"><style>"
        "html,body{{margin:0;padding:0;background:#fff}}"
        "svg{{display:block;width:{width}px;height:auto}}"
        "</style>{svg}")


def _edge() -> Path:
    for candidate in (EDGE, EDGE_ALT):
        if candidate.exists():
            return candidate
    raise SystemExit(
        "Microsoft Edge was not found, and it is what rasterises the figures.\n"
        "Install it, or render figures/*.svg to PNG by hand into the cache "
        "directory and re-run.")


def _wait_for(png: Path, timeout: float = 60.0) -> None:
    """Block until the screenshot exists and has stopped growing."""
    deadline = time.time() + timeout
    last, stable = -1, 0
    while time.time() < deadline:
        if png.exists():
            size = png.stat().st_size
            if size > 0 and size == last:
                stable += 1
                if stable >= 3:
                    return
            else:
                stable = 0
            last = size
        time.sleep(0.25)
    raise SystemExit(f"headless Edge produced no PNG for {png.name}")


def _size(svg: str) -> tuple[int, int]:
    """The SVG's own canvas, from its root width and height attributes."""
    head = svg[:400]
    width = re.search(r'width="(\d+)"', head)
    height = re.search(r'height="(\d+)"', head)
    if not (width and height):
        box = re.search(r'viewBox="0 0 (\d+) (\d+)"', head)
        if not box:
            raise SystemExit("cannot read the SVG canvas size")
        return int(box.group(1)), int(box.group(2))
    return int(width.group(1)), int(height.group(1))


def render(svg_path: Path, out_dir: Path) -> tuple[Path, int, int]:
    """Rasterise one SVG. Returns ``(png_path, width_px, height_px)``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / (svg_path.stem + ".png")

    cache_file = out_dir / CACHE_NAME
    cache = {}
    if cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except ValueError:
            cache = {}

    svg = svg_path.read_text(encoding="utf-8")
    native_w, native_h = _size(svg)
    scale = TARGET_WIDTH_PX / native_w
    width, height = TARGET_WIDTH_PX, round(native_h * scale)

    stamp = f"{svg_path.stat().st_mtime_ns}:{width}x{height}"
    if png.exists() and cache.get(png.name) == stamp:
        return png, width, height

    html = out_dir / (svg_path.stem + ".html")
    html.write_text(PAGE.format(width=width, svg=svg), encoding="utf-8")

    # Windows paths: headless Edge writes nothing at all when handed a POSIX
    # path for --screenshot, and reports no error while doing it.
    png.unlink(missing_ok=True)
    subprocess.run(
        [str(_edge()), "--headless", "--disable-gpu", "--no-sandbox",
         "--hide-scrollbars", f"--screenshot={png.resolve()}",
         f"--window-size={width},{height}",
         f"file:///{html.resolve()}"],
        check=False, capture_output=True, timeout=120)

    # Edge's launcher returns before the browser that actually took the
    # screenshot has finished writing it: the command exits 0, says nothing,
    # and the file appears a second or two later. So wait for the file, and
    # then wait for its size to settle rather than reading it half-written.
    _wait_for(png)
    html.unlink(missing_ok=True)

    cache[png.name] = stamp
    cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return png, width, height


def render_all(svg_dir: Path, out_dir: Path) -> dict:
    """Every figure in the directory, keyed by file name."""
    out = {}
    for svg in sorted(svg_dir.glob("*.svg")):
        png, width, height = render(svg, out_dir)
        out[svg.name] = (png, width, height)
    return out
