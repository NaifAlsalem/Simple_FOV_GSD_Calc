# LEO optical payload reference

Equations, tested Python code and worked examples for the first-order design of optical imaging payloads in low Earth orbit. It started as a simple field of view (FOV) and ground sampling distance (GSD) calculator, which is still included.

> **Correction to earlier versions.** GSD was computed as altitude × tan(FOV/2), which is half the swath. It is now altitude × pixel pitch / focal length. For the original example (36 mm sensor, 50 mm lens, 500 km), the old code gave 180,000 m. With 4,000 pixels across the sensor, the correct value is 90 m. Please recheck any GSD taken from an earlier version.

## What it covers

| Topic | Results |
|---|---|
| Orbit | period, orbital and ground speed, sun-synchronous inclination, eclipse, coverage estimate |
| Viewing geometry | FOV, IFOV, swath on a spherical Earth, slant range, GSD at nadir and off-nadir |
| Optics | f-number, diffraction limit, sampling ratio Q, system MTF |
| Slit spectrometers | separate along- and across-track GSD, slit image, spectral resolution, band count |
| Radiometry | signal electrons, SNR with TDI and pixel binning, full-well limit |
| Pointing | chance of capturing a target, field of view needed |
| Sizing | focal length from GSD, aperture from Q or resolution |

It models pushbroom cameras and hyperspectral imagers in reflected sunlight (about 0.4 to 2.5 µm). Thermal infrared, detailed optical design and atmospheric correction are out of scope.

## Start here

- [leo_payload_reference.ipynb](leo_payload_reference.ipynb): a camera and a slit spectrometer worked through, with plots
- [docs/THEORY.md](docs/THEORY.md): every equation, its assumptions and how it was checked
- [field_of_view_Calcs.ipynb](field_of_view_Calcs.ipynb): the original FOV and GSD notebook, corrected, with the pixel count and altitude as inputs you set

## Install

Python 3.9 or later. The calculators need no other packages; the notebooks and tests do:

```bash
pip install -r requirements.txt
```

## Use

**Quick FOV, swath and GSD** (sensor width in mm, focal length in mm, altitude in m):

```bash
python fov_gsd_cli.py 36 50 500000 --pixels 4000
```

```
FOV: 39.60 degrees
Swath: 361898.69 m
GSD: 90 m per pixel
```

GSD needs the pixel size, so give either `--pixels` or `--pitch-um`.

**Full report for a payload.** Copy a file from `examples/`, put in your values and run:

```bash
python -m leo_optics report examples/illustrative_cubesat_hsi.json
```

The two example files are a high-resolution camera and a slit spectrometer. Setting `slit_width_um` switches to the slit model.

**From Python:**

```python
from leo_optics import Payload

p = Payload(altitude_km=694, focal_length_mm=12905, pixel_pitch_um=13,
            cross_track_pixels=30000, aperture_mm=650, wavelength_nm=650)
print(p.gsd_nadir_m, p.swath_km, p.q, p.mtf())
```

## How well it matches real instruments

`python -m leo_optics validate` compares the model with published figures:

| Instrument | Quantity | Model | Published |
|---|---|---|---|
| Pleiades PAN | GSD at nadir | 0.699 m | 0.7 m |
| EnMAP VNIR | GSD at nadir | 30.02 m | 30 m |
| EnMAP | Swath | 29.9 km | 30 km |
| EMIT | IFOV | 155.0 µrad | 155 µrad |
| WorldView-3 PAN | Mean GSD, 20° off-nadir | 0.345 m | 0.34 m |
| Sentinel-2 | Swath | 286 km | 290 km |
| Sentinel-2 | Sun-synchronous inclination | 98.54° | 98.6° |

The SNR model has been checked against hand calculations and limiting cases, but not yet against a flown instrument. The files in `examples/` are illustrative designs with assumed radiometric values.

## Tests

```bash
python -m pytest
```

## Licence

[MIT](LICENSE). You may use, change and share the code if you keep the copyright notice.
