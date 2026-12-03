"""ALDRT reference implementation (NumPy, float64).

The stages and their sources are in docs/design.md. All stages are closed forms for each pixel:
no table, no iteration, no neighbourhood.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import colorimetry as cm

# Primaries of the rendering basis: fitted to the constant-hue loci of Hung and Berns (1995) and
# Ebner and Fairchild (1998) with BT.2020 inside at a ratio margin of 0.05, see
# docs/findings/hue_paths.md, 2026-12-03.
RENDER_PRIMARIES_XY = np.array([[0.7967, 0.2906], [0.0239, 1.1994], [0.1186, -0.0793]])
M_RENDER_TO_XYZ = cm.basis_matrix(RENDER_PRIMARIES_XY)
M_XYZ_TO_RENDER = np.linalg.inv(M_RENDER_TO_XYZ)

_EPS = 1e-10


def _log_plane_axes() -> tuple[np.ndarray, np.ndarray]:
    """Unit vectors of the yellow-blue axis and of the red-green axis in the log-ratio plane.

    The plane is the set of log-ratio vectors perpendicular to (1, 1, 1). The yellow-blue axis is
    the direction of 575 nm light (and of its complement near 472 nm); the red-green axis is the
    direction of 505 nm light. These are the hues that the Bezold-Bruecke shift leaves in place.
    """
    import colour

    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    white = cm.xy_to_XYZ(cm.D65_XY)

    def direction(nm: float) -> np.ndarray:
        XYZ = np.asarray(cmfs[nm], dtype=np.float64)
        mix = 0.5 * XYZ / XYZ[1] + 0.5 * white  # half way to the white: inside the basis
        L = np.log(M_XYZ_TO_RENDER @ mix)
        L = L - L.mean()
        return L / np.linalg.norm(L)

    return direction(575.0), direction(505.0)


E_YB, E_RG = _log_plane_axes()
# Dual vectors: c = (c . D_YB) E_YB + (c . D_RG) E_RG for every c in the plane.
_G = np.array([[E_YB @ E_YB, E_YB @ E_RG], [E_RG @ E_YB, E_RG @ E_RG]])
_GI = np.linalg.inv(_G)
D_YB = _GI[0, 0] * E_YB + _GI[0, 1] * E_RG
D_RG = _GI[1, 0] * E_YB + _GI[1, 1] * E_RG


@dataclass
class Params:
    # Display
    display_primaries: str = "sRGB"  # name of a colour space of colour-science
    reference_white_nits: float = 100.0  # luminance of display-relative 1.0
    peak_nits: float = 100.0  # peak luminance of the output
    # Tone
    mid_grey_in: float = 0.18
    mid_grey_out: float = 0.10  # display-relative output of mid grey
    contrast: float = 1.20  # log-log slope below the shoulder
    clip_stops: float = 6.5  # scene stops above mid grey that reach the SDR peak
    clip_stops_per_headroom_stop: float = 1.0
    # Brilliance norm: power mean of the channels in the norm basis
    norm_basis: str = "ITU-R BT.2020"
    norm_p: float = 16.0
    ratio_p: float = 8.0  # power of the smooth minimum of the dye coupling
    distance_p: float = 32.0  # power of the norm of the gamut distances
    # Purity
    purity: float = 1.15  # gain of the log ratios below the shoulder
    coupling: float = 1.0  # 1: purity follows the slope of the tone curve as in a dye layer
    bezold_bruecke: float = 0.30  # strength of the hue shift under shoulder compression
    # Reach: colours outside the rendering basis
    reach_threshold: float = 0.97
    reach_floor: float = 0.005  # lowest ratio of a channel to the largest channel after the reach
    # Display gamut
    gamut_threshold: float = 0.95
    gamut_limit: float = 1.30  # distance that goes to the gamut boundary; larger distances clip
    gamut_path: str = "log"  # "log": along the log-ratio path; "linear": straight line to grey
    gamut_iterations: int = 8
    limiter_power: float = 4.0
    extras: dict = field(default_factory=dict)

    @property
    def headroom(self) -> float:
        return self.peak_nits / self.reference_white_nits


def smooth_max(R: np.ndarray, p: float) -> np.ndarray:
    """Power mean of the channels: equals g on (g, g, g), tends to max(R) for large p."""
    m = np.max(R, axis=-1, keepdims=True)
    m = np.maximum(m, _EPS)
    return (m * np.mean((np.maximum(R, 0.0) / m) ** p, axis=-1, keepdims=True) ** (1.0 / p))[..., 0]


def smooth_min(R: np.ndarray, p: float) -> np.ndarray:
    m = np.maximum(np.min(R, axis=-1, keepdims=True), _EPS)
    return (m * np.mean((m / np.maximum(R, _EPS)) ** p, axis=-1, keepdims=True) ** (-1.0 / p))[..., 0]


def soft_limit(d: np.ndarray, threshold: float, limit: float) -> np.ndarray:
    """Identity below the threshold; above it a hyperbola with slope 1 at the threshold and the
    asymptote `limit`."""
    span = limit - threshold
    v = np.maximum(d - threshold, 0.0) / span
    return np.where(d > threshold, threshold + span * v / (1.0 + v), d)


def tone_constants(p: Params) -> tuple[float, float]:
    """(a, b) of T(N) = a u / (u + b), u = (N / mid_grey_in) ** contrast.

    Two conditions: mid grey goes to mid_grey_out, and the scene value `clip` goes to the peak.
    """
    h = p.headroom
    stops = p.clip_stops + p.clip_stops_per_headroom_stop * np.log2(h)
    u_clip = (2.0**stops) ** p.contrast
    y = p.mid_grey_out
    # a / (1 + b) = y and a u_clip / (u_clip + b) = h
    b = u_clip * (h - y) / (y * u_clip - h)
    a = y * (1.0 + b)
    if not (b > 0 and a > 0):
        raise ValueError("The tone conditions have no solution: raise clip_stops.")
    return float(a), float(b)


def tonescale(N: np.ndarray, p: Params) -> np.ndarray:
    a, b = tone_constants(p)
    u = (np.maximum(N, 0.0) / p.mid_grey_in) ** p.contrast
    return a * u / (u + b)


def render(rgb: np.ndarray, M_in_to_XYZ: np.ndarray, p: Params, stages: dict | None = None) -> np.ndarray:
    """Scene-linear RGB -> display-linear RGB of the display primaries, 1.0 = reference white,
    range [0, headroom].

    M_in_to_XYZ: matrix of the input space to XYZ with the neutral at D65 and Y = 1 for RGB 1.
    """
    a, b = tone_constants(p)
    h = p.headroom
    R = rgb @ (M_XYZ_TO_RENDER @ M_in_to_XYZ).T

    # 1. Reach: bring every colour into the rendering basis with a ratio floor.
    top = np.maximum(np.max(R, axis=-1, keepdims=True), _EPS)
    dist = (top - R) / top
    R = top * (1.0 - soft_limit(dist, p.reach_threshold, 1.0 - p.reach_floor))
    R = np.where(np.max(rgb @ (M_XYZ_TO_RENDER @ M_in_to_XYZ).T, axis=-1, keepdims=True) > 0, R, 0.0)

    # 2. Brilliance and its tone curve.
    M_norm = np.linalg.inv(cm.space_matrix_d65(p.norm_basis)) @ M_RENDER_TO_XYZ

    def brilliance(X):
        return smooth_max(X @ M_norm.T, p.norm_p)

    N = brilliance(R)
    Nsafe = np.maximum(N, _EPS)
    u = (Nsafe / p.mid_grey_in) ** p.contrast
    N_out = a * u / (u + b)
    t = u / (u + b)  # fraction of the asymptote that is used: N_out / a

    # 3. Purity: scale the log ratios by k. The dye coupling takes the slope of the logarithm of
    #    the tone curve between the smallest channel and N (a secant), divided by the contrast.
    rho = np.maximum(R, _EPS) / Nsafe[..., None]
    c = np.log(rho)
    low = smooth_min(R, p.ratio_p)
    depth = np.maximum(np.log(Nsafe / np.maximum(low, _EPS)), 1e-4)
    gd = p.contrast * depth
    secant = 1.0 - (np.log(u + b) - np.log(u * np.exp(-gd) + b)) / gd
    k = p.purity * (1.0 - p.coupling * (1.0 - secant))

    # 3b. Bezold-Bruecke: under shoulder compression the red-green part of the log ratios loses
    #     against the yellow-blue part.
    mean_c = np.mean(c, axis=-1, keepdims=True)
    cp = c - mean_c
    yb = cp @ D_YB
    rg = cp @ D_RG
    f_rg = (1.0 - t * t) ** p.bezold_bruecke
    cp2 = yb[..., None] * E_YB + (rg * f_rg)[..., None] * E_RG
    c2 = k[..., None] * cp2
    rho2 = np.exp(c2 - np.max(c2, axis=-1, keepdims=True))
    R2 = N_out[..., None] * rho2 / brilliance(rho2)[..., None]

    # 4. Display: gamut compression toward the grey of equal brilliance, then the peak limiter.
    M_disp = np.linalg.inv(cm.space_matrix_d65(p.display_primaries)) @ M_RENDER_TO_XYZ
    d = R2 @ M_disp.T
    g = np.maximum(N_out, _EPS)[..., None]
    below = np.maximum((g - d) / g, 0.0)
    D = smooth_max_positive(below, p.distance_p)
    e = p.gamut_limit - p.gamut_threshold
    asymptote = p.gamut_threshold + e * (1.0 - p.gamut_threshold) / (p.gamut_limit - 1.0)
    Dc = np.minimum(soft_limit(D, p.gamut_threshold, asymptote), 1.0)
    q = np.where(D > p.gamut_threshold, Dc / np.maximum(D, _EPS), 1.0)[..., None]
    if p.gamut_path == "linear":
        # Straight line to the grey in display-linear light (a line of constant dominant
        # wavelength).
        d = g + q * (d - g)
    else:
        # Along the log-ratio path of the rendering basis: find the purity scale s in (0, 1] that
        # gives the distance Dc. The distance grows with s, so a bracketed search converges.
        def distance(s):
            cs = s[..., None] * c2
            r = np.exp(cs - np.max(cs, axis=-1, keepdims=True))
            dd = (N_out[..., None] * r / brilliance(r)[..., None]) @ M_disp.T
            return smooth_max_positive(np.maximum((g - dd) / g, 0.0), p.distance_p), dd

        need = D > p.gamut_threshold
        lo = np.zeros_like(D)
        hi = np.ones_like(D)
        f_lo = -Dc
        f_hi = D - Dc
        s = np.ones_like(D)
        for _ in range(p.gamut_iterations):
            s = np.where(need, hi - f_hi * (hi - lo) / np.maximum(f_hi - f_lo, _EPS), 1.0)
            f, _dd = distance(s)
            f = f - Dc
            pos = f > 0
            # Illinois form of the false position: halve the value of the end that stays.
            f_lo = np.where(pos, f_lo * 0.5, f)
            lo = np.where(pos, lo, s)
            f_hi = np.where(pos, f, f_hi * 0.5)
            hi = np.where(pos, s, hi)
        _f, d = distance(s)
        q = s[..., None]
    # Peak limiter: the largest channel of a saturated colour is above its brilliance by the
    # factor kappa. Near the peak the colour gives that factor back; a neutral has kappa = 1.
    m = np.max(d, axis=-1)
    kappa = np.maximum(m / g[..., 0], 1.0)
    w = np.minimum(N_out / h, 1.0) ** p.limiter_power
    d = d * (1.0 - w * (1.0 - 1.0 / kappa))[..., None]
    d = np.clip(d, 0.0, h)
    d = np.where((N > _EPS)[..., None], d, 0.0)
    if stages is not None:
        stages.update({"R": R, "N": N, "N_out": N_out, "k": k, "f_rg": f_rg, "R2": R2, "q": q[..., 0], "kappa": kappa})
    return d


def smooth_max_positive(x: np.ndarray, p: float) -> np.ndarray:
    """p-norm of non-negative values: at least max(x), equal to it when one value is not zero."""
    m = np.maximum(np.max(x, axis=-1, keepdims=True), _EPS)
    return (m * np.sum((x / m) ** p, axis=-1, keepdims=True) ** (1.0 / p))[..., 0]


def encode_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def encode_pq(x_nits: np.ndarray) -> np.ndarray:
    y = np.clip(x_nits / 10000.0, 0.0, 1.0)
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    yp = y**m1
    return ((c1 + c2 * yp) / (1.0 + c3 * yp)) ** m2
