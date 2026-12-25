"""What can my camera do from orbit?

This is where I bring everything together. I describe a payload once, and the
Payload class runs it through the equations for orbit, geometry, pointing, optics,
spectrometer and radiometry.

I model a pushbroom imager, which builds the image line by line as the satellite
moves forward. I enter the values in the units found on datasheets, such as km,
mm, um and nm, and the class converts them to SI units for me.

I only need four values to start: altitude, focal length, pixel pitch and number
of cross-track pixels. They give me the GSD, field of view, swath and line time.
When I know more, I can add it:
- aperture and wavelength, for sharpness (Q and MTF)
- light level, bandwidth, transmission and detector values, for the
  signal-to-noise ratio (SNR) (please note that there is a dedicated SNR model that will be incorporated later
  as it is a bit complicated and needs more data like the grating & detector efficiencies 
- slit and spectral sampling, for an imaging spectrometer
- target width and pointing error, for the chance of getting the whole target
  in view

I can type the values in Python or load them from a JSON file with from_json().
report() then lists every result it has enough inputs for. If the inputs don't
make sense, such as a negative altitude, I get an error that says what to fix.
"""
import json
import math
from dataclasses import dataclass, fields
from typing import Optional, Sequence
from . import geometry, optics, orbit, pointing, radiometry, spectrometer

