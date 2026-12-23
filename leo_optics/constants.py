"""Physical constants in SI units."""
import math

MU_EARTH = 3.986004418e14        # gravitational parameter, m^3/s^2
R_EARTH_EQUATOR = 6378137.0      # WGS 84 equatorial radius, m
R_EARTH_MEAN = 6371000.0         # mean radius, used for viewing geometry, m
J2 = 1.08262668e-3               # Earth oblateness coefficient
SOLAR_DAY = 86400.0              # s
TROPICAL_YEAR = 365.2422 * SOLAR_DAY
SUN_SYNC_RATE = 2 * math.pi / TROPICAL_YEAR   # required node drift, rad/s

PLANCK = 6.62607015e-34          # J s
LIGHT_SPEED = 299792458.0        # m/s
