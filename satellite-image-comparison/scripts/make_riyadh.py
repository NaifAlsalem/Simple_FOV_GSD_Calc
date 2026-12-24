"""King Abdullah Financial District, Riyadh: Sentinel-2 (10 m, 7 Sep 2022) and Satellogic (1 m, 6 Sep 2022)."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer

from common import OUT, S2_COGS, check_sheet, read_window, to_image, two_panels

S2 = f"{S2_COGS}/38/R/PN/2022/9/S2A_38RPN_20220907_0_L2A"
EV = "https://satellogic-earthview.s3.us-west-2.amazonaws.com/data/tif/zone=38N"
X0, Y0, SIZE = 664720, 2740830, 2300      # area used to set colours, metres, UTM zone 38N
FX, FY, FW, FH = 610, 500, 1080, 610      # the picture's frame inside that area, metres
SHIFT_N = 4                               # metres Satellogic is moved north


def satellogic(kind, dtype):
    """Place the 384 m tiles side by side by their coordinates. No blending."""
    out = np.zeros((3, SIZE, SIZE), dtype)

    def tile(xy):
        x, y = xy
        name = f"20220906_102301_SN30_38N_{x}_{y}_{kind}.tif"
        with rasterio.open(f"{EV}/region={x}_{y}/date=2022-09-06/{name}") as d:
            return x, y, d.read([1, 2, 3])

    grid = [(665527 + 384 * i, 2740031 + 384 * j) for i in range(-3, 4) for j in range(-3, 4)]
    with ThreadPoolExecutor(12) as pool:
        for x, y, a in pool.map(tile, grid):
            c, r = x - X0, Y0 - y
            r0, c0, r1, c1 = max(r, 0), max(c, 0), min(r + 384, SIZE), min(c + 384, SIZE)
            if r1 > r0 and c1 > c0:
                out[:, r0:r1, c0:c1] = a[:, r0 - r:r1 - r, c0 - c:c1 - c]
    return out


def main():
    n = SIZE // 10
    with ThreadPoolExecutor(3) as pool:
        s2 = np.stack(list(pool.map(lambda b: read_window(f"{S2}/{b}.tif", X0, Y0, n, n), ["B04", "B03", "B02"]))).astype("f4")
    sat = np.roll(satellogic("TOA", "f4"), -SHIFT_N, 1)
    coarse = sat.reshape(3, n, 10, n, 10).mean((2, 4))
    for i, name in enumerate(["red", "green", "blue"]):       # match mean and contrast of each band
        gain = s2[i].std() / coarse[i].std()
        offset = s2[i].mean() - coarse[i].mean() * gain
        sat[i] = sat[i] * gain + offset
        print(f"Satellogic {name}: gain {gain:.3f}, offset {offset:.0f}")
    lo = np.array([np.percentile(b, 1.0) for b in s2])[:, None, None]
    hi = np.array([np.percentile(b, 99.2) for b in s2])[:, None, None]

    def tone(v):
        v = np.clip((v - lo) / (hi - lo), 0, 1.6) ** 0.72                             # limits and mid-tones
        v = np.where(v > 0.8, 0.8 + 0.2 * (1 - np.exp(-(v - 0.8) / 0.2)), v)          # soften highlights
        grey = v.mean(0, keepdims=True)
        return grey + (v - grey) * 1.05                                               # 5 % more colour

    top = to_image(tone(s2)).crop((FX // 10, FY // 10, (FX + FW) // 10, (FY + FH) // 10)).resize((1620, 915), Image.NEAREST)
    bottom = to_image(tone(sat)).crop((FX, FY, FX + FW, FY + FH)).resize((1620, 915), Image.LANCZOS)
    two_panels(top, bottom, "10 m per pixel", "1 m per pixel", 150, "100 m",
               "King Abdullah Financial District, Riyadh",
               ["Top: Sentinel-2, 7 Sep 2022. Contains modified Copernicus Sentinel data 2022.",
                "Bottom: Satellogic NewSat, 6 Sep 2022. Satellogic EarthView, CC BY 4.0. Colours adjusted in both."],
               ).save(OUT / "riyadh-10m-vs-1m.png")

    frame = (X0 + FX, Y0 - FY)
    tci = read_window(f"{S2}/TCI.tif", *frame, FW // 10, FH // 10, [1, 2, 3])
    visual = satellogic("VISUAL", "u1")[:, FY:FY + FH, FX:FX + FW]
    marks = {"A": ("Pale deck over the highway", 246 / 1080, 239 / 610), "B": ("White wavy roof (metro station)", 803 / 1080, 141 / 610),
             "C": ("Dark green pond, triangular", 115 / 1080, 357 / 610), "D": ("Large grey sloping roof", 668 / 1080, 265 / 610),
             "E": ("Garden with curved green beds", 466 / 1080, 421 / 610)}
    check_sheet([(Image.fromarray(tci.transpose(1, 2, 0)), "ESA ready-made colour file, Sentinel-2, 7 Sep 2022, 10 m pixels"),
                 (Image.fromarray(visual.transpose(1, 2, 0)), "Satellogic ready-made colour file, 6 Sep 2022, 1 m pixels"),
                 (top, "My version, top: same scene, brightness and colour reset"),
                 (bottom, "My version, bottom: colours matched to top, moved 4 m")],
                marks, frame, Transformer.from_crs(4326, 32638, always_xy=True),
                [24.764, 24.766, 24.768], [46.636, 46.638, 46.640, 46.642, 46.644], (FW, FH),
                ).save(OUT / "riyadh-source-check.png")


if __name__ == "__main__":
    main()
