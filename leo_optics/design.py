"""Inverse relations: work backwards from a requirement to the payload size.
The forward equations start from a camera and give its performance, such as GSD.
These start from the performance you need and give the focal length or aperture.
All lengths are in metres. Results are first-order estimates.
"""

def focal_length_for_gsd(altitude, pixel_pitch, gsd):
    """Focal length that gives ``GSD`` at nadir."""
    return altitude * pixel_pitch / gsd

def aperture_for_q(wavelength, focal_length, pixel_pitch, q):
    """Aperture diameter that gives sampling ratio ``q``."""
    return wavelength * focal_length / (q * pixel_pitch)

def aperture_for_resolution(wavelength, distance, ground_resolution):
    """Smallest unobscured aperture meeting a Rayleigh ground resolution (i will expand on this in the theory document)."""
    return 1.22 * wavelength * distance / ground_resolution
