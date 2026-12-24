"""Shared helpers: map projections, reading remote GeoTIFFs, labels and check sheets."""
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw, ImageFont
from rasterio.windows import Window

OUT = Path(__file__).resolve().parent.parent / "pictures"
S2_COGS = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs"
INTER = Path("/usr/share/fonts/opentype/inter")


def font(size, weight="Medium"):
    """Inter if installed, otherwise Pillow's built-in font."""
    path = INTER / f"Inter-{weight}.otf"
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size)


def read_window(url, x0, y0, cols, rows, bands=1):
    """Read cols x rows pixels whose top-left corner is at map position (x0, y0)."""
    with rasterio.open(url) as d:
        col = round((x0 - d.transform.c) / d.res[0])
        row = round((d.transform.f - y0) / d.res[1])
        return d.read(bands, window=Window(col, row, cols, rows))


def to_image(rgb):
    """(3, rows, cols) array of 0..1 values to an 8-bit picture."""
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype("u1").transpose(1, 2, 0))


def label(draw, xy, text, size):
    x, y = xy
    f = font(size, "SemiBold")
    w = draw.textlength(text, font=f)
    draw.rectangle((x, y, x + w + 44, y + size * 1.6), fill=(30, 30, 30))
    draw.text((x + 22, y + size * 0.8), text, font=f, fill="white", anchor="lm")


def two_panels(top, bottom, top_label, bottom_label, bar_px, bar_text, title, lines):
    """Stack two 1620 px wide panels with labels, a scale bar and a caption strip."""
    ph = top.height
    page = Image.new("RGB", (1620, 2025), "white")
    page.paste(top, (0, 0))
    page.paste(bottom, (0, ph + 8))
    d = ImageDraw.Draw(page)
    label(d, (44, 36), top_label, 54)
    label(d, (44, ph + 44), bottom_label, 54)
    bx, by = 1576 - bar_px - 40, 2 * ph + 8 - 126
    d.rectangle((bx, by, 1576, by + 90), fill=(30, 30, 30))
    d.text((bx + 20 + bar_px / 2, by + 34), bar_text, font=font(38), fill="white", anchor="mm")
    d.line([(bx + 20, by + 60), (bx + 20, by + 72), (bx + 20 + bar_px, by + 72), (bx + 20 + bar_px, by + 60)], fill="white", width=4)
    y = 2 * ph + 34
    d.text((44, y), title, font=font(42, "SemiBold"), fill="#1a1a1a")
    for i, line in enumerate(lines):
        d.text((44, y + 60 + 37 * i), line, font=font(27, "Regular"), fill="#555555")
    return page


def check_sheet(panels, marks, frame, to_map, lats, lons, metres):
    """2 x 2 sheet: provider versions above, finished versions below, same ground.

    marks: letter -> (name, x, y) with x, y as fractions of the panel.
    frame: map position of the top-left corner; metres: (width, height) of the ground.
    to_map: pyproj transformer from longitude/latitude to map position.
    """
    pw, ph = 1080, round(1080 * metres[1] / metres[0])
    gx, gy = 110, 96
    page = Image.new("RGB", (2 * pw + 2 * gx + 40, 2 * (ph + gy) + 250), "white")
    d = ImageDraw.Draw(page)
    for n, (im, title) in enumerate(panels):
        x, y = gx + n % 2 * (pw + gx), 60 + n // 2 * (ph + gy)
        page.paste(im.resize((pw, ph), Image.NEAREST if im.width < pw else Image.LANCZOS), (x, y))
        d.text((x, y - 46), title, font=font(30, "SemiBold"), fill="#111")
        for k, (_, fx, fy) in marks.items():
            cx, cy = x + fx * pw, y + fy * ph
            d.ellipse((cx - 19, cy - 19, cx + 19, cy + 19), fill="#ffe100", outline="black", width=3)
            d.text((cx, cy), k, font=font(26, "Bold"), fill="black", anchor="mm")
        for la in lats:
            yy = y + (frame[1] - to_map.transform(lons[len(lons) // 2], la)[1]) * pw / metres[0]
            d.line((x - 10, yy, x, yy), fill="#111", width=2)
            if n % 2 == 0:
                d.text((x - 14, yy), f"{la:.3f}", font=font(20), fill="#111", anchor="rm")
        for lo in lons:
            xx = x + (to_map.transform(lo, lats[len(lats) // 2])[0] - frame[0]) * pw / metres[0]
            d.line((xx, y + ph, xx, y + ph + 8), fill="#111", width=2)
            d.text((xx, y + ph + 10), f"{lo:.3f}", font=font(20), fill="#111", anchor="mt")
    for n, (k, (name, fx, fy)) in enumerate(marks.items()):
        lo, la = to_map.transform(frame[0] + fx * metres[0], frame[1] - fy * metres[1], direction="INVERSE")
        d.text((gx + n % 2 * (pw + gx), 2 * (ph + gy) + 72 + n // 2 * 48),
               f"{k}  {name}:  {la:.4f} N, {lo:.4f} E", font=font(28), fill="#111")
    return page
