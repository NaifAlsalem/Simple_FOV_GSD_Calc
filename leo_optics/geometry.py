"""Viewing geometry: field of view, swath, slant range and GSD.
"Off-nadir angle" is measured at the satellite. "Incidence angle" is measured
at the ground from the local vertical. They differ because Earth is curved.
"""
import math
from .constants import R_EARTH_MEAN

def field_of_view(detector_width, focal_length):
    """Full field of view, rad. Both lengths in the same unit (read about how to convert from rad to deg and from deg to rad)."""
    return 2 * math.atan(detector_width / (2 * focal_length))

def ifov(pixel_pitch, focal_length):
    """Instantaneous field of view of one pixel, rad (small angle)."""
    return pixel_pitch / focal_length

def gsd_nadir(altitude, pixel_pitch, focal_length):
    """Ground sampling distance at nadir: altitude * pitch / focal length."""
    return altitude * pixel_pitch / focal_length

def swath_flat(altitude, fov):
    """Nadir swath on a flat Earth. Good for aircraft and narrow fields."""
    return 2 * altitude * math.tan(fov / 2)

def horizon_angle(altitude, radius=R_EARTH_MEAN):
    """Off-nadir angle of the horizon, rad."""
    return math.asin(radius / (radius + altitude))

def incidence_angle(altitude, off_nadir, radius=R_EARTH_MEAN):
    """Incidence angle at the ground, rad, on a spherical Earth."""
    if abs(off_nadir) >= horizon_angle(altitude, radius):
        raise ValueError("line of sight does not reach the ground")
    return math.asin((radius + altitude) / radius * math.sin(off_nadir))

def slant_range(altitude, off_nadir, radius=R_EARTH_MEAN):
    """Distance from satellite to ground along the line of sight, m."""
    incidence = incidence_angle(altitude, off_nadir, radius)
    return ((radius + altitude) * math.cos(off_nadir)
            - radius * math.cos(incidence))

def ground_distance(altitude, off_nadir, radius=R_EARTH_MEAN):
    """Arc length from the sub-satellite point to the viewed point, m.
    Signed like the off-nadir angle."""
    return radius * (incidence_angle(altitude, off_nadir, radius) - off_nadir)


def swath(altitude, fov, off_nadir=0.0, radius=R_EARTH_MEAN):
    """Swath on a spherical Earth, m, for a sensor rolled by ``off_nadir``."""
    return (ground_distance(altitude, off_nadir + fov / 2, radius)
            - ground_distance(altitude, off_nadir - fov / 2, radius))

def gsd_off_nadir(altitude, pixel_ifov, off_nadir, radius=R_EARTH_MEAN):
    """GSD for a line of sight tilted across track.

    Returns ``(cross_track, along_track)`` in m. The cross-track pixel is
    stretched by 1/cos(incidence); the along-track one grows with range only.
    """
    base = slant_range(altitude, off_nadir, radius) * pixel_ifov
    return base / math.cos(incidence_angle(altitude, off_nadir, radius)), base
