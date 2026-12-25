"""How sharp can the image be?

GSD tells me how much ground one pixel covers, but not how sharp the picture is.
Here I look at what blurs it and how much detail is left.

I start with diffraction, the blur that even a perfect lens has because light
spreads as it passes through the aperture. Then I compare that blur with the
pixel size, using the sampling ratio Q.

For the rest I use the modulation transfer function (MTF). It tells me how much
contrast is left at each level of detail: 1 means all of it, 0 means none. I work
it out separately for the optics, the pixel, the image motion (smear) and the
vibration (jitter). Multiplying them gives an estimate for the whole system.

I keep all lengths in metres. Spatial frequency, which is how fine the detail is,
is in cycles per metre on the detector (the focal plane), not on the ground.
"""
import math

def f_number(focal_length, aperture):
    return focal_length / aperture

def airy_diameter(wavelength, f_num):
    """Diameter of the first dark ring in the focal plane, m
    (unobscured circular aperture. Question: is there an obscured aperture? look at the mtf_diffraction function below )."""
    return 2.44 * wavelength * f_num

def rayleigh_ground_resolution(wavelength, aperture, distance):
    """Rayleigh two-point separation projected to the ground, m."""
    return 1.22 * wavelength * distance / aperture

def sampling_ratio(wavelength, f_num, pixel_pitch):
    """Q = wavelength * f-number / pitch.

    Q = 2 samples the diffraction cutoff at Nyquist. Q < 2 is undersampled,
    so aliasing is possible; Q > 2 oversamples the optics.
    """
    return wavelength * f_num / pixel_pitch

def nyquist_frequency(pixel_pitch):
    return 1 / (2 * pixel_pitch)

def cutoff_frequency(wavelength, f_num):
    """Highest spatial frequency an incoherent diffraction-limited system
    passes."""
    return 1 / (wavelength * f_num)

def _circle_overlap(r1, r2, d):
    """Area shared by two circles with centres ``d`` apart."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a1 = math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1))
    a2 = math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
    return (r1 * r1 * (a1 - math.sin(2 * a1) / 2)
            + r2 * r2 * (a2 - math.sin(2 * a2) / 2))


def mtf_diffraction(frequency, wavelength, f_num, obscuration=0.0):
    """Diffraction MTF of a circular aperture with a central obscuration.
    ``obscuration`` is the diameter ratio (0 to <1). The MTF is the normalised
    autocorrelation of the annular pupil, evaluated from circle overlaps.
    """
    if not 0 <= obscuration < 1:
        raise ValueError("obscuration must be in [0, 1)")
    shift = 2 * abs(frequency) / cutoff_frequency(wavelength, f_num)
    area = _circle_overlap(1, 1, shift)
    if obscuration:
        area += (_circle_overlap(obscuration, obscuration, shift)
                 - 2 * _circle_overlap(1, obscuration, shift))
    return max(0.0, area / (math.pi * (1 - obscuration ** 2)))

def _sinc(x):
    return 1.0 if x == 0 else math.sin(math.pi * x) / (math.pi * x)

def mtf_detector(frequency, pixel_pitch):
    """MTF of a square pixel with 100 % fill factor."""
    return abs(_sinc(frequency * pixel_pitch))

def mtf_smear(frequency, smear):
    """MTF of linear image motion of length ``smear`` (m, focal plane)."""
    return abs(_sinc(frequency * smear))

def mtf_jitter(frequency, jitter_rms):
    """MTF of random line-of-sight jitter, RMS in metres in the focal plane."""
    return math.exp(-2 * (math.pi * jitter_rms * frequency) ** 2)
