"""Hue constancy of the log-ratio (density) chroma plane, for fixed and fitted RGB bases.

A purity change of ALDRT scales the log ratios ln(R_i / N) by one factor. The path of a colour
is then a ray in the plane of (ln R, ln G, ln B) that is perpendicular to (1, 1, 1). This script
measures how well the constant perceived hue loci of Hung and Berns (1995) and Ebner and
Fairchild (1998) lie on such rays, compares with published opponent spaces, and fits the basis.

Run: python scripts/hue_paths/fit_log_opponent_basis.py
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import colour

from aldrt import colorimetry as cm

OUT = Path(__file__).resolve().parents[2] / "results" / "hue_paths"
OUT.mkdir(parents=True, exist_ok=True)

LOCI = cm.constant_hue_loci()
WHITE = cm.xy_to_XYZ(cm.D65_XY)


def spread_deg(ab: np.ndarray) -> tuple[float, float]:
    """Spread of the hue angle of one locus in a chroma plane, weighted by the radius.

    Returns (weighted RMS angle deviation in degrees, sum of weights)."""
    r = np.hypot(ab[:, 0], ab[:, 1])
    keep = r > 1e-9
    ab, r = ab[keep], r[keep]
    w = r / r.max()
    ang = np.arctan2(ab[:, 1], ab[:, 0])
    mean = np.arctan2(np.sum(w * np.sin(ang)), np.sum(w * np.cos(ang)))
    d = np.angle(np.exp(1j * (ang - mean)))
    return float(np.sqrt(np.sum(w * d * d) / np.sum(w))), float(np.sum(w))


def score(plane_fn) -> dict:
    by_set: dict[str, list[float]] = {}
    for locus in LOCI:
        ab = plane_fn(locus["XYZ"])
        s, _ = spread_deg(ab)
        by_set.setdefault(locus["set"], []).append(np.degrees(s))
    out = {k: float(np.sqrt(np.mean(np.square(v)))) for k, v in by_set.items()}
    all_values = np.concatenate([np.asarray(v) for v in by_set.values()])
    out["all"] = float(np.sqrt(np.mean(np.square(all_values))))
    out["worst_locus"] = float(all_values.max())
    return out


def log_plane(M_xyz_to_rgb: np.ndarray, floor: float = 1e-6):
    def fn(XYZ):
        R = XYZ @ M_xyz_to_rgb.T
        L = np.log(np.maximum(R, floor))
        return np.stack([(L[:, 0] - L[:, 1]) / np.sqrt(2), (L[:, 0] + L[:, 1] - 2 * L[:, 2]) / np.sqrt(6)], -1)

    return fn


def power_plane(M_xyz_to_rgb: np.ndarray, p: float):
    def fn(XYZ):
        R = np.maximum(XYZ @ M_xyz_to_rgb.T, 1e-9) ** p
        return np.stack([(R[:, 0] - R[:, 1]) / np.sqrt(2), (R[:, 0] + R[:, 1] - 2 * R[:, 2]) / np.sqrt(6)], -1)

    return fn


def published(name: str):
    def fn(XYZ):
        if name == "linear chromaticity (u'v')":
            uv = colour.xy_to_Luv_uv(cm.XYZ_to_xy(XYZ))
            return uv - colour.xy_to_Luv_uv(cm.D65_XY)
        if name == "CIELAB":
            return colour.XYZ_to_Lab(XYZ, cm.D65_XY)[:, 1:]
        if name == "IPT":
            return colour.XYZ_to_IPT(XYZ)[:, 1:]
        if name == "Oklab":
            return colour.XYZ_to_Oklab(XYZ)[:, 1:]
        if name == "CAM16-UCS":
            return colour.XYZ_to_CAM16UCS(XYZ * 100.0)[:, 1:]
        if name == "Jzazbz":
            return colour.XYZ_to_Jzazbz(XYZ * 100.0)[:, 1:]
        if name == "ICtCp":
            RGB = colour.XYZ_to_RGB(XYZ, "ITU-R BT.2020", illuminant=cm.D65_XY)
            return colour.RGB_to_ICtCp(np.maximum(RGB, 0) * 100.0)[:, 1:]
        raise ValueError(name)

    return fn


def basis_from_params(q: np.ndarray) -> np.ndarray:
    return np.linalg.inv(cm.basis_matrix(q.reshape(3, 2)))


def all_positive_margin(M: np.ndarray) -> float:
    worst = np.inf
    for locus in LOCI:
        R = locus["XYZ"] @ M.T
        Y = locus["XYZ"][:, 1:2]
        worst = min(worst, float(np.min(R / Y)))
    return worst


def fit(start_xy: np.ndarray, min_ratio: float) -> tuple[np.ndarray, dict]:
    """Fit the primaries. min_ratio: lowest allowed R_i / Y over the data (keeps every datum well
    inside the basis, so that the logarithm stays far from its pole)."""

    def loss(q):
        try:
            M = basis_from_params(q)
        except np.linalg.LinAlgError:
            return 1e9
        margin = all_positive_margin(M)
        penalty = 1e4 * max(0.0, min_ratio - margin) ** 2
        return score(log_plane(M))["all"] + penalty

    best = None
    for scale in (1.0,):
        res = minimize(loss, start_xy.ravel() * scale, method="Nelder-Mead",
                       options={"xatol": 1e-5, "fatol": 1e-5, "maxiter": 6000, "maxfev": 12000})
        if best is None or res.fun < best.fun:
            best = res
    M = basis_from_params(best.x)
    return best.x.reshape(3, 2), score(log_plane(M)) | {"min_ratio": all_positive_margin(M)}


def main() -> None:
    results: dict = {"published": {}, "log_fixed_basis": {}, "power_fixed_basis": {}, "log_fitted": {}}
    for name in ["linear chromaticity (u'v')", "CIELAB", "IPT", "Oklab", "CAM16-UCS", "Jzazbz", "ICtCp"]:
        results["published"][name] = score(published(name))
    spaces = ["sRGB", "DCI-P3", "ITU-R BT.2020", "ACEScg", "ACES2065-1"]
    for sp in spaces:
        M = np.linalg.inv(cm.space_matrix_d65(sp))
        results["log_fixed_basis"][sp] = score(log_plane(M)) | {"min_ratio": all_positive_margin(M)}
        for p in (0.43, 1 / 3):
            results["power_fixed_basis"][f"{sp} p={p:.3f}"] = score(power_plane(M, p))
    for label, start, min_ratio in [
        ("from BT.2020, ratio >= 0.02", cm.space_primaries("ITU-R BT.2020"), 0.02),
        ("from BT.2020, ratio >= 0.05", cm.space_primaries("ITU-R BT.2020"), 0.05),
        ("from BT.2020, ratio >= 0.10", cm.space_primaries("ITU-R BT.2020"), 0.10),
        ("from ACEScg, ratio >= 0.05", cm.space_primaries("ACEScg"), 0.05),
    ]:
        xy, sc = fit(start, min_ratio)
        results["log_fitted"][label] = {"primaries_xy": xy.tolist()} | sc
    (OUT / "log_opponent_hue_constancy.json").write_text(json.dumps(results, indent=2))
    for group, items in results.items():
        print(f"== {group}")
        for name, sc in items.items():
            extra = f"  prim={np.round(sc['primaries_xy'], 4).tolist()}" if "primaries_xy" in sc else ""
            ratio = f"  min R/Y={sc['min_ratio']:.3f}" if "min_ratio" in sc else ""
            print(f"  {name:32s} all={sc['all']:.2f}  HB-CL={sc['HungBerns/CL']:.2f} HB-VL={sc['HungBerns/VL']:.2f} "
                  f"EF={sc['EbnerFairchild']:.2f} worst={sc['worst_locus']:.2f}{ratio}{extra}")


if __name__ == "__main__":
    main()
