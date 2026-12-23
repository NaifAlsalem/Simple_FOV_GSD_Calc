<p align="center">
  <img src="docs/images/banner.svg" alt="LEO Optical Payload Reference: a satellite imaging a strip of the Earth" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced" alt="Python 3.9 or later">
  <img src="https://img.shields.io/badge/core-no%20dependencies-00a888" alt="The core has no dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-e76624" alt="MIT licence"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-it-covers">What it covers</a> ·
  <a href="#the-geometry-in-one-picture">Geometry</a> ·
  <a href="#how-the-code-fits-together">Code map</a> ·
  <a href="#checked-against-real-satellites">Validation</a> ·
  <a href="docs/THEORY.md">Theory guide</a>
</p>

Use this repository to answer the first questions in designing a satellite camera: how small a pixel on the ground, how wide a swath, how sharp, and how clean the signal. It has the equations, tested Python code and worked examples for optical payloads in low Earth orbit (LEO).

## Quick start

```bash
git clone https://github.com/NaifAlsalem/Simple_FOV_GSD_Calc.git
cd Simple_FOV_GSD_Calc
python fov_gsd_cli.py 36 50 500000 --pixels 4000
```

```
FOV: 39.60 degrees
Swath: 361898.69 m
GSD: 90 m per pixel
```

The inputs are sensor width (mm), focal length (mm) and altitude (m). The ground sampling distance (GSD) also needs the pixel size, so add either `--pixels` or `--pitch-um`.

**Where to go next**

| I want to… | Open |
|---|---|
| Try my own camera's numbers | [field_of_view_Calcs.ipynb](field_of_view_Calcs.ipynb) |
| See two full designs worked through, with plots | [leo_payload_reference.ipynb](leo_payload_reference.ipynb) |
| Read the equations and their limits | [docs/THEORY.md](docs/THEORY.md) |

The notebooks and tests need a few packages: `pip install -r requirements.txt`.

## What it covers

| | Topic | You get |
|:-:|---|---|
| 🛰️ | **Orbit** | period, orbital and ground speed, sun-synchronous inclination, eclipse, coverage estimate |
| 📐 | **Viewing geometry** | field of view (FOV), swath on a curved Earth, slant range, GSD straight down and off to the side |
| 🔭 | **Optics** | f-number, diffraction limit, sampling ratio Q, sharpness (MTF) |
| 🌈 | **Slit spectrometers** | along- and across-track GSD, slit image, spectral resolution, number of bands |
| 📶 | **Radiometry** | signal, signal-to-noise ratio (SNR) with TDI and pixel binning, full-well limit |
| 🎯 | **Pointing** | chance of capturing a target, field of view needed |
| 📏 | **Sizing** | focal length from GSD, aperture from Q or resolution |

It models pushbroom cameras and hyperspectral imagers in reflected sunlight, about 0.4 to 2.5 µm. Thermal infrared, detailed optical design and atmospheric correction are out of scope.

## The geometry in one picture

<p align="center">
  <img src="docs/images/geometry.svg" alt="Left: a satellite looking straight down, showing altitude, field of view, swath and the GSD of one pixel. Right: a satellite looking to the side, showing off-nadir angle, slant range and incidence angle." width="100%">
</p>

## What the results look like

<p align="center">
  <img src="docs/images/results.svg" alt="Three charts: GSD grows with off-nadir angle; system MTF falls with spatial frequency; the share of passes that capture a target rises with field of view." width="100%">
</p>

These come from the two designs in `examples/`: the first two charts from the high-resolution camera, the third from the spectrometer. Both designs are illustrative, with assumed values.

## Model your own payload

Copy a file from [`examples/`](examples), put in your values and run:

```bash
python -m leo_optics report examples/illustrative_cubesat_hsi.json
```

<details>
<summary><b>See the full report</b></summary>

