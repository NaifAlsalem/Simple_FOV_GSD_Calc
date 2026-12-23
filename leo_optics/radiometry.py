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


def signal_electrons(radiance, wavelength, bandwidth, aperture, pixel_ifov,
                     integration_time, transmission, quantum_efficiency,
                     obscuration=0.0):
    """Electrons collected by one pixel.

    ``radiance`` is spectral radiance in W m^-2 sr^-1 per metre of wavelength
    (multiply W m^-2 sr^-1 um^-1 by 1e6). The band is treated as a rectangle.
    """
    collecting_area = math.pi / 4 * aperture ** 2 * (1 - obscuration ** 2)
    energy = (radiance * bandwidth * collecting_area * pixel_ifov ** 2
              * transmission * integration_time)
    return energy * quantum_efficiency * wavelength / (PLANCK * LIGHT_SPEED)


def quantisation_noise(full_well, bits):
    """RMS quantisation noise, electrons, when full well maps to full scale."""
    return full_well / 2 ** bits / math.sqrt(12)


def noise_electrons(signal, dark=0.0, read_noise=0.0, quantisation=0.0):
    """Total RMS noise: shot noise of signal and dark charge, read noise and
    quantisation noise added in quadrature. All in electrons."""
    return math.sqrt(signal + dark + read_noise ** 2 + quantisation ** 2)
