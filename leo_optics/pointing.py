"""If my satellite points slightly off, do I still get the whole target?

No satellite points perfectly, and from orbit a tiny angle becomes a large
distance on the ground. Here I work out:
- how far the image centre moves on the ground for a given pointing error
- how much error I can accept before the target starts to leave the view
- the chance of getting the whole target in view
- how wide the field of view must be to allow for a given error

I keep it simple. I only look at the across-track direction (left and right of
the satellite's path), with the camera aimed straight down at the centre of the
target. I assume the errors are random and follow a normal distribution centred
on zero, so there is no constant offset to one side.

Distances are in metres and angles are in radians. In capture_probability(),
sigma is the 1-sigma error, so I divide a 3-sigma value by 3 first.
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
