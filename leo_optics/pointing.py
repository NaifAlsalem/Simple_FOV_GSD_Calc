"""Does the field of view still contain the target when pointing is off?

One axis (across track), nadir pointing, normally distributed zero-mean error.
"""
import math


def ground_error(altitude, pointing_error):
    """Ground displacement at nadir caused by a pointing error, m."""
    return altitude * math.tan(pointing_error)


def pointing_margin(altitude, fov, target_width):
    """Largest pointing error, rad, that keeps a centred target of
    ``target_width`` (m) fully in view. Negative if it never fits."""
    return fov / 2 - math.atan(target_width / (2 * altitude))


def capture_probability(altitude, fov, target_width, sigma):
    """Probability that the whole target width is in view. ``sigma`` is the
    1-sigma pointing error, rad."""
    margin = pointing_margin(altitude, fov, target_width)
    if margin < 0:
        return 0.0
    if sigma == 0:
        return 1.0
    return math.erf(margin / (sigma * math.sqrt(2)))


def fov_for_target(altitude, target_width, pointing_error):
    """Full field of view, rad, that keeps the target in view for any error up
    to ``pointing_error``."""
    return 2 * (math.atan(target_width / (2 * altitude)) + pointing_error)
