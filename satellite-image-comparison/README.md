# Pixel size in real satellite images

The same ground seen at two pixel sizes, for two places in Saudi Arabia. The images are drawn as measured, with no sharpening, smoothing or colour correction.

| Farasan Islands: 30 m and 10 m | Jeddah: 10 m and 1 m |
|---|---|
| ![Mangrove islet at 30 m and 10 m per pixel](pictures/farasan-30m-vs-10m.png) | ![King Abdullah Sports City at 10 m and 1 m per pixel](pictures/jeddah-10m-vs-1m.png) |

[resolution_comparison.ipynb](resolution_comparison.ipynb) makes both pictures from the crops in `data` and runs offline:

```
pip install -r requirements.txt
jupyter notebook resolution_comparison.ipynb
```

## What is done to the images

| Step | Why |
|---|---|
| Crop | A full band is 55 to 120 MB |
| Pixel values to top-of-atmosphere reflectance | Each provider stores it with a different scale |
| Reflectance 0 to 0.4 drawn as black to white | A screen needs a range. It is linear and the same for all images and colours |
| Landsat pixel corners converted from UTM zone 38N to 37N | Puts Landsat on the same map as Sentinel-2 without changing its pixels |
| Satellogic tiles placed side by side | The data is published in 384 m tiles |

## Data

| File | Scene | Taken (UTC) |
|---|---|---|
| `farasan_landsat8_30m.tif` | `LC08_L1TP_167049_20201010_20201016_01_T1` | 10 Oct 2020, 07:32 |
| `farasan_sentinel2_10m.tif` | `S2A_MSIL1C_20201010T073831_N0209_R092_T37QHU_20201010T084305` | 10 Oct 2020, 07:55 |
| `jeddah_sentinel2_10m.tif` | `S2B_MSIL1C_20221217T075239_N0509_R135_T37QEE_20221217T082852` | 17 Dec 2022 |
| `jeddah_satellogic_1m.tif` | `20221213_075043_SN16`, tiles in zone 37N | 13 Dec 2022, 07:50 |

Bands are red, green, blue, in the original integer values. `python get_data.py` cuts the crops again from the public archives. It needs no account and takes a few minutes.

The closest Sentinel-2 pass to the 1 m image of Jeddah was on 12 December, but clouds covered the stadium. The 17 December pass is clear.

## Credits

- Landsat 8 courtesy of the U.S. Geological Survey ([terms](https://usgs.gov/faqs/are-there-any-restrictions-use-or-redistribution-landsat-data))
- Contains modified Copernicus Sentinel data 2020 and 2022 ([licence](https://ads.atmosphere.copernicus.eu/licences/ec-sentinel))
- [Satellogic EarthView](https://registry.opendata.aws/satellogic-earthview/), CC BY 4.0, cropped and joined

Keep these credits with the pictures. The MIT licence of this repo covers the code, not the image data.

Farasan Islands Protected Area: [management plan, National Center for Wildlife](https://ncw.gov.sa/assets/files/open-data/Farasan_Islands_PA_General_Management_Plan.pdf). The mangroves were identified from the images and this plan, not in the field.