```
Illustrative CubeSat hyperspectral imager

Orbit
  Altitude                            600 km
  Period                              96.69 min
  Orbital speed                       7.558 km/s
  Ground speed                        6.900 km/s
  Sun-synchronous inclination         97.79 deg

Geometry
  Field of view                       2.387 deg
  IFOV                                18.750 urad cross-track, 75.000 urad along-track
  GSD at nadir                        11.250 m cross-track, 45.000 m along-track
  Swath                               25.00 km
  Line time                           6.5215 ms (153 lines/s)
  Motion during exposure              31.500 m
  Equator coverage, no overlap        107.6 days

Pointing
  3-sigma error on the ground         9.43 km
  Whole target in view                96.1% of passes
  Field of view for 3-sigma capture   2.946 deg

Spectral
  Slit image on detector              4.00 pixels
  Spectral resolution (FWHM)          10.00 nm
  Bands                               40

Optics
  f-number                            f/4.00
  Rayleigh resolution at nadir        7.930 m
  Sampling ratio Q, cross-track       0.578
  MTF at Nyquist, cross-track         0.208
  MTF at Nyquist, along-track         0.365

Radiometry
  Signal                              7840 e- in 4 pixel(s)
  SNR                                 87.1
  Full well used                      9.8%
```

</details>

Or work from Python:

```python
from leo_optics import Payload

p = Payload(altitude_km=694, focal_length_mm=12905, pixel_pitch_um=13,
            cross_track_pixels=30000, aperture_mm=650, wavelength_nm=650)
print(p.gsd_nadir_m, p.swath_km, p.q, p.mtf())
```

Set `slit_width_um` to model a slit spectrometer instead of a camera.

## How the code fits together

`python -m leo_optics` starts `leo_optics/__main__.py`, which opens the file that does the work. You never need to run files such as `spectrometer.py` yourself.

<p align="center">
  <img src="docs/images/code-map.svg" alt="Code map. The report command and Payload use payload.py, which uses the optics, spectrometer, radiometry, pointing, orbit and geometry modules. The validate command uses missions.py, which uses orbit and geometry. fov_gsd_cli.py uses geometry." width="100%">
</p>

## Checked against real satellites

`python -m leo_optics validate` calculates results for real instruments and compares them with the specifications published for each one:

| Instrument | Quantity | This model | Published spec | Difference | Source |
|---|---|--:|--:|--:|---|
| Pleiades HiRI PAN | GSD at nadir | 0.699 m | 0.7 m | −0.1 % | [eoPortal](https://www.eoportal.org/satellite-missions/pleiades) |
| Pleiades HiRI MS | GSD at nadir | 2.796 m | 2.8 m | −0.1 % | [eoPortal](https://www.eoportal.org/satellite-missions/pleiades) |
| EnMAP HSI VNIR | GSD at nadir | 30.02 m | 30 m | +0.1 % | [eoPortal](https://eoportal.org/satellite-missions/enmap) |
| EnMAP HSI | Swath | 29.87 km | 30 km | −0.4 % | [eoPortal](https://eoportal.org/satellite-missions/enmap) |
| EMIT VSWIR | IFOV | 155.0 µrad | 155 µrad | 0.0 % | [NASA JPL](https://earth.jpl.nasa.gov/emit/instrument/specifications) |
| WorldView-3 PAN | GSD, 20° off-nadir | 0.345 m | 0.34 m | +1.4 % | [eoPortal](https://www.eoportal.org/satellite-missions/worldview-3) |
| WorldView-3 MS | GSD, 20° off-nadir | 1.379 m | 1.38 m | 0.0 % | [eoPortal](https://www.eoportal.org/satellite-missions/worldview-3) |
| Sentinel-2 MSI | Swath | 286.3 km | 290 km | −1.3 % | [eoPortal](https://www.eoportal.org/satellite-missions/copernicus-sentinel-2) |
| Sentinel-2 MSI | Sun-synchronous inclination | 98.54° | 98.6° | −0.1 % | [eoPortal](https://www.eoportal.org/satellite-missions/copernicus-sentinel-2) |

The SNR model has been checked against hand calculations and limiting cases, but not yet against a flown instrument.

## Tests

```bash
python -m pytest
```

## Licence

[MIT](LICENSE) © Naif Alsalem. You may use, change and share the code if you keep the copyright notice.
