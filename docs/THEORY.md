# Theory guide

The equations behind `leo_optics`, what each one assumes, and where it stops being valid. The module named in each heading contains the code.

## Symbols

| Symbol | Meaning |
|---|---|
| $h$, $R$ | altitude, Earth radius |
| $f$, $D$, $N=f/D$ | focal length, aperture diameter, f-number |
| $p$, $n$ | pixel pitch, number of cross-track pixels |
| $\eta$, $i$ | off-nadir angle at the satellite, incidence angle at the ground |
| $\lambda$, $\Delta\lambda$ | centre wavelength, bandwidth |
| $\varepsilon$ | central obscuration as a diameter ratio |

## 1. Orbit (`orbit.py`)

For a circular orbit of radius $a = R_{eq} + h$:

$$T = 2\pi\sqrt{\frac{a^3}{\mu}}, \qquad v_g = \frac{2\pi R}{T}$$

$v_g$ is the speed of the sub-satellite point. Use it for line time and exposure, not the orbital speed $\sqrt{\mu/a}$, which is about 5 to 19 % higher between 300 and 1200 km. Using the orbital speed gives a line time that is too short.

Both speeds ignore Earth rotation, which changes the relative ground speed by up to about 0.5 km/s eastward or westward and tilts the scan direction slightly.

A sun-synchronous orbit uses Earth's oblateness ($J_2$) to turn the orbit plane once a year:

$$\cos i_{orb} = -\frac{2\,\dot\Omega\, a^{7/2}}{3 J_2 R_{eq}^2 \sqrt{\mu}}$$

The coverage estimate divides the equatorial spacing between consecutive tracks, $2\pi R_{eq}T/86400$, by the swath. It assumes one daylight pass direction and no overlap, so real repeat cycles are normally longer.

## 2. Viewing geometry (`geometry.py`)

$$\text{FOV} = 2\arctan\frac{np}{2f}, \qquad \text{IFOV} = \frac{p}{f}, \qquad \text{GSD}_{nadir} = \frac{hp}{f}$$

> **GSD is not swath.** $h\tan(\text{FOV}/2)$ is half the swath. An early version of this repository reported it as GSD, which overstated the pixel size by a factor of $n/2$.

On a spherical Earth, a line of sight at off-nadir angle $\eta$ gives:

$$\sin i = \frac{R+h}{R}\sin\eta, \qquad d = (R+h)\cos\eta - R\cos i$$

$$\text{GSD}_{along} = d\cdot\text{IFOV}, \qquad \text{GSD}_{cross} = \frac{d\cdot\text{IFOV}}{\cos i}$$

The ground distance from nadir is $R(i-\eta)$, and the swath is the difference between its values at the two edges of the field. This assumes a tilt across track (roll). For a pitch tilt, swap the two GSD directions. Terrain height and the Earth ellipsoid are ignored.

## 3. Optics (`optics.py`)

| Quantity | Equation |
|---|---|
| Airy disc diameter | $2.44\,\lambda N$ |
| Rayleigh ground resolution | $1.22\,\lambda d / D$ |
| Optical cutoff frequency | $1/(\lambda N)$ |
| Nyquist frequency | $1/(2p)$ |
| Sampling ratio | $Q = \lambda N/p$ |

$Q = 2$ places the optical cutoff exactly at Nyquist. Below 2 the image is undersampled and can alias; above 2 the optics limit the detail. Many Earth imagers accept $Q$ near or below 1 because it gives more light per pixel.

The system MTF is the product of independent terms:

$$\text{MTF} = \text{MTF}_{diff}\cdot|\text{sinc}(up)|\cdot|\text{sinc}(us)|\cdot e^{-2(\pi\sigma u)^2}\cdot\text{MTF}_{other}$$

- **Diffraction** is the normalised autocorrelation of the annular pupil. Without obscuration it is $\frac{2}{\pi}(\arccos\nu - \nu\sqrt{1-\nu^2})$ with $\nu = u\lambda N$.
- **Pixel** assumes a square, fully sensitive pixel. At Nyquist it equals $2/\pi \approx 0.64$.
- **Smear** $s$ is the image motion during one line's integration.
- **Jitter** $\sigma$ is the RMS line-of-sight motion in the focal plane. It assumes jitter is fast compared with the integration time.
- **Other** collects aberrations, alignment, focus and charge diffusion. You supply it at Nyquist.

The atmosphere is not included. For a slit spectrometer, the across-track and along-track terms use different sample sizes, so Nyquist differs between the axes.

## 4. Slit imaging spectrometers (`spectrometer.py`)

The telescope images the ground onto a slit of width $w$. The spectrometer re-images the slit onto the detector with magnification $m$ and spreads wavelength across the slit width.

