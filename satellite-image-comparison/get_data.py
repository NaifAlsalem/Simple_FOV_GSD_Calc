"""Cut the crops in data/ from the full satellite scenes. Pixel values are not changed.

Usage: python get_data.py
"""
import os

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.windows import from_bounds

GOOGLE = "https://storage.googleapis.com/"

FARASAN_S2 = (GOOGLE + "gcp-public-data-sentinel-2/tiles/37/Q/HU/"
              "S2A_MSIL1C_20201010T073831_N0209_R092_T37QHU_20201010T084305.SAFE/GRANULE/"
              "L1C_T37QHU_A027688_20201010T074206/IMG_DATA/T37QHU_20201010T073831_{}.jp2")
FARASAN_LANDSAT = (GOOGLE + "gcp-public-data-landsat/LC08/01/167/049/"
                   "LC08_L1TP_167049_20201010_20201016_01_T1/"
                   "LC08_L1TP_167049_20201010_20201016_01_T1_{}.TIF")
JEDDAH_S2 = (GOOGLE + "gcp-public-data-sentinel-2/tiles/37/Q/EE/"
             "S2B_MSIL1C_20221217T075239_N0509_R135_T37QEE_20221217T082852.SAFE/GRANULE/"
             "L1C_T37QEE_A030191_20221217T075233/IMG_DATA/T37QEE_20221217T075239_{}.jp2")
JEDDAH_SATELLOGIC = ("https://satellogic-earthview.s3.us-west-2.amazonaws.com/data/tif/zone=37N/"
                     "region={0}_{1}/date=2022-12-13/20221213_075043_SN16_37N_{0}_{1}_TOA.tif")

# left, bottom, right, top in metres, in the UTM zone of each file
FARASAN = (818260, 1859240, 820960, 1860760)
FARASAN_38N = (178605, 1859145, 181455, 1860855)    # same ground, Landsat uses the next zone
JEDDAH = (516210, 2406180, 517810, 2407080)


def save(name, pixels, crs, transform):
    path = os.path.join("data", name)
    with rasterio.open(path, "w", driver="GTiff", count=3, height=pixels.shape[1], width=pixels.shape[2],
                       dtype=pixels.dtype, crs=crs, transform=transform, compress="deflate", predictor=2) as dst:
        dst.write(pixels)
    print(f"{path}: {os.path.getsize(path) / 1024:.0f} KB")


def crop(name, url, bands, area):
    pixels = []
    for band in bands:                  # red, green, blue
        with rasterio.open(url.format(band)) as src:
            window = from_bounds(*area, src.transform).round_offsets().round_lengths()
            pixels.append(src.read(1, window=window))
            crs, transform = src.crs, src.window_transform(window)
    save(name, np.stack(pixels), crs, transform)


def join_tiles(name, url, area):
    # Satellogic publishes 384 m tiles, so the area needs several of them side by side
    tiles = [rasterio.open(url.format(x, y))
             for x in range(516114, area[2], 384) for y in range(2406412, area[3] + 384, 384)]
    pixels, transform = merge(tiles, bounds=area, indexes=[1, 2, 3])
    save(name, pixels, tiles[0].crs, transform)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    crop("farasan_landsat8_30m.tif", FARASAN_LANDSAT, ["B4", "B3", "B2"], FARASAN_38N)
    crop("farasan_sentinel2_10m.tif", FARASAN_S2, ["B04", "B03", "B02"], FARASAN)
    crop("jeddah_sentinel2_10m.tif", JEDDAH_S2, ["B04", "B03", "B02"], JEDDAH)
    join_tiles("jeddah_satellogic_1m.tif", JEDDAH_SATELLOGIC, JEDDAH)
