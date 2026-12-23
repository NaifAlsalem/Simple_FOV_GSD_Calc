import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from leo_optics import (Payload, design, geometry, optics, orbit, pointing,
                        radiometry, spectrometer)
from leo_optics.missions import compare

ROOT = Path(__file__).parents[1]


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=ROOT,
                          capture_output=True, text=True)


# Geometry

def test_gsd_is_one_pixel_not_half_the_swath():
    # The original example: 36 mm sensor, 50 mm lens, 500 km, 4000 pixels.
    gsd = geometry.gsd_nadir(500e3, 0.036 / 4000, 0.050)
    assert gsd == pytest.approx(90)
    fov = geometry.field_of_view(36, 50)
    assert gsd * 4000 == pytest.approx(geometry.swath_flat(500e3, fov))


def test_spherical_geometry_reduces_to_flat_earth():
    fov, tilt = math.radians(2), math.radians(30)
    big = 1e12
    assert geometry.swath(500e3, fov, radius=big) == pytest.approx(
        geometry.swath_flat(500e3, fov), rel=1e-3)
    assert geometry.incidence_angle(500e3, tilt, big) == pytest.approx(tilt)
    assert geometry.slant_range(500e3, tilt, big) == pytest.approx(
        500e3 / math.cos(tilt), rel=1e-3)


def test_slant_range_satisfies_law_of_cosines():
    h, tilt, r = 600e3, math.radians(35), 6371e3
    d = geometry.slant_range(h, tilt)
    assert r ** 2 == pytest.approx(
        (r + h) ** 2 + d ** 2 - 2 * (r + h) * d * math.cos(tilt))


def test_off_nadir_gsd_matches_numerical_derivative():
    h, tilt, one_pixel = 600e3, math.radians(25), 1e-6
    cross, along = geometry.gsd_off_nadir(h, one_pixel, tilt)
    assert cross == pytest.approx(geometry.swath(h, one_pixel, tilt), rel=1e-4)
    assert along < cross


def test_line_of_sight_beyond_horizon_is_rejected():
    with pytest.raises(ValueError):
        geometry.incidence_angle(500e3, geometry.horizon_angle(500e3) + 0.01)


# Orbit

def test_geostationary_period_is_a_sidereal_day():
    assert orbit.orbital_period(35786e3) == pytest.approx(86164, rel=1e-4)


def test_no_sun_synchronous_orbit_at_high_altitude():
    with pytest.raises(ValueError):
        orbit.sun_synchronous_inclination(7000e3)


# Published missions

@pytest.mark.parametrize("row", compare(), ids=lambda r: f"{r[0]} {r[1]}")
def test_model_matches_published_missions(row):
    _, _, model, published, _ = row
    assert model == pytest.approx(published, rel=0.02)


# Optics

def test_unobscured_mtf_matches_closed_form():
    wavelength, n = 0.65e-6, 10
    for nu in (0.0, 0.1, 0.5, 0.9, 1.0, 1.2):
        expected = 0 if nu >= 1 else 2 / math.pi * (
            math.acos(nu) - nu * math.sqrt(1 - nu ** 2))
        freq = nu * optics.cutoff_frequency(wavelength, n)
        assert optics.mtf_diffraction(freq, wavelength, n) == pytest.approx(
            expected, abs=1e-12)


def test_obscured_mtf_matches_pupil_autocorrelation():
    size, eps, nu = 1500, 0.35, 0.3
    x = (np.arange(size) + 0.5) / size * 4 - 2
    xx, yy = np.meshgrid(x, x)

    def pupil(shift):
        r = np.hypot(xx - shift, yy)
        return (r <= 1) & (r >= eps)

    numerical = (pupil(nu) & pupil(-nu)).sum() / pupil(0).sum()
    freq = nu * optics.cutoff_frequency(0.65e-6, 10)
    assert optics.mtf_diffraction(freq, 0.65e-6, 10, eps) == pytest.approx(
        numerical, abs=2e-3)


