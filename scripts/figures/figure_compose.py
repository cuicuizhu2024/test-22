"""Figure composition (组图) — stitch individual panel PNGs into a single
multi-panel publication figure with A/B/C panel letters.

Each panel is a real, on-disk figure produced by an upstream analysis
stage (figures-as-code); this module only lays them out — it never draws
or alters the data. Pillow only.
"""
from __future__ import annotations

from math import ceil
from pathlib import Path
from typing import List, Sequence

from PIL import Image, ImageDraw, ImageFont

_LETTERS = "ABCDEFGHIJKL"


def _font(size: int):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/sphinx_rtd_theme/static/fonts/Lato-Bold.ttf",
    ]
    # matplotlib always ships a scalable bold TTF
    try:
        import matplotlib
        cands.append(str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf"))
    except Exception:
        pass
    for cand in cands:
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    # Pillow >= 10.1 supports a scalable default font
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def compose_panels(panels: Sequence[Path], out_png: Path, *, cols: int = 2,
                   panel_w: int = 900, gap: int = 18, margin: int = 14,
                   letters: bool = True, bg=(255, 255, 255)) -> Path:
    """Lay panels into a `cols`-wide grid; each scaled to `panel_w`, labelled
    A, B, C ... at top-left. Returns the saved composite path."""
    imgs: List[Image.Image] = []
    for p in panels:
        im = Image.open(p).convert("RGB")
        w, h = im.size
        imgs.append(im.resize((panel_w, max(1, round(h * panel_w / w)))))

    rows = ceil(len(imgs) / cols)
    # per-row height = tallest panel in that row
    row_h = [max((imgs[r * cols + c].height
                  for c in range(cols) if r * cols + c < len(imgs)), default=0)
             for r in range(rows)]
    W = margin * 2 + cols * panel_w + (cols - 1) * gap
    H = margin * 2 + sum(row_h) + (rows - 1) * gap

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    # bold panel letters, roughly body-text size (not oversized)
    fnt = _font(max(30, panel_w // 26))

    y = margin
    for r in range(rows):
        x = margin
        for c in range(cols):
            i = r * cols + c
            if i >= len(imgs):
                break
            canvas.paste(imgs[i], (x, y))
            if letters:
                draw.text((x + 6, y + 5), _LETTERS[i], fill=(0, 0, 0), font=fnt,
                          stroke_width=2, stroke_fill=(255, 255, 255))
            x += panel_w + gap
        y += row_h[r] + gap

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return out_png
