<p align="center">
  <img src="docs/images/banner.svg" alt="LEO Optical Payload Reference: a satellite imaging a strip of the Earth" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced" alt="Python 3.9 or later">
  <img src="https://img.shields.io/badge/core-no%20dependencies-00a888" alt="The core has no dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-e76624" alt="MIT licence"></a>
</p>

First-order design equations for satellite optical payloads in low Earth orbit (LEO), with a Python implementation, tests and worked examples. Given an orbit, a telescope and a detector, it calculates ground sampling distance (GSD), swath, MTF and signal-to-noise ratio (SNR).

## Background

This repository grew out of my work on **RedEye-1, a compact shortwave infrared (SWIR) hyperspectral imager for observing atmospheric methane and carbon dioxide.** It offers general first-order design equations for LEO optical payloads.

<p align="center">
  <a href="https://doi.org/10.1364/OPTCON.494570">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/redeye-1-logo-dark.svg">
      <img src="docs/images/redeye-1-logo-light.svg" alt="RedEye-1: SWIR hyperspectral imager for methane and carbon dioxide" width="480">
    </picture>
  </a>
</p>

_Alsalem, N., Betters, C. H., Mao, Y., Cairns, I. H., & Leon-Saval, S. G. (2023). **RedEye-1: a compact SWIR hyperspectral imager for observation of atmospheric methane and carbon dioxide.** *Optics Continuum*, 2(11), 2333-2347. **https://doi.org/10.1364/OPTCON.494570**_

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

Arguments are sensor width (mm), focal length (mm) and altitude (m). GSD also requires `--pixels` or `--pitch-um`.

The notebooks and tests need extra packages: `pip install -r requirements.txt`.

| File | Contents |
|---|---|
| [interactive_designer.ipynb](interactive_designer.ipynb) | Payload design with sliders and live figures |
| [field_of_view_Calcs.ipynb](field_of_view_Calcs.ipynb) | FOV, swath and GSD for a single camera |
| [leo_payload_reference.ipynb](leo_payload_reference.ipynb) | Two complete designs with plots |
| [docs/THEORY.md](docs/THEORY.md) | Equations, assumptions and limits |

## Scope

| Topic | Outputs |
|---|---|
| Orbit | period, orbital and ground speed, sun-synchronous inclination, eclipse, coverage estimate |
| Viewing geometry | field of view (FOV), swath on a curved Earth, slant range, nadir and off-nadir GSD |
| Optics | f-number, diffraction limit, sampling ratio Q, MTF |
| Slit spectrometers | along- and across-track GSD, slit image, spectral resolution, number of bands |
| Radiometry | signal, SNR with TDI and pixel binning, full-well limit |
| Pointing | target capture probability, required field of view |
| Sizing | focal length from GSD, aperture from Q or resolution |

The models apply to pushbroom cameras and hyperspectral imagers in reflected sunlight, about 0.4 to 2.5 µm. Thermal infrared, detailed optical design and atmospheric correction are out of scope.

## Viewing geometry

<p align="center">
  <img src="docs/images/geometry.svg" alt="Left: a satellite looking straight down, showing altitude, field of view, swath and the GSD of one pixel. Right: a satellite looking to the side, showing off-nadir angle, slant range and incidence angle." width="100%">
</p>

## Example results

<p align="center">
  <img src="docs/images/results.svg" alt="Three charts: GSD grows with off-nadir angle; system MTF falls with spatial frequency; the share of passes that capture a target rises with field of view." width="100%">
</p>

The first two charts use the high-resolution camera in `examples/`, the third uses the spectrometer. Both designs are illustrative and use assumed values.

## Usage

Payloads are defined in JSON files. Copy one from [`examples/`](examples), edit the values and run:

```bash
python -m leo_optics report examples/illustrative_cubesat_hsi.json
```

<details>
<summary>Output</summary>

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

From Python:

```python
from leo_optics import Payload

p = Payload(altitude_km=694, focal_length_mm=12905, pixel_pitch_um=13,
            cross_track_pixels=30000, aperture_mm=650, wavelength_nm=650)
print(p.gsd_nadir_m, p.swath_km, p.q, p.mtf())
```

Setting `slit_width_um` switches the model from a camera to a slit spectrometer.

## Code structure

`python -m leo_optics` runs `leo_optics/__main__.py`, which calls the other modules. Files such as `spectrometer.py` are not run directly.

<p align="center">
  <img src="docs/images/code-map.svg" alt="Code map. The report command and Payload use payload.py, which uses the optics, spectrometer, radiometry, pointing, orbit and geometry modules. The validate command uses missions.py, which uses orbit and geometry. fov_gsd_cli.py uses geometry." width="100%">
</p>
<p align="center">
  <sub>Photos in the code map are from NASA. See the <a href="docs/images/PHOTO_CREDITS.md">photo credits</a>.</sub>
</p>

## Validation

`python -m leo_optics validate` compares the model with published specifications:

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

The SNR model has been checked against hand calculations and limiting cases, not against a flown instrument.

## Tests

```bash
python -m pytest
```
## History

| Date | Milestone |
|---|---|
| January 2023 | [First commit](https://github.com/NaifAlsalem/Simple_FOV_GSD_Calc/commit/f9f7c3cbb623582586a5300ff03b3c5a5a3e506b): a short notebook that calculates the FOV of a space-borne sensor |
| October 2024 | [New notebook](https://github.com/NaifAlsalem/Simple_FOV_GSD_Calc/commit/6f3ba74b3441c0ce41a21209563deba9dd2cce50), `field_of_view_Calcs.ipynb` |
| August 2025 | [Command-line calculator](https://github.com/NaifAlsalem/Simple_FOV_GSD_Calc/commit/1e40bc0ab5444cf35bb2e69118be494eeec3196a), `fov_gsd_cli.py` |
| December 2026 | Expanded into the `leo_optics` package, with tests and worked examples |


## Citation

If you use this work in your research or teaching, please cite it as:

```bibtex
@misc{alsalem_leo_payload,
  author       = {Alsalem, Naif},
  title        = {{LEO Optical Payload Reference: First-Order Design Calculations in Python}},
  year         = {2026},
  howpublished = {\url{https://github.com/NaifAlsalem/Simple_FOV_GSD_Calc}},
  note         = {Computer software}
}
```
## Licence

[MIT](LICENSE) © Naif Alsalem