def test_q_of_two_puts_cutoff_at_nyquist():
    pitch, n = 5e-6, 20
    wavelength = 2 * pitch / n
    assert optics.sampling_ratio(wavelength, n, pitch) == pytest.approx(2)
    assert optics.cutoff_frequency(wavelength, n) == pytest.approx(
        optics.nyquist_frequency(pitch))


def test_pixel_mtf_at_nyquist():
    assert optics.mtf_detector(optics.nyquist_frequency(5e-6), 5e-6) == (
        pytest.approx(2 / math.pi))


def test_pleiades_published_mtf_is_below_the_ideal_model():
    # The model omits aberrations and obscuration, so it must not be lower
    # than the published 0.07 at Nyquist.
    ideal = Payload(694, 12905, 13, 30000, aperture_mm=650, wavelength_nm=650)
    assert ideal.mtf() > 0.07


# Radiometry

def test_signal_matches_photon_count_done_by_hand():
    # Choose inputs so that 1e-15 J reaches the detector at 500 nm.
    electrons = radiometry.signal_electrons(
        radiance=1e-15 / (math.pi / 4), wavelength=500e-9, bandwidth=1,
        aperture=1, solid_angle=1, integration_time=1, transmission=1,
        quantum_efficiency=1)
    assert electrons == pytest.approx(1e-15 / 3.97289e-19, rel=1e-5)


def test_toa_radiance_of_overhead_white_scene():
    assert radiometry.toa_radiance(1, math.pi * 100, 0) == pytest.approx(100)


def example(name):
    return Payload.from_json(ROOT / "examples" / name)


def test_shot_noise_limit_and_tdi_scaling():
    p = example("illustrative_highres_pan.json")
    p.read_noise_e, p.adc_bits, p.tdi_stages = 0, None, 1
    assert p.snr == pytest.approx(math.sqrt(p.signal_e))
    single = p.snr
    p.tdi_stages = 16
    assert p.snr == pytest.approx(4 * single)


def test_reading_every_tdi_stage_costs_snr():
    p = example("illustrative_highres_pan.json")
    charge_domain = p.snr
    p.tdi_reads_each_stage = True
    assert p.snr < charge_domain


# Slit spectrometer and binning

def test_slit_sets_along_track_and_pixel_sets_across_track():
    p = example("illustrative_cubesat_hsi.json")
    assert p.gsd_nadir_m == pytest.approx(600e3 * 4.5e-6 / 0.24)
    assert p.gsd_along_nadir_m == pytest.approx(600e3 * 18e-6 / 0.24)
    along = p.gsd_along_nadir_m
    across, image = p.gsd_nadir_m, p.slit_image_pixels
    p.spectrometer_magnification = 2
    assert p.gsd_along_nadir_m == along
    assert p.gsd_nadir_m == pytest.approx(across / 2)
    assert p.slit_image_pixels == pytest.approx(2 * image)


def test_slit_as_wide_as_a_pixel_equals_the_square_pixel_model():
    p = example("illustrative_highres_pan.json")
    p.tdi_stages = 1
    square = (*p.gsd_m, p.fov_deg, p.snr, p.mtf(), p.mtf(along_track=False))
    p.slit_width_um = p.pixel_pitch_um
    assert (*p.gsd_m, p.fov_deg, p.snr, p.mtf(),
            p.mtf(along_track=False)) == pytest.approx(square)


def test_spectral_resolution_is_the_wider_of_slit_and_bin():
    assert spectrometer.spectral_resolution(2.5, 4, 1) == 10
    assert spectrometer.spectral_resolution(2.5, 4, 6) == 15


def test_band_count():
    assert spectrometer.band_count(400, 700, 5, 2) == 30
    assert spectrometer.band_count(400, 709, 5, 2) == 30
    assert spectrometer.band_count(0.4, 0.7, 0.1) == 3


def test_binned_snr_matches_formula():
    p = example("illustrative_cubesat_hsi.json")
    p.adc_bits, p.spatial_bin = None, 3
    n = 3 * p.spectral_bin
    s, t = p.signal_e, p.integration_time_s
    expected = s / math.sqrt(s + n * p.dark_current_e_s * t
                             + n * p.read_noise_e ** 2)
    assert p.snr == pytest.approx(expected)


