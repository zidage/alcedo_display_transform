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


# Orthonormal frame of the log-ratio plane: the first vector is yellow (575 nm), the second is
# perpendicular to it on the side of green (505 nm).
E_PLANE_1 = E_YB
_e2 = E_RG - (E_RG @ E_YB) * E_YB
E_PLANE_2 = _e2 / np.linalg.norm(_e2)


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
    # Brilliance norm: power mean of the channels in the norm basis
    norm_basis: str = "ITU-R BT.2020"
    norm_p: float = 16.0
    ratio_p: float = 8.0  # power of the smooth minimum of the dye coupling
    distance_p: float = 64.0  # power of the norm of the gamut distances
    # Purity
    purity: float = 1.28  # gain of the log ratios; with rolloff 1.9 the factor at mid grey is 1.05
    coupling: float = 1.0  # 1: purity follows the slope of the tone curve as in a dye layer
    rolloff: float = 1.9  # power on the coupling: above 1 the highlights lose purity earlier
    hue_flow_gamut: float = 0.7  # rate of the hue flow from the purity that the display gamut removes
    hue_flow: float = 0.80  # rate of the hue shift toward the attractors under shoulder compression
    hue_flow_gain_deg: float = 180.0  # scale of the largest shift
    hue_flow_fade: float = 0.15  # log-ratio radius below which the shift fades out
    # Zeros of the shift in the log-ratio plane, degrees from the yellow axis toward green:
    # attractor yellow (575 nm), repeller, attractor cyan-blue (490 nm), repeller.
    hue_flow_zeros_deg: tuple = (0.0, 70.0, 138.0, 222.0)
    # Reach: colours outside the rendering basis
    reach_floor: float = 0.005  # lowest ratio of a channel to the largest channel after the reach
    reach_power: float = 32.0  # sharpness of the reach cap
    # Display gamut
    gamut_power: float = 16.0  # sharpness of the gamut cap: larger keeps more purity at the edge
    gamut_path: str = "channel"  # "channel": each display channel alone; "log": along the log-ratio path; "linear": straight line to grey
    gamut_iterations: int = 16
    limiter_power: float = 4.0  # sharpness of the peak limiter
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


def soft_cap(x: np.ndarray, limit: float, power: float) -> np.ndarray:
    """x / (1 + (x / limit) ** power) ** (1 / power) for x >= 0.

    Slope 1 at 0, below min(x, limit) everywhere, tends to `limit`. The function has no threshold
    and no piece: it is smooth to every order for x > 0.
    """
    x = np.maximum(x, 0.0)
    return x / (1.0 + (x / limit) ** power) ** (1.0 / power)


def tone_constants(p: Params) -> tuple[float, float]:
    """(a, b) of T(N) = a u / (u + b), u = (N / mid_grey_in) ** contrast.

    Two conditions: mid grey goes to mid_grey_out, and the asymptote is the peak. The curve has no
    clip point: the output stays below the peak for every scene value.
    """
    h = p.headroom
    y = p.mid_grey_out
    if not 0.0 < y < h:
        raise ValueError("mid_grey_out must be between 0 and the headroom.")
    return float(h), float(h / y - 1.0)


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
    R = top * (1.0 - soft_cap(dist, 1.0 - p.reach_floor, p.reach_power))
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
    k = p.purity * (1.0 - p.coupling * (1.0 - secant)) ** p.rolloff

    # 3b. Hue flow: under shoulder compression the hue moves toward two attractors, yellow and
    #     cyan-blue, as it does in a film print. The shift field has its zeros at the attractors
    #     and at the two repellers between them; a colour moves the part w of the way that the
    #     field gives, so it does not pass its attractor.
    mean_c = np.mean(c, axis=-1, keepdims=True)
    cp = c - mean_c
    pa = cp @ E_PLANE_1
    pb = cp @ E_PLANE_2
    radius2 = pa * pa + pb * pb
    theta = np.arctan2(pb, pa)
    field = np.radians(p.hue_flow_gain_deg) * np.ones_like(theta)
    for zero in p.hue_flow_zeros_deg:
        field = field * np.sin(0.5 * (theta - np.radians(zero)))
    keep = (1.0 - t * t) ** p.hue_flow
    if p.hue_flow_gamut > 0.0:
        # The display gamut stage will remove purity from a colour outside the gamut. That loss
        # moves the hue as the loss in the shoulder does. The part that stays is taken from the
        # distance of the colour before the hue flow.
        c0 = k[..., None] * cp
        r0 = np.exp(c0 - np.max(c0, axis=-1, keepdims=True))
        d0 = (N_out[..., None] * r0 / brilliance(r0)[..., None]) @ (
            np.linalg.inv(cm.space_matrix_d65(p.display_primaries)) @ M_RENDER_TO_XYZ).T
        g0 = np.maximum(N_out, _EPS)[..., None]
        D0 = smooth_max_positive(np.maximum((g0 - d0) / g0, 0.0), p.distance_p)
        keep = keep * (soft_cap(D0, 1.0, p.gamut_power) / np.maximum(D0, _EPS)) ** p.hue_flow_gamut
    f_rg = 1.0 - keep
    shift = f_rg * field * radius2 / (radius2 + p.hue_flow_fade**2)
    cs_, sn_ = np.cos(shift), np.sin(shift)
    cp2 = (pa * cs_ - pb * sn_)[..., None] * E_PLANE_1 + (pa * sn_ + pb * cs_)[..., None] * E_PLANE_2
    c2 = k[..., None] * cp2
    rho2 = np.exp(c2 - np.max(c2, axis=-1, keepdims=True))
    R2 = N_out[..., None] * rho2 / brilliance(rho2)[..., None]

    # 4. Display: gamut compression toward the grey of equal brilliance, then the peak limiter.
    M_disp = np.linalg.inv(cm.space_matrix_d65(p.display_primaries)) @ M_RENDER_TO_XYZ
    d = R2 @ M_disp.T
    g = np.maximum(N_out, _EPS)[..., None]
    below = np.maximum((g - d) / g, 0.0)
    D = smooth_max_positive(below, p.distance_p)
    Dc = soft_cap(D, 1.0, p.gamut_power)
    q = (Dc / np.maximum(D, _EPS))[..., None]
    if p.gamut_path == "channel":
        # Each display channel alone: its distance below the grey goes through the cap. A channel
        # depends on no other channel, so noise in one channel stays in that channel, and a colour
        # far outside the gamut goes to the nearest primary or edge of the display.
        d = g * (1.0 - soft_cap(below, 1.0, p.gamut_power)) + np.maximum(d - g, 0.0)
        q = np.ones_like(D)[..., None]
    elif p.gamut_path == "linear":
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

        need = D > 1e-6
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
    # excess E. The colour keeps the part phi of the excess that the room below the peak permits;
    # phi <= room / E, so the largest channel stays below the peak. A neutral has E = 0.
    E = smooth_max_positive(np.maximum((d - g) / g, 0.0), p.distance_p)
    room = np.maximum(h / g[..., 0] - 1.0, 0.0)
    phi = soft_cap(room / np.maximum(E, _EPS), 1.0, p.limiter_power)
    d = d * ((1.0 + E * phi) / (1.0 + E))[..., None]
    kappa = 1.0 + E
    unclipped = d
    d = np.clip(d, 0.0, h)
    d = np.where((N > _EPS)[..., None], d, 0.0)
    if stages is not None:
        stages.update({"R": R, "N": N, "N_out": N_out, "k": k, "f_rg": f_rg, "R2": R2, "q": q[..., 0], "kappa": kappa,
                       "clip_change": np.max(np.abs(d - unclipped), axis=-1)})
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
