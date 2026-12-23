"""Slit imaging spectrometer relations.

The telescope images the ground onto a slit. A spectrometer re-images the slit
onto the detector with magnification ``m``, spreading wavelength across the
slit width. The slit width sets the along-track footprint, and the detector
pixel, seen through the magnification, sets the across-track footprint.
"""


def ifov_along_track(slit_width, focal_length):
    """Along-track IFOV, rad. Independent of the spectrometer magnification."""
    return slit_width / focal_length


def ifov_across_track(pixel_pitch, focal_length, magnification=1.0):
    """Across-track IFOV of one detector pixel, rad."""
    return pixel_pitch / (magnification * focal_length)


def slit_image_pixels(slit_width, pixel_pitch, magnification=1.0):
    """Width of the monochromatic slit image, in detector pixels."""
    return slit_width * magnification / pixel_pitch


def spectral_resolution(spectral_sampling, slit_pixels, spectral_bin=1):
    """Full width at half maximum of one band, same unit as the sampling.

    The slit image and the bin are treated as rectangles. Their convolution is
    a trapezoid whose FWHM is the wider of the two. Aberrations and
    diffraction are ignored.
    """
    return spectral_sampling * max(slit_pixels, spectral_bin)


def band_count(shortest, longest, spectral_sampling, spectral_bin=1):
    """Number of complete, non-overlapping bands in a wavelength range."""
    # The small term stops rounding error from dropping an exact last band.
    return int((longest - shortest) / (spectral_sampling * spectral_bin) + 1e-9)
