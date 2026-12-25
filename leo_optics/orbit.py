"""What does the orbit mean for the camera?

Once I choose an altitude, the orbit fixes a lot for me. Here I work out how fast
the satellite moves, how long one orbit takes and how fast the point below it
moves over the ground. That ground speed matters most for the camera, because it
sets how little time I have to capture each line of the image.

I also work out:
- the inclination for a sun-synchronous orbit, which passes over each place at
  about the same local solar time, so the lighting is similar on each visit
- the longest time the satellite can spend in the Earth's shadow, as a fraction
  of the orbit
- how far apart the ground tracks are at the equator, and roughly how many days
  it takes to cover it with a given swath

I assume a circular orbit to keep the equations simple, so these are first
estimates and not a replacement for an orbit simulation!!. Altitude and swath are
in metres, times are in seconds unless the name says days, and angles are in
radians.
"""
import math
from .constants import (J2, MU_EARTH, R_EARTH_EQUATOR, R_EARTH_MEAN,
                        SOLAR_DAY, SUN_SYNC_RATE)

def _semi_major_axis(altitude):
    if altitude <= 0:
        raise ValueError("altitude must be positive")
    return R_EARTH_EQUATOR + altitude

def orbital_velocity(altitude):
    """Inertial speed on a circular orbit, m/s."""
    return math.sqrt(MU_EARTH / _semi_major_axis(altitude))

def orbital_period(altitude):
    """Two-body period of a circular orbit, s."""
    return 2 * math.pi * math.sqrt(_semi_major_axis(altitude) ** 3 / MU_EARTH)

def ground_speed(altitude):
    """Speed of the sub-satellite point, m/s, ignoring Earth rotation.
    Use this, not the orbital velocity, for line time and exposure. Between
    300 and 1200km the orbital velocity is about 5 to 19% higher.
    """
    return 2 * math.pi * R_EARTH_MEAN / orbital_period(altitude)

def sun_synchronous_inclination(altitude):
    """Inclination, rad, at which J2 makes the orbit plane follow the Sun."""
    a = _semi_major_axis(altitude)
    cos_i = (-2 * SUN_SYNC_RATE * a ** 3.5
             / (3 * J2 * R_EARTH_EQUATOR ** 2 * math.sqrt(MU_EARTH)))
    if cos_i < -1:
        raise ValueError("no sun-synchronous circular orbit at this altitude")
    return math.acos(cos_i)

def max_eclipse_fraction(altitude):
    """Longest possible eclipse as a fraction of the orbit (Sun in the orbit
    plane, cylindrical shadow)."""
    return math.asin(R_EARTH_EQUATOR / _semi_major_axis(altitude)) / math.pi

def equator_track_spacing(altitude):
    """Distance along the equator between consecutive ground tracks of a
    sun-synchronous orbit, m."""
    return (2 * math.pi * R_EARTH_EQUATOR
            * orbital_period(altitude) / SOLAR_DAY)

def coverage_days(altitude, swath):
    """Approximate days to image the whole equator once, using one pass
    direction (daylight), nadir pointing and no overlap between swaths.
    Real repeat cycles are normally longer because swaths overlap and the
    ground-track pattern is quantised. The small gain from tracks crossing
    the equator at an angle is ignored.
    """
    if swath <= 0:
        raise ValueError("swath must be positive")
    return equator_track_spacing(altitude) / swath
