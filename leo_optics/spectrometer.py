"""How finely can my camera separate colours e.g., how can i separate wavelengths with enough resolving power?

A slit imaging spectrometer looks at the ground through a narrow slit, one line
at a time. The telescope forms an image of the ground on the slit. Behind it, the
spectrometer spreads the light of that line into its wavelengths and forms an
image of the slit on the detector. So one direction on the detector is position
along the line, and the other is wavelength.

The slit width is a trade-off. A wider slit lets in more light, but it covers
more ground along the track and can blur neighbouring wavelengths together.
Across the track, the detector pixel sets the ground size, after allowing for
the magnification between the slit and the detector.

Here I work out:
- how many detector pixels the image of the slit covers
- the spectral resolution, which is the width of one band (FWHM)
- how many bands fit in a wavelength range

I ignore the blur from aberrations and diffraction, so a real instrument will
have a somewhat coarser spectral resolution than my result.

I use the same unit for the slit width and pixel pitch, and the same unit for
all wavelengths.
"""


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
