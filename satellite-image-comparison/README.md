# Satellite image comparison: what pixel size shows

Two places, each shown at two pixel sizes with real satellite data.

Start with [farasan_30m_vs_10m.ipynb](farasan_30m_vs_10m.ipynb). It goes from the measured bands to the finished comparison, and works out how much mangrove cover is missed at 30 m. It runs offline from the small crops in `data`. The scripts download the source data and rebuild every picture.

| Picture | Place | Coarse | Fine |
|---|---|---|---|
| [farasan-30m-vs-10m.png](pictures/farasan-30m-vs-10m.png) | Mangroves, Farasan Islands Protected Area | Landsat 8, 30 m, 10 Oct 2020, 07:32 UTC | Sentinel-2A, 10 m, 10 Oct 2020, 07:55 UTC |
| [riyadh-10m-vs-1m.png](pictures/riyadh-10m-vs-1m.png) | King Abdullah Financial District, Riyadh | Sentinel-2A, 10 m, 7 Sep 2022, 07:43 UTC | Satellogic NewSat-30, 1 m, 6 Sep 2022, 10:23 UTC |

The two `*-source-check.png` sheets put the data as supplied next to the finished pictures, with coordinates and landmarks. [farasan-browser-colours.png](pictures/farasan-browser-colours.png) explains the colours in Copernicus Browser.

## Sources and credits

| Scene | ID | Credit to keep with the picture |
|---|---|---|
| Sentinel-2, Farasan | `S2A_MSIL2A_20201010T073831_N0214_R092_T37QHU_20201010T094848` | Contains modified Copernicus Sentinel data 2020 |
| Landsat 8, Farasan | `LC08_L1TP_167049_20201010_20201016_01_T1` | Landsat 8 courtesy of the U.S. Geological Survey |
| Sentinel-2, Riyadh | `S2A_MSIL2A_20220907T072631_N0400_R049_T38RPN_20220907T112058` | Contains modified Copernicus Sentinel data 2022 |
| Satellogic, Riyadh | `20220906_102301_SN30`, 384 m tiles | Satellogic EarthView, CC BY 4.0, colours adjusted |

These credits are printed in the pictures. The image data keeps its providers' terms, whatever licence covers the code.

Protected status of the Farasan Islands: [management plan, National Center for Wildlife](https://ncw.gov.sa/assets/files/open-data/Farasan_Islands_PA_General_Management_Plan.pdf).

## Data

Full scenes are 50 to 160 MB per band, so `data` holds crops of the red, green, blue and near-infrared bands with the pixel values unchanged.

| File | Scene | Size |
|---|---|---|
| `sentinel2_20201010_original.tif` | Sentinel-2A, 10 Oct 2020, baseline 02.14 | 225 KB |
| `sentinel2_20201010_reprocessed.tif` | the same scene, baseline 05.00 | 202 KB |
| `sentinel2_20201025_reprocessed.tif` | Sentinel-2B, 25 Oct 2020, baseline 05.00 | 223 KB |
| `landsat8_20201010.tif` | Landsat 8, 10 Oct 2020 | 36 KB |

`python scripts/fetch_crops.py` makes them again from the public archives. No account is needed. Both providers allow the crops to be shared: [Sentinel licence](https://ads.atmosphere.copernicus.eu/licences/ec-sentinel), [USGS on Landsat](https://usgs.gov/faqs/are-there-any-restrictions-use-or-redistribution-landsat-data).

## Processing

**Farasan**
1. Sentinel-2: bands B04, B03 and B02 (surface reflectance). One brightness curve for all three colours: 0.44 reflectance is white, gamma 0.68.
2. Landsat: bands B4, B3 and B2 (top of atmosphere). One gain and offset per colour, set so that mangrove, deep water and sand match Sentinel-2. Then the same brightness curve.
3. Landsat moved 10 m east and 20 m north to line up. Each pixel is drawn as a plain block. Landsat's blocks look slightly tilted because its file uses the neighbouring map zone.

**Riyadh**
1. Sentinel-2: bands B04, B03 and B02. Separate dark and bright limits per colour (1st and 99.2nd percentiles), gamma 0.72, softened highlights, 5 % more colour.
2. Satellogic: top-of-atmosphere tiles placed side by side without blending. Mean and contrast of each colour matched to Sentinel-2, then the same brightness steps.
3. Satellogic moved 4 m north and enlarged 1.5 times with Lanczos resizing. Sentinel-2 pixels are drawn as plain blocks.

Nothing was drawn in, removed or sharpened as a separate step. The colours are for viewing, not for measurement.

## Why Copernicus Browser shows black mangroves on 10 October 2020

ESA has published this scene twice, and the visible bands differ a lot. Median surface reflectance in the picture's frame:

| Surface | Version | Red | Green | Blue | Near infrared |
|---|---|---|---|---|---|
| Mangrove | original, 02.14 | 0.072 | 0.076 | 0.040 | 0.289 |
| Mangrove | reprocessed, 05.00 | 0.000 | 0.000 | 0.000 | 0.402 |
| Deep water | original | 0.023 | 0.143 | 0.135 | 0.003 |
| Deep water | reprocessed | 0.000 | 0.008 | 0.010 | 0.000 |
| Sand | original | 0.402 | 0.313 | 0.231 | 0.483 |
| Sand | reprocessed | 0.634 | 0.444 | 0.299 | 0.751 |

Drawing the reprocessed file with Sentinel Hub's public [L2A True Color Optimized](https://custom-scripts.sentinel-hub.com/sentinel-2/l2a_optimized/) formula reproduces the browser's view closely. That the browser uses this file and formula is inferred from the match.

The likely cause is too strong an atmospheric correction in the reprocessed file. Living leaves do not reflect zero green light, and the reprocessed scene of 25 October gives mangrove values of 0.062, 0.061 and 0.025, close to the original file. The pictures here use the original file.

## Limits

- Mangroves were identified from a strong vegetation signal (NDVI above 0.5) and the management plan's description, not from a field check.
- The satellites fly at different heights, so the difference in detail is not due to optics alone.
- Satellogic's file has 1 m pixels. The view was 18.6° off vertical, so the sensor's own pixels were probably slightly larger.

## Run it

```
pip install -r scripts/requirements.txt
jupyter notebook farasan_30m_vs_10m.ipynb
python scripts/make_farasan.py
python scripts/make_riyadh.py
python scripts/check_browser_colours.py
```

The notebook works offline. The scripts need an internet connection, and their labels use the Inter font if it is installed.
