"""A pushbroom payload described in everyday engineering units."""
import json
import math
from dataclasses import dataclass, fields
from typing import Optional

from . import geometry, optics, orbit, radiometry


@dataclass
class Payload:
    """Pushbroom imager on a circular orbit.

    The first four fields are enough for geometry. Add ``aperture_mm`` and
    ``wavelength_nm`` for optics, and the radiometric fields for SNR.
    """
    altitude_km: float
    focal_length_mm: float
    pixel_pitch_um: float
    cross_track_pixels: int
    name: str = "payload"
    off_nadir_deg: float = 0.0

    aperture_mm: Optional[float] = None
    obscuration: float = 0.0            # central obscuration, diameter ratio
    wavelength_nm: Optional[float] = None
    jitter_rms_pixels: float = 0.0
    other_mtf: float = 1.0              # aberrations, alignment, etc. at Nyquist

    bandwidth_nm: Optional[float] = None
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
                     "bandwidth_nm", "full_well_e", "adc_bits"):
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
        if self.tdi_stages < 1:
            raise ValueError("tdi_stages must be at least 1")
        for name in ("radiance", "jitter_rms_pixels", "read_noise_e",
                     "dark_current_e_s"):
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

    # Geometry
    @property
    def fov_deg(self):
        width = self._pitch * self.cross_track_pixels
        return math.degrees(geometry.field_of_view(width, self._focal))

    @property
    def ifov_urad(self):
        return geometry.ifov(self._pitch, self._focal) * 1e6

    @property
    def gsd_nadir_m(self):
        return geometry.gsd_nadir(self._altitude, self._pitch, self._focal)

    @property
    def gsd_m(self):
        """(cross-track, along-track) GSD at the pointing angle, m."""
        return geometry.gsd_off_nadir(
            self._altitude, self.ifov_urad * 1e-6, self._off_nadir)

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
        """Integration time of one TDI stage."""
        return self.line_time_s * self.integration_fraction

    # Optics
    @property
    def f_number(self):
        self._require("aperture_mm")
        return optics.f_number(self.focal_length_mm, self.aperture_mm)

    @property
    def q(self):
        self._require("wavelength_nm", "aperture_mm")
        return optics.sampling_ratio(self.wavelength_nm * 1e-9, self.f_number,
                                     self._pitch)

    def mtf(self, relative_frequency=1.0, along_track=True):
        """System MTF at a multiple of the Nyquist frequency.

        Includes diffraction, pixel, jitter and, along track, the smear from
        integrating while the image moves. ``other_mtf`` is quoted at Nyquist
        and scaled as a Gaussian to other frequencies.
        """
        self._require("wavelength_nm", "aperture_mm")
        freq = relative_frequency * optics.nyquist_frequency(self._pitch)
        value = (optics.mtf_diffraction(freq, self.wavelength_nm * 1e-9,
                                        self.f_number, self.obscuration)
                 * optics.mtf_detector(freq, self._pitch)
                 * optics.mtf_jitter(freq, self.jitter_rms_pixels * self._pitch)
                 * self.other_mtf ** (relative_frequency ** 2))
        if along_track:
            value *= optics.mtf_smear(
                freq, self.integration_fraction * self._pitch)
        return value

    # Radiometry
    _SNR_FIELDS = ("aperture_mm", "wavelength_nm", "bandwidth_nm", "radiance",
                   "transmission", "quantum_efficiency")

    @property
    def signal_e(self):
        """Signal electrons after all TDI stages."""
        self._require(*self._SNR_FIELDS)
        return self.tdi_stages * radiometry.signal_electrons(
            self.radiance * 1e6, self.wavelength_nm * 1e-9,
            self.bandwidth_nm * 1e-9, self.aperture_mm * 1e-3,
            self.ifov_urad * 1e-6, self.integration_time_s, self.transmission,
            self.quantum_efficiency, self.obscuration)

    @property
    def snr(self):
        signal = self.signal_e
        dark = (self.dark_current_e_s * self.integration_time_s
                * self.tdi_stages)
        reads = self.tdi_stages if self.tdi_reads_each_stage else 1
        quantisation = 0.0
        if self.full_well_e and self.adc_bits:
            quantisation = radiometry.quantisation_noise(
                self.full_well_e, self.adc_bits) * math.sqrt(reads)
        noise = radiometry.noise_electrons(
            signal, dark, self.read_noise_e * math.sqrt(reads), quantisation)
        return signal / noise if noise else 0.0

    @property
    def well_fill(self):
        """Fraction of full well used by signal and dark charge.

        For digital TDI each stage is read out, so one stage is compared with
        the well; for charge-domain TDI the whole sum is.
        """
        self._require("full_well_e", *self._SNR_FIELDS)
        charge = (self.signal_e + self.dark_current_e_s
                  * self.integration_time_s * self.tdi_stages)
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
            ("Orbit", "Ground speed", f"{orbit.ground_speed(alt) / 1e3:.3f} km/s"),
            ("Orbit", "Sun-synchronous inclination",
             f"{math.degrees(orbit.sun_synchronous_inclination(alt)):.2f} deg"),
            ("Geometry", "Field of view", f"{self.fov_deg:.3f} deg"),
            ("Geometry", "Pixel IFOV", f"{self.ifov_urad:.3f} urad"),
            ("Geometry", "GSD at nadir", f"{self.gsd_nadir_m:.3f} m"),
        ]
        if self.off_nadir_deg:
            rows.append(("Geometry", f"GSD at {self.off_nadir_deg:g} deg off-nadir",
                         f"{cross:.3f} m cross-track, {along:.3f} m along-track"))
        rows += [
            ("Geometry", "Swath", f"{self.swath_km:.2f} km"),
            ("Geometry", "Line time", f"{self.line_time_s * 1e3:.4f} ms"),
        ]
        if not self.off_nadir_deg:
            days = orbit.coverage_days(alt, self.swath_km * 1e3)
            rows.append(("Geometry", "Equator coverage, no overlap",
                         f"{days:.1f} days"))
        if not self._missing("aperture_mm", "wavelength_nm"):
            rayleigh = optics.rayleigh_ground_resolution(
                self.wavelength_nm * 1e-9, self.aperture_mm * 1e-3, alt)
            rows += [
                ("Optics", "f-number", f"f/{self.f_number:.2f}"),
                ("Optics", "Rayleigh resolution at nadir", f"{rayleigh:.3f} m"),
                ("Optics", "Sampling ratio Q", f"{self.q:.3f}"),
                ("Optics", "MTF at Nyquist, cross-track",
                 f"{self.mtf(along_track=False):.3f}"),
                ("Optics", "MTF at Nyquist, along-track", f"{self.mtf():.3f}"),
            ]
        if not self._missing(*self._SNR_FIELDS):
            rows += [("Radiometry", "Signal", f"{self.signal_e:.0f} e-"),
                     ("Radiometry", "SNR", f"{self.snr:.1f}")]
            if self.full_well_e:
                note = "  SATURATED" if self.well_fill > 1 else ""
                rows.append(("Radiometry", "Full well used",
                             f"{self.well_fill:.1%}{note}"))
        return rows
