"""Farasan Islands Protected Area: Landsat 8 (30 m) and Sentinel-2 (10 m), 10 October 2020."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy.ndimage import uniform_filter

from common import OUT, S2_COGS, check_sheet, read_window, to_image, two_panels

S2 = f"{S2_COGS}/37/Q/HU/2020/10/S2A_37QHU_20201010_0_L2A"       # original processing, baseline 02.14
LS_ID = "LC08_L1TP_167049_20201010_20201016_01_T1"
LS = f"https://storage.googleapis.com/gcp-public-data-landsat/LC08/01/167/049/{LS_ID}/{LS_ID}"
X0, Y0, COLS, ROWS = 818260, 1860760, 270, 152                   # frame, UTM zone 37N, 10 m pixels
LX, LY = 176775, 1863015                                         # Landsat window corner, UTM zone 38N
SHIFT_E, SHIFT_N = 10, 20                                        # metres Landsat is moved east and north
WHITE, GAMMA = 4400, 0.68                                        # 0.44 reflectance maps to white


def tone(v):
    """The same brightness curve for red, green and blue, so it does not change their order."""
    return (np.clip(v / WHITE, 0, 1) ** GAMMA * 255).round() / 255


def main():
    with ThreadPoolExecutor(8) as pool:
        s2 = np.stack(list(pool.map(lambda b: read_window(f"{S2}/{b}.tif", X0, Y0, COLS, ROWS),
                                    ["B04", "B03", "B02", "B08"]))).astype("f4")
        ls = np.stack(list(pool.map(lambda b: read_window(f"{LS}_{b}.TIF", LX, LY, 200, 200),
                                    ["B4", "B3", "B2"]))).astype("f4")
        tci = read_window(f"{S2}/TCI.tif", X0, Y0, COLS, ROWS, [1, 2, 3])
    to38 = Transformer.from_crs(32637, 32638, always_xy=True)

    def landsat_at(x, y, east=0, north=0):
        """Value of the Landsat pixel under each map position (nearest pixel, no blending)."""
        ux, uy = to38.transform(x, y)
        return ls[:, np.floor((LY - uy + north) / 30).astype(int), np.floor((ux - LX - east) / 30).astype(int)]

    # Colour match: for each band, one gain and offset that brings the typical Landsat value of
    # mangrove, deep water and sand to the Sentinel-2 value, with equal weight for each surface.
    gx, gy = np.meshgrid(X0 + 5 + 10 * np.arange(COLS), Y0 - 5 - 10 * np.arange(ROWS))
    under = landsat_at(gx, gy, SHIFT_E, SHIFT_N)
    ndvi = (s2[3] - s2[0]) / (s2[3] + s2[0])
    surfaces = {"mangrove": ndvi > 0.5, "deep water": (s2[0] < 500) & (ndvi < 0), "sand": s2[0] > 3500}
    px = X0 + (np.arange(1620) + 0.5) * 10 / 6
    py = Y0 - (np.arange(912) + 0.5) * 10 / 6
    big = landsat_at(*np.meshgrid(px, py), SHIFT_E, SHIFT_N)
    for i, name in enumerate(["red", "green", "blue"]):
        smooth = uniform_filter(s2[i], 3)
        gain, offset = np.polyfit([np.median(under[i][m]) for m in surfaces.values()],
                                  [np.median(smooth[m]) for m in surfaces.values()], 1)
        big[i] = big[i] * gain + offset
        print(f"Landsat {name}: gain {gain:.4f}, offset {offset:.0f}")
    for name, m in surfaces.items():
        print(f"Sentinel-2 {name}: reflectance R G B =", (np.median(s2[:3, m], 1) / 1e4).round(3))

    top = to_image(tone(big))
    bottom = to_image(tone(s2[:3])).resize((1620, 912), Image.NEAREST)
    two_panels(top, bottom, "30 m per pixel", "10 m per pixel", 120, "200 m",
               "Mangroves in the Farasan Islands Protected Area, Saudi Arabia",
               ["10 Oct 2020, 23 minutes apart. Top: Landsat 8, courtesy of the U.S. Geological Survey.",
                "Bottom: Sentinel-2, contains modified Copernicus Sentinel data 2020. Colours adjusted in both."],
               ).save(OUT / "farasan-30m-vs-10m.png")

    raw = landsat_at(*np.meshgrid(px, py))
    lo, hi = np.percentile(raw, 0.1), np.percentile(raw, 99.9)
    marks = {"A": ("Mangroves inside the island", 0.3642, 0.4276), "B": ("Bare sand, north end of the island", 0.4321, 0.2741),
             "C": ("Mangroves on the next shore", 0.7914, 0.8443), "D": ("Southern tip of the island", 0.3457, 0.8114),
             "E": ("Pale shallow bank", 0.7160, 0.9211)}
    check_sheet([(to_image((raw - lo) / (hi - lo)), "Landsat 8 measured values, one plain brightness setting"),
                 (Image.fromarray(tci.transpose(1, 2, 0)), "Sentinel-2, ESA ready-made colour file"),
                 (top, "My version, top: colours matched to Sentinel-2, moved 22 m"),
                 (bottom, "My version, bottom: brightness and colour reset")],
                marks, (X0, Y0), Transformer.from_crs(4326, 32637, always_xy=True),
                [16.796, 16.800, 16.804, 16.808], [41.990, 41.995, 42.000, 42.005, 42.010], (2700, 1520),
                ).save(OUT / "farasan-source-check.png")


if __name__ == "__main__":
    main()