| Quantity | Equation |
|---|---|
| Along-track IFOV | $w/f$ |
| Across-track IFOV of one pixel | $p/(m f)$ |
| Slit image width in pixels | $w m/p$ |
| Spectral resolution (FWHM) | $\delta\lambda\cdot\max(w m/p,\ b_\lambda)$ |
| Number of bands | $\lfloor(\lambda_{max}-\lambda_{min})/(b_\lambda\,\delta\lambda)\rfloor$ |

$\delta\lambda$ is the spectral sampling per pixel and $b_\lambda$ the number of spectral pixels summed per band. Three consequences are easy to miss:

- The magnification changes the across-track GSD and the slit image width, but not the along-track GSD.
- Summing fewer pixels than the slit image covers does not sharpen the spectrum. It only gives overlapping, correlated bands.
- The slit usually makes the ground sample longer along track than across track.

The resolution formula treats the slit image and the bin as rectangles and ignores aberrations and diffraction. Smile, keystone and stray light are not modelled.

## 5. Radiometry (`radiometry.py`)

The signal in electrons for one integration of time $t$ is:

$$S = L_\lambda\,\Delta\lambda\;\frac{\pi D^2(1-\varepsilon^2)}{4}\,\Omega\;\tau\, t\,\eta_q\,\frac{\lambda}{hc}$$

$\Omega$ is the product of the two IFOVs: $(p/f)^2$ for a square pixel, or $wp/(m f^2)$ for one pixel behind a slit. $L_\lambda$ is the spectral radiance at the aperture, $\tau$ the optical transmission, $\eta_q$ the quantum efficiency, and in this equation only, $h$ is Planck's constant.

With $M$ TDI stages and $B$ binned pixels, where $S$ is the signal per stage in the whole bin:

$$\text{SNR} = \frac{MS}{\sqrt{MS + M B\,I_d t + r B\,(\sigma_{read}^2 + \sigma_{q}^2)}}$$

$r = 1$ for charge-domain TDI, which is read once, and $r = M$ for digital TDI, which is read at every stage. Quantisation noise is $\sigma_q = \text{full well}/(2^{bits}\sqrt{12})$.

Each extra pixel read adds read noise, so spreading a signal over more pixels costs SNR when the signal is faint and very little when shot noise dominates. Binning is assumed to happen after readout.

Full well caps the SNR of a single pixel at $\sqrt{\text{fill}\times\text{full well}}$. SNR follows the square root of the charge, so filling the well to 80 % gives 89 % of the maximum SNR, not 80 %. Summing $B$ such pixels raises the cap by $\sqrt{B}$.

If you know reflectance instead of radiance, use $L = \rho E_0\cos\theta_s/(\pi d_s^2)$, where $\rho$ is top-of-atmosphere reflectance and $d_s$ the Sun distance in au.

The model covers reflected sunlight, roughly 0.4 to 2.5 µm. It leaves out thermal background, stray light, fixed-pattern noise and calibration error.

## 6. Pointing margin (`pointing.py`)

A target of width $W$ stays fully in view while the pointing error is smaller than the margin:

$$m_\theta = \frac{\text{FOV}}{2} - \arctan\frac{W}{2h}, \qquad P = \text{erf}\left(\frac{m_\theta}{\sqrt{2}\,\sigma}\right)$$

To hold the target for any error up to $\theta_e$, the field of view must be $2\left(\arctan\frac{W}{2h} + \theta_e\right)$. Data sheets often quote a 3σ error, so divide by 3 to get $\sigma$.

This covers one axis, across track, at nadir. It assumes a zero-mean normal error. A fixed bias, such as a mounting misalignment, must be taken off the margin first.

## 7. How far the results have been checked

| Part | Check |
|---|---|
| GSD, IFOV, swath, off-nadir GSD, sun-synchronous inclination | Within 2 % of published figures for Pleiades, EnMAP, EMIT, WorldView-3 and Sentinel-2 (`python -m leo_optics validate`) |
| Diffraction MTF | Matches the closed form, and a numerical pupil autocorrelation for the obscured case |
| System MTF | Only a one-sided check: the ideal model gives 0.16 for Pleiades PAN and the published value is 0.07. The model leaves out obscuration and aberrations there, so it should be higher |
| Slit spectrometer | Reduces exactly to the square-pixel model when the slit is one pixel wide |
| Pointing | Matches a random simulation of 200,000 passes |
| SNR | Checked against hand calculation and limiting cases. **Not yet checked against a flown instrument**, because the published sources used here do not give a complete set of inputs |

## Further reading

- J. R. Wertz and W. J. Larson (eds.), *Space Mission Analysis and Design*: orbit and viewing geometry.
- R. D. Fiete, *Modeling the Imaging Chain of Digital Cameras*, SPIE Press: Q, MTF and SNR.
- J. W. Goodman, *Introduction to Fourier Optics*: diffraction and the optical transfer function.

Mission figures and their source links are in [`leo_optics/data/missions.json`](../leo_optics/data/missions.json).