def test_binning_leaves_the_charge_in_each_pixel_unchanged():
    p = example("illustrative_cubesat_hsi.json")
    fill, signal = p.well_fill, p.signal_e
    p.spatial_bin = 4
    assert p.well_fill == pytest.approx(fill)
    assert p.signal_e == pytest.approx(4 * signal)


def test_shot_limited_snr_follows_square_root_of_charge():
    full = radiometry.shot_limited_snr(10000)
    assert full == pytest.approx(100)
    assert radiometry.shot_limited_snr(10000, fill=0.64) == pytest.approx(80)
    assert radiometry.shot_limited_snr(10000, pixels=4) == pytest.approx(200)


# Pointing

def test_capture_probability():
    h, target, error = 600e3, 8e3, math.radians(0.6)
    fov = pointing.fov_for_target(h, target, error)
    assert pointing.capture_probability(h, fov, target, error / 3) == (
        pytest.approx(0.9973, abs=1e-4))
    assert pointing.capture_probability(h, fov / 100, target, error) == 0
    assert pointing.capture_probability(h, fov, target, 0) == 1


def test_capture_probability_matches_simulation():
    h, fov, target, sigma = 600e3, math.radians(1.2), 6e3, math.radians(0.3)
    errors = np.random.default_rng(1).normal(0, sigma, 200_000)
    half = math.atan(target / 2 / h)
    seen = (errors + half <= fov / 2) & (errors - half >= -fov / 2)
    assert pointing.capture_probability(h, fov, target, sigma) == (
        pytest.approx(seen.mean(), abs=5e-3))


# Design relations, input checks and command line

def test_design_relations_invert_the_forward_ones():
    focal = design.focal_length_for_gsd(500e3, 7e-6, 0.7)
    assert geometry.gsd_nadir(500e3, 7e-6, focal) == pytest.approx(0.7)
    d = design.aperture_for_q(650e-9, focal, 7e-6, 1.0)
    assert optics.sampling_ratio(650e-9, focal / d, 7e-6) == pytest.approx(1)
    d = design.aperture_for_resolution(650e-9, 500e3, 1.0)
    assert optics.rayleigh_ground_resolution(650e-9, d, 500e3) == (
        pytest.approx(1))


@pytest.mark.parametrize("change", [
    {"altitude_km": -1}, {"obscuration": 1}, {"transmission": 1.2},
    {"tdi_stages": 0}, {"read_noise_e": -5}, {"slit_length_mm": 5},
    {"spectral_bin": 2}, {"slit_width_um": 20, "tdi_stages": 4},
    {"bandwidth_nm": 10, "spectral_sampling_nm": 2},
    {"spectral_sampling_nm": 2, "spectral_range_nm": [900, 400]}])
def test_bad_inputs_are_rejected(change):
    good = dict(altitude_km=500, focal_length_mm=100, pixel_pitch_um=5,
                cross_track_pixels=1000)
    with pytest.raises(ValueError):
        Payload(**{**good, **change})


def test_unknown_json_field_is_rejected(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"altitude": 500}))
    with pytest.raises(ValueError, match="altitude"):
        Payload.from_json(path)
    result = run("-m", "leo_optics", "report", str(path))
    assert result.returncode == 1 and "error" in result.stderr


def test_command_lines():
    out = run("fov_gsd_cli.py", "36", "50", "500000", "--pixels", "4000").stdout
    assert "FOV: 39.60" in out and "GSD: 90 m" in out
    assert "add --pixels" in run("fov_gsd_cli.py", "36", "50", "500000").stdout
    for path in (ROOT / "examples").glob("*.json"):
        result = run("-m", "leo_optics", "report", str(path))
        assert result.returncode == 0 and "SNR" in result.stdout
    assert "Sentinel-2" in run("-m", "leo_optics", "validate").stdout
