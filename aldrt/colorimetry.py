"""Colorimetry helpers of the lab: RGB bases, optimal colours, constant-hue data."""

from __future__ import annotations

import numpy as np

import colour

D65_XY = np.array([0.3127, 0.3290])


def xy_to_XYZ(xy: np.ndarray, Y: float = 1.0) -> np.ndarray:
    xy = np.asarray(xy, dtype=np.float64)
    x, y = xy[..., 0], xy[..., 1]
    return np.stack([x / y * Y, np.full_like(x, Y), (1.0 - x - y) / y * Y], axis=-1)


def basis_matrix(primaries_xy: np.ndarray, white_xy: np.ndarray = D65_XY) -> np.ndarray:
    """RGB -> XYZ matrix of a basis from its primaries and its white (white = RGB 1,1,1, Y = 1)."""
    P = xy_to_XYZ(np.asarray(primaries_xy)).T
    W = xy_to_XYZ(np.asarray(white_xy))
    S = np.linalg.solve(P, W)
    return P * S[None, :]


def space_primaries(name: str) -> np.ndarray:
    return np.array(colour.RGB_COLOURSPACES[name].primaries, dtype=np.float64)


def space_matrix_d65(name: str) -> np.ndarray:
    """RGB -> XYZ matrix of a named colour space, with its white moved to D65 (neutral stays
    neutral): the primaries keep their chromaticity, the white becomes D65."""
    cs = colour.RGB_COLOURSPACES[name]
    M = np.array(cs.matrix_RGB_to_XYZ, dtype=np.float64)
    W_src = M @ np.ones(3)
    W_dst = xy_to_XYZ(D65_XY)
    if np.allclose(W_src / W_src[1], W_dst, atol=2e-4):
        return M / W_src[1]
    cat = colour.adaptation.matrix_chromatic_adaptation_VonKries(W_src, W_dst, transform="CAT16")
    return (cat @ M) / (cat @ W_src)[1]


def optimal_colours(step_nm: float = 2.0, illuminant: str = "D65") -> dict:
    """Surface of the Roesch-MacAdam object colour solid.

    Each optimal colour is a reflectance of 0 or 1 with at most two transitions. Returns the XYZ
    of every band-pass and band-stop reflectance under the illuminant, with the white at Y = 1.
    """
    shape = colour.SpectralShape(380, 780, step_nm)
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(shape)
    illum = colour.SDS_ILLUMINANTS[illuminant].copy().align(shape)
    w = cmfs.values * illum.values[:, None]
    w = w / w[:, 1].sum()
    n = len(w)
    cum = np.concatenate([np.zeros((1, 3)), np.cumsum(w, axis=0)], axis=0)
    i, j = np.triu_indices(n + 1, k=1)
    band_pass = cum[j] - cum[i]
    white = cum[-1]
    band_stop = white[None, :] - band_pass
    keep = (j - i) < n  # the complete band is the white itself
    XYZ = np.concatenate([band_pass[keep], band_stop[keep]], axis=0)
    return {"XYZ": XYZ, "white": white, "wavelengths": shape.range()}


def spectral_locus_XYZ(step_nm: float = 1.0) -> np.ndarray:
    shape = colour.SpectralShape(380, 780, step_nm)
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(shape)
    return np.array(cmfs.values, dtype=np.float64)


def XYZ_to_xy(XYZ: np.ndarray) -> np.ndarray:
    s = np.sum(XYZ, axis=-1, keepdims=True)
    return XYZ[..., :2] / np.where(s == 0, 1.0, s)


def in_triangle(xy: np.ndarray, tri: np.ndarray) -> np.ndarray:
    a, b, c = tri

    def side(p, q, r):
        return (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])

    d1, d2, d3 = side(xy, a, b), side(xy, b, c), side(xy, c, a)
    neg = (d1 < 0) | (d2 < 0) | (d3 < 0)
    pos = (d1 > 0) | (d2 > 0) | (d3 > 0)
    return ~(neg & pos)


def constant_hue_loci() -> list[dict]:
    """Constant perceived hue loci of Hung and Berns (1995) and Ebner and Fairchild (1998).

    Returns one item for each locus: the name of the data set, the XYZ of its colours adapted to
    D65 with the white at Y = 1.
    """
    import colour_datasets

    loci = []
    hb = colour_datasets.load("Constant Hue Loci Data - Hung and Berns (1995)")
    ef = colour_datasets.load("Constant Perceived-Hue Data - Ebner and Fairchild (1998)")
    groups = [
        ("HungBerns/CL", hb["Constant Hue Loci Data - CL"]),
        ("HungBerns/VL", hb["Constant Hue Loci Data - VL"]),
        ("EbnerFairchild", ef["Constant Perceived-Hue Data"]),
    ]
    for set_name, sets in groups:
        for name, locus in sets.items():
            XYZ_r = np.asarray(locus.XYZ_r, dtype=np.float64)
            XYZ = np.vstack(
                [np.atleast_2d(np.asarray(locus.XYZ_cr)), np.atleast_2d(np.asarray(locus.XYZ_ct))]
            ).astype(np.float64)
            W_dst = xy_to_XYZ(D65_XY) * XYZ_r[1]
            XYZ = colour.adaptation.chromatic_adaptation_VonKries(XYZ, XYZ_r, W_dst, "CAT16")
            loci.append({"set": set_name, "name": str(name), "XYZ": XYZ / XYZ_r[1]})
    return loci