@dataclass
class Payload:
    """Pushbroom imager on a circular orbit.
    The first four fields are enough for geometry. Add ``aperture_mm`` and
    ``wavelength_nm`` for optics, and the radiometric fields for SNR.
    Set ``slit_width_um`` to model a slit imaging spectrometer. Without it the
    pixel is square on the ground.
    """
    altitude_km: float
    focal_length_mm: float
    pixel_pitch_um: float
    cross_track_pixels: int
    name: str = "payload"
    off_nadir_deg: float = 0.0

    slit_width_um: Optional[float] = None
    slit_length_mm: Optional[float] = None      # limits the field if set
    spectrometer_magnification: float = 1.0     # slit to detector
    spectral_sampling_nm: Optional[float] = None    # per detector pixel
    spectral_range_nm: Optional[Sequence[float]] = None     # [min, max]
    spectral_bin: int = 1               # detector pixels summed per band
    spatial_bin: int = 1                # across-track pixels summed

    target_width_km: Optional[float] = None
    pointing_error_3sigma_deg: Optional[float] = None

    aperture_mm: Optional[float] = None
    obscuration: float = 0.0            # central obscuration, diameter ratio
    wavelength_nm: Optional[float] = None
    jitter_rms_pixels: float = 0.0      # in across-track pixels
    other_mtf: float = 1.0              # aberrations, alignment, etc. at Nyquist

    bandwidth_nm: Optional[float] = None    # leave out if sampling is given
    radiance: Optional[float] = None    # W m^-2 sr^-1 um^-1 at the aperture
    transmission: Optional[float] = None
    quantum_efficiency: Optional[float] = None
    integration_fraction: float = 1.0   # integration time / line time
    tdi_stages: int = 1
    tdi_reads_each_stage: bool = False  # True for digital (CMOS) TDI
    read_noise_e: float = 0.0
    dark_current_e_s: float = 0.0
    full_well_e: Optional[float] = None
    adc_bits: Optional[int] = None

    def __post_init__(self):
        for name in ("altitude_km", "focal_length_mm", "pixel_pitch_um",
                     "cross_track_pixels", "aperture_mm", "wavelength_nm",
                     "bandwidth_nm", "full_well_e", "adc_bits", "slit_width_um",
                     "slit_length_mm", "spectrometer_magnification",
                     "spectral_sampling_nm", "target_width_km"):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive")
        for name in ("transmission", "quantum_efficiency",
                     "integration_fraction", "other_mtf"):
            value = getattr(self, name)
            if value is not None and not 0 < value <= 1:
                raise ValueError(f"{name} must be above 0 and at most 1")
        if not 0 <= self.obscuration < 1:
            raise ValueError("obscuration must be in [0, 1)")
        for name in ("tdi_stages", "spectral_bin", "spatial_bin"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name} must be at least 1")
        if self.slit_width_um is None:
            if self.slit_length_mm or self.spectrometer_magnification != 1:
                raise ValueError("slit_length_mm and spectrometer_magnification"
                                 " need slit_width_um")
        elif self.tdi_stages > 1:
            raise ValueError("TDI cannot be combined with a slit spectrometer")
        if self.spectral_sampling_nm is None:
            if self.spectral_bin > 1 or self.spectral_range_nm:
                raise ValueError("spectral_bin and spectral_range_nm need "
                                 "spectral_sampling_nm")
        elif self.bandwidth_nm is not None:
            raise ValueError("give bandwidth_nm or spectral_sampling_nm, "
                             "not both")
        if self.spectral_range_nm is not None:
            low, high = self.spectral_range_nm
            if not 0 < low < high:
                raise ValueError("spectral_range_nm must be [min, max]")
        for name in ("radiance", "jitter_rms_pixels", "read_noise_e",
                     "dark_current_e_s", "pointing_error_3sigma_deg"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name} cannot be negative")

    @classmethod
    def from_json(cls, path):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        unknown = set(data) - {f.name for f in fields(cls)} - {"notes"}
        if unknown:
            raise ValueError(f"unknown fields: {', '.join(sorted(unknown))}")
        data.pop("notes", None)
        return cls(**data)

    def _missing(self, *names):
        return [n for n in names if getattr(self, n) is None]

    def _require(self, *names):
        missing = self._missing(*names)
        if missing:
            raise ValueError(f"needs {', '.join(missing)}")

    # SI views of the inputs
    @property
    def _altitude(self):
        return self.altitude_km * 1e3

    @property
    def _focal(self):
        return self.focal_length_mm * 1e-3

    @property
    def _pitch(self):
        return self.pixel_pitch_um * 1e-6

    @property
    def _off_nadir(self):
        return math.radians(self.off_nadir_deg)

    # Sample size at the telescope focal plane, across and along track
    @property
    def _sample_across(self):
        return self._pitch / self.spectrometer_magnification

    @property
    def _sample_along(self):
        if self.slit_width_um is None:
            return self._pitch
        return self.slit_width_um * 1e-6

    # Geometry
    @property
    def fov_deg(self):
        width = self._sample_across * self.cross_track_pixels
        if self.slit_length_mm:
            width = min(width, self.slit_length_mm * 1e-3)
        return math.degrees(geometry.field_of_view(width, self._focal))

    @property
    def ifov_urad(self):
        """Across-track IFOV of one pixel."""
        return geometry.ifov(self._sample_across, self._focal) * 1e6

    @property
    def ifov_along_urad(self):
        return geometry.ifov(self._sample_along, self._focal) * 1e6

    @property
    def gsd_nadir_m(self):
        """Across-track GSD of one pixel at nadir."""
        return self._altitude * self.ifov_urad * 1e-6

    @property
    def gsd_along_nadir_m(self):
        return self._altitude * self.ifov_along_urad * 1e-6

    @property
    def gsd_m(self):
        """(cross-track, along-track) GSD at the pointing angle, m, before
        any spatial binning."""
        cross, _ = geometry.gsd_off_nadir(
            self._altitude, self.ifov_urad * 1e-6, self._off_nadir)
        _, along = geometry.gsd_off_nadir(
            self._altitude, self.ifov_along_urad * 1e-6, self._off_nadir)
        return cross, along

    @property
    def swath_km(self):
        return geometry.swath(self._altitude, math.radians(self.fov_deg),
                              self._off_nadir) / 1e3

    @property
    def line_time_s(self):
        """Time for the ground track to advance one along-track GSD."""
        return self.gsd_m[1] / orbit.ground_speed(self._altitude)

    @property
    def integration_time_s(self):
        """Integration time of one frame or TDI stage."""
        return self.line_time_s * self.integration_fraction

    # Pointing (nadir only)
    @property
    def capture_probability(self):
        """Chance that the whole target width is in the field of view."""
        self._require("target_width_km", "pointing_error_3sigma_deg")
        if self.off_nadir_deg:
            raise ValueError("capture probability is only modelled at nadir")
        return pointing.capture_probability(
            self._altitude, math.radians(self.fov_deg),
            self.target_width_km * 1e3,
            math.radians(self.pointing_error_3sigma_deg) / 3)

    # Spectral
    @property
    def slit_image_pixels(self):
        self._require("slit_width_um")
        return spectrometer.slit_image_pixels(
            self.slit_width_um, self.pixel_pitch_um,
            self.spectrometer_magnification)

    @property
    def spectral_resolution_nm(self):
        self._require("slit_width_um", "spectral_sampling_nm")
        return spectrometer.spectral_resolution(
            self.spectral_sampling_nm, self.slit_image_pixels,
            self.spectral_bin)

    @property
    def band_count(self):
        self._require("spectral_range_nm")
        return spectrometer.band_count(*self.spectral_range_nm,
                                       self.spectral_sampling_nm,
                                       self.spectral_bin)

    # Optics
    @property
    def f_number(self):
        self._require("aperture_mm")
        return optics.f_number(self.focal_length_mm, self.aperture_mm)

    @property
    def q(self):
        self._require("wavelength_nm", "aperture_mm")
        return optics.sampling_ratio(self.wavelength_nm * 1e-9, self.f_number,
                                     self._sample_across)

    def mtf(self, relative_frequency=1.0, along_track=True):
        """System MTF at a multiple of the Nyquist frequency.

        Includes diffraction, pixel, jitter and, along track, the smear from
        integrating while the image moves. ``other_mtf`` is quoted at Nyquist
        and scaled as a Gaussian to other frequencies. With a slit, Nyquist
        differs between the axes because the samples do.
        """
        self._require("wavelength_nm", "aperture_mm")
        sample = self._sample_along if along_track else self._sample_across
        freq = relative_frequency * optics.nyquist_frequency(sample)
        value = (optics.mtf_diffraction(freq, self.wavelength_nm * 1e-9,
                                        self.f_number, self.obscuration)
                 * optics.mtf_detector(freq, sample)
                 * optics.mtf_jitter(
                     freq, self.jitter_rms_pixels * self._sample_across)
                 * self.other_mtf ** (relative_frequency ** 2))
        if along_track:
            value *= optics.mtf_smear(
                freq, self.integration_fraction * sample)
        return value

    # Radiometry
    _SNR_FIELDS = ("aperture_mm", "wavelength_nm", "_band_nm", "radiance",
                   "transmission", "quantum_efficiency")

    @property
    def _band_nm(self):
        """Width of the spectral interval that is summed into one band."""
        if self.spectral_sampling_nm:
            return self.spectral_sampling_nm * self.spectral_bin
        return self.bandwidth_nm

    @property
    def binned_pixels(self):
        return self.spatial_bin * self.spectral_bin

    @property
    def signal_e(self):
        """Signal electrons in one band after TDI and binning."""
        self._require(*self._SNR_FIELDS)
        return self.tdi_stages * self.spatial_bin * radiometry.signal_electrons(
            self.radiance * 1e6, self.wavelength_nm * 1e-9,
            self._band_nm * 1e-9, self.aperture_mm * 1e-3,
            self.ifov_urad * self.ifov_along_urad * 1e-12,
            self.integration_time_s, self.transmission,
            self.quantum_efficiency, self.obscuration)

    @property
    def _dark_e(self):
        return (self.dark_current_e_s * self.integration_time_s
                * self.tdi_stages * self.binned_pixels)

    @property
    def snr(self):
        signal = self.signal_e
        reads = self.binned_pixels
        if self.tdi_reads_each_stage:
            reads *= self.tdi_stages
        quantisation = 0.0
        if self.full_well_e and self.adc_bits:
            quantisation = radiometry.quantisation_noise(
                self.full_well_e, self.adc_bits)
        noise = radiometry.noise_electrons(
            signal, self._dark_e, self.read_noise_e, quantisation, reads)
        return signal / noise if noise else 0.0

    @property
    def well_fill(self):
        """Fraction of one pixel's full well used by signal and dark charge.

        Binning is assumed to happen after readout, so the summed charge is
        shared between the binned pixels. For digital TDI one stage is
        compared with the well; for charge-domain TDI the whole sum is.
        """
        self._require("full_well_e", *self._SNR_FIELDS)
        charge = (self.signal_e + self._dark_e) / self.binned_pixels
        if self.tdi_reads_each_stage:
            charge /= self.tdi_stages
        return charge / self.full_well_e

    def report(self):
        """Return the results as a list of (section, label, text) rows."""
        alt = self._altitude
        cross, along = self.gsd_m
        rows = [
            ("Orbit", "Altitude", f"{self.altitude_km:g} km"),
            ("Orbit", "Period", f"{orbit.orbital_period(alt) / 60:.2f} min"),
            ("Orbit", "Orbital speed",
             f"{orbit.orbital_velocity(alt) / 1e3:.3f} km/s"),
            ("Orbit", "Ground speed", f"{orbit.ground_speed(alt) / 1e3:.3f} km/s"),
            ("Orbit", "Sun-synchronous inclination",
             f"{math.degrees(orbit.sun_synchronous_inclination(alt)):.2f} deg"),
            ("Geometry", "Field of view", f"{self.fov_deg:.3f} deg"),
        ]
        if self.slit_width_um is None:
            rows += [
                ("Geometry", "Pixel IFOV", f"{self.ifov_urad:.3f} urad"),
                ("Geometry", "GSD at nadir", f"{self.gsd_nadir_m:.3f} m")]
        else:
            rows += [
                ("Geometry", "IFOV", f"{self.ifov_urad:.3f} urad cross-track, "
                 f"{self.ifov_along_urad:.3f} urad along-track"),
                ("Geometry", "GSD at nadir",
                 f"{self.gsd_nadir_m:.3f} m cross-track, "
                 f"{self.gsd_along_nadir_m:.3f} m along-track")]
        if self.off_nadir_deg:
            rows.append(("Geometry", f"GSD at {self.off_nadir_deg:g} deg off-nadir",
                         f"{cross:.3f} m cross-track, {along:.3f} m along-track"))
        rows += [
            ("Geometry", "Swath", f"{self.swath_km:.2f} km"),
            ("Geometry", "Line time", f"{self.line_time_s * 1e3:.4f} ms "
             f"({1 / self.line_time_s:.0f} lines/s)"),
            ("Geometry", "Motion during exposure",
             f"{self.integration_fraction * along:.3f} m"),
        ]
        if self.spatial_bin > 1:
            rows.append(("Geometry", "Binned cross-track sample",
                         f"{cross * self.spatial_bin:.3f} m"))
        if not self.off_nadir_deg:
            days = orbit.coverage_days(alt, self.swath_km * 1e3)
            rows.append(("Geometry", "Equator coverage, no overlap",
                         f"{days:.1f} days"))
        if (not self.off_nadir_deg and not self._missing(
                "target_width_km", "pointing_error_3sigma_deg")):
            error = math.radians(self.pointing_error_3sigma_deg)
            target = self.target_width_km * 1e3
            needed = pointing.fov_for_target(alt, target, error)
            rows += [
                ("Pointing", "3-sigma error on the ground",
                 f"{pointing.ground_error(alt, error) / 1e3:.2f} km"),
                ("Pointing", "Whole target in view",
                 f"{self.capture_probability:.1%} of passes"),
                ("Pointing", "Field of view for 3-sigma capture",
                 f"{math.degrees(needed):.3f} deg"),
            ]
        if self.slit_width_um and self.spectral_sampling_nm:
            rows += [
                ("Spectral", "Slit image on detector",
                 f"{self.slit_image_pixels:.2f} pixels"),
                ("Spectral", "Spectral resolution (FWHM)",
                 f"{self.spectral_resolution_nm:.2f} nm"),
            ]
        if self.spectral_range_nm:
            rows.append(("Spectral", "Bands", f"{self.band_count}"))
        if not self._missing("aperture_mm", "wavelength_nm"):
            rayleigh = optics.rayleigh_ground_resolution(
                self.wavelength_nm * 1e-9, self.aperture_mm * 1e-3, alt)
            rows += [
                ("Optics", "f-number", f"f/{self.f_number:.2f}"),
                ("Optics", "Rayleigh resolution at nadir", f"{rayleigh:.3f} m"),
                ("Optics", "Sampling ratio Q, cross-track", f"{self.q:.3f}"),
                ("Optics", "MTF at Nyquist, cross-track",
                 f"{self.mtf(along_track=False):.3f}"),
                ("Optics", "MTF at Nyquist, along-track", f"{self.mtf():.3f}"),
            ]
        if not self._missing(*self._SNR_FIELDS):
            rows += [("Radiometry", "Signal", f"{self.signal_e:.0f} e- in "
                      f"{self.binned_pixels} pixel(s)"),
                     ("Radiometry", "SNR", f"{self.snr:.1f}")]
            if self.full_well_e:
                note = "  SATURATED" if self.well_fill > 1 else ""
                rows.append(("Radiometry", "Full well used",
                             f"{self.well_fill:.1%}{note}"))
        return rows
