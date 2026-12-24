"""Cut the notebook's small crops out of the full satellite scenes and save them in data/.

Pixel values are copied as they are. No account is needed, only an internet connection.
"""
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window, transform as window_transform

DATA = Path(__file__).resolve().parent.parent / "data"
SENTINEL = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/37/Q/HU/2020/10"
LANDSAT_ID = "LC08_L1TP_167049_20201010_20201016_01_T1"
LANDSAT = f"https://storage.googleapis.com/gcp-public-data-landsat/LC08/01/167/049/{LANDSAT_ID}/{LANDSAT_ID}"

# band order in every file: red, green, blue, near infrared
S2_BANDS = ["B04", "B03", "B02", "B08"]
LS_BANDS = ["B4", "B3", "B2", "B5"]

# file name: (band addresses, left, top, columns, rows); left and top are in the scene's own UTM zone
S2_AREA = (818260, 1860760, 270, 152)
LS_AREA = (178605, 1860855, 95, 57)
CROPS = {
    "sentinel2_20201010_original.tif": ([f"{SENTINEL}/S2A_37QHU_20201010_0_L2A/{b}.tif" for b in S2_BANDS], *S2_AREA),
    "sentinel2_20201010_reprocessed.tif": ([f"{SENTINEL}/S2A_37QHU_20201010_1_L2A/{b}.tif" for b in S2_BANDS], *S2_AREA),
    "sentinel2_20201025_reprocessed.tif": ([f"{SENTINEL}/S2B_37QHU_20201025_1_L2A/{b}.tif" for b in S2_BANDS], *S2_AREA),
    "landsat8_20201010.tif": ([f"{LANDSAT}_{b}.TIF" for b in LS_BANDS], *LS_AREA),
}


def fetch(name, folder=DATA):
    """Read one crop from the full scene online and write it to folder."""
    urls, left, top, cols, rows = CROPS[name]
    bands = []
    for url in urls:
        with rasterio.open(url) as src:
            col = round((left - src.transform.c) / src.res[0])
            row = round((src.transform.f - top) / src.res[1])
            window = Window(col, row, cols, rows)
            bands.append(src.read(1, window=window))
            crs, transform = src.crs, window_transform(window, src.transform)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with rasterio.open(folder / name, "w", driver="GTiff", width=cols, height=rows, count=len(bands),
                       dtype=bands[0].dtype, crs=crs, transform=transform, compress="deflate", predictor=2) as out:
        out.write(np.stack(bands))
        out.descriptions = ("red", "green", "blue", "near infrared")
        out.update_tags(source=urls[0].rsplit("/", 1)[0])
    return folder / name


if __name__ == "__main__":
    for name in CROPS:
        path = fetch(name)
        print(f"{name:<38}{path.stat().st_size / 1024:6.0f} KB")
