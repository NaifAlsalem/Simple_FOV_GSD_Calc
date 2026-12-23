"""Inverse relations: size the payload from a requirement."""


def focal_length_for_gsd(altitude, pixel_pitch, gsd):
    """Focal length that gives ``gsd`` at nadir."""
    return altitude * pixel_pitch / gsd


def aperture_for_q(wavelength, focal_length, pixel_pitch, q):
    """Aperture diameter that gives sampling ratio ``q``."""
    return wavelength * focal_length / (q * pixel_pitch)


def aperture_for_resolution(wavelength, distance, ground_resolution):
    """Smallest unobscured aperture meeting a Rayleigh ground resolution."""
    return 1.22 * wavelength * distance / ground_resolution
