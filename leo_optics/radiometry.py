"""Photon budget and signal-to-noise ratio for reflected sunlight.

Valid where thermal emission from the scene and the instrument can be
neglected, roughly 0.4 to 2.5 um.
"""
import math

from .constants import LIGHT_SPEED, PLANCK


def toa_radiance(reflectance, solar_irradiance, sun_zenith, sun_distance_au=1.0):
    """Radiance of a Lambertian scene from its top-of-atmosphere reflectance.

    ``solar_irradiance`` is the exo-atmospheric band irradiance at 1 au. The
    result has the same unit per steradian. ``sun_zenith`` in rad.
    """
    return (reflectance * solar_irradiance * math.cos(sun_zenith)
            / (math.pi * sun_distance_au ** 2))


def signal_electrons(radiance, wavelength, bandwidth, aperture, solid_angle,
                     integration_time, transmission, quantum_efficiency,
                     obscuration=0.0):
    """Electrons collected in one integration.

    ``solid_angle`` is the footprint seen from the aperture, sr: the product of
    the across-track and along-track IFOV.

    ``radiance`` is spectral radiance in W m^-2 sr^-1 per metre of wavelength
    (multiply W m^-2 sr^-1 um^-1 by 1e6). The band is treated as a rectangle.
    """
    collecting_area = math.pi / 4 * aperture ** 2 * (1 - obscuration ** 2)
    energy = (radiance * bandwidth * collecting_area * solid_angle
              * transmission * integration_time)
    return energy * quantum_efficiency * wavelength / (PLANCK * LIGHT_SPEED)


def quantisation_noise(full_well, bits):
    """RMS quantisation noise, electrons, when full well maps to full scale."""
    return full_well / 2 ** bits / math.sqrt(12)


def noise_electrons(signal, dark=0.0, read_noise=0.0, quantisation=0.0,
                    reads=1):
    """Total RMS noise in electrons.

    ``signal`` and ``dark`` are totals over everything that is summed. Read and
    quantisation noise are per read, and ``reads`` counts every pixel read that
    goes into the sum, whether from binning or from digital TDI.
    """
    return math.sqrt(signal + dark
                     + reads * (read_noise ** 2 + quantisation ** 2))


def shot_limited_snr(full_well, fill=1.0, pixels=1):
    """Highest SNR reachable when ``pixels`` pixels, each filled to ``fill`` of
    the full well, are summed. It grows with the square root of the charge."""
    return math.sqrt(full_well * fill * pixels)
