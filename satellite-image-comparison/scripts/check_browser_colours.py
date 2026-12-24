"""Why Copernicus Browser shows the Farasan mangroves of 10 October 2020 as black.

Compares the two published versions of the same Sentinel-2 scene, and draws the reprocessed one
with Sentinel Hub's public "L2A True Color Optimized" formula.
"""
import numpy as np
from PIL import Image, ImageDraw

from common import OUT, S2_COGS, font, read_window, to_image
from make_farasan import COLS, ROWS, S2, X0, Y0, tone

VERSIONS = {"original, baseline 02.14 (10 Oct)": S2,
            "reprocessed, baseline 05.00 (10 Oct)": f"{S2_COGS}/37/Q/HU/2020/10/S2A_37QHU_20201010_1_L2A",
            "reprocessed, baseline 05.00 (25 Oct)": f"{S2_COGS}/37/Q/HU/2020/10/S2B_37QHU_20201025_1_L2A"}


def optimized(rgb, max_r=3.0, mid_r=0.13, sat=1.2, gamma=1.8, g_off=0.01):
    """github.com/sentinel-hub/custom-scripts, sentinel-2/l2a_optimized"""
    a = np.clip(rgb / max_r, 0, 1)
    a = a * (a * (mid_r / max_r) - 1) / (a * (2 * mid_r / max_r - 1) - mid_r / max_r)
    p = g_off ** gamma
    a = ((a + g_off) ** gamma - p) / ((1 + g_off) ** gamma - p)
    a = np.clip(a.mean(0, keepdims=True) * (1 - sat) + a * sat, 0, 1)
    return np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)


def main():
    data = {k: np.stack([read_window(f"{u}/{b}.tif", X0, Y0, COLS, ROWS) for b in ("B04", "B03", "B02", "B08")]) / 1e4
            for k, u in VERSIONS.items()}
    first, again, later = data.values()
    ndvi = (first[3] - first[0]) / (first[3] + first[0])
    surfaces = {"mangrove": ndvi > 0.5, "deep water": (first[0] < 0.05) & (ndvi < 0), "sand": first[0] > 0.35}
    for k, d in data.items():
        print(k)
        for name, m in surfaces.items():
            print(f"   {name:10s} R G B NIR =", np.median(d[:, m], 1).round(3))
    page = Image.new("RGB", (1080 * 2 + 60, 2 * 670 + 20), "white")
    draw = ImageDraw.Draw(page)
    for n, (im, t) in enumerate([
            (optimized(again[:3]), "10 Oct, reprocessed file, browser-style formula"),
            (tone(first[:3] * 1e4), "10 Oct, original file, as in our picture"),
            (optimized(later[:3]), "25 Oct, reprocessed file, browser-style formula"),
            (tone(later[:3] * 1e4), "25 Oct, reprocessed file, our brightness curve")]):
        x, y = 20 + n % 2 * 1100, 52 + n // 2 * 670
        page.paste(to_image(im).resize((1080, 608), Image.NEAREST), (x, y))
        draw.text((x, y - 42), t, font=font(30, "SemiBold"), fill="#111")
    page.save(OUT / "farasan-browser-colours.png")


if __name__ == "__main__":
    main()
