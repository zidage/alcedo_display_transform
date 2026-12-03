"""Closed-form norm that approximates the gauge of the Roesch-MacAdam object colour solid.

The gauge of the solid is G(x) = Y(x) / Y_limit(chromaticity of x): 1 on the surface of the solid
(an optimal colour), below 1 for a colour that a surface can have, above 1 for a colour that only
a light source can have. This script measures how well a weighted power norm in an RGB basis
reproduces G = 1 on the optimal colours, for fixed bases and for a fitted basis.

Run: python scripts/brilliance_norm/fit_solid_gauge.py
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

from aldrt import colorimetry as cm

OUT = Path(__file__).resolve().parents[2] / "results" / "brilliance_norm"
OUT.mkdir(parents=True, exist_ok=True)

HUE_BASIS_XY = np.array([[0.98, 0.2834], [0.2057, 0.763], [0.1508, 0.0238]])


def samples(region: str) -> np.ndarray:
    oc = cm.optimal_colours(step_nm=2.0)
    XYZ = oc["XYZ"]
    xy = cm.XYZ_to_xy(XYZ)
    tri = cm.space_primaries({"BT.2020": "ITU-R BT.2020", "P3": "DCI-P3", "sRGB": "sRGB"}[region])
    keep = cm.in_triangle(xy, tri) & (XYZ[:, 1] > 0.01) & (XYZ[:, 1] < 0.99)
    XYZ = XYZ[keep]
    # Thin the set to an even cover of (hue angle, Y): the band grid is dense near the white.
    xy = cm.XYZ_to_xy(XYZ)
    ang = np.arctan2(xy[:, 1] - cm.D65_XY[1], xy[:, 0] - cm.D65_XY[0])
    cell = np.floor((ang + np.pi) / (2 * np.pi) * 72).astype(int) * 100 + np.floor(XYZ[:, 1] * 40).astype(int)
    _, first = np.unique(cell, return_index=True)
    return XYZ[first]


def pnorm(XYZ: np.ndarray, M: np.ndarray, a: np.ndarray, p: float) -> np.ndarray:
    R = np.maximum(XYZ @ M.T, 0.0)
    if np.isinf(p):
        return R.max(axis=-1)
    return np.sum(a * R**p, axis=-1) ** (1.0 / p)


def rms_log(N: np.ndarray) -> dict:
    e = np.log(np.maximum(N, 1e-9))
    return {"rms_log": float(np.sqrt(np.mean(e * e))), "mean_log": float(np.mean(e)),
            "p05": float(np.exp(np.percentile(e, 5))), "p95": float(np.exp(np.percentile(e, 95)))}


def unpack(q: np.ndarray, fit_basis: bool, base_xy: np.ndarray):
    if fit_basis:
        xy = q[:6].reshape(3, 2)
        rest = q[6:]
    else:
        xy = base_xy
        rest = q
    a = np.exp(rest[:3] - np.max(rest[:3]))
    a = a / a.sum()
    p = 1.0 + np.exp(rest[3])
    return xy, a, p


def fit(XYZ: np.ndarray, base_xy: np.ndarray, fit_basis: bool, fixed_p: float | None = None):
    def loss(q):
        xy, a, p = unpack(q, fit_basis, base_xy)
        if fixed_p is not None:
            p = fixed_p
        try:
            M = np.linalg.inv(cm.basis_matrix(xy))
        except np.linalg.LinAlgError:
            return 1e9
        return rms_log(pnorm(XYZ, M, a, p))["rms_log"]

    q0 = np.concatenate([base_xy.ravel() if fit_basis else [], [0.0, 0.0, 0.0, np.log(3.0)]])
    res = minimize(loss, q0, method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-6, "maxiter": 20000, "maxfev": 40000})
    xy, a, p = unpack(res.x, fit_basis, base_xy)
    if fixed_p is not None:
        p = fixed_p
    M = np.linalg.inv(cm.basis_matrix(xy))
    return {"primaries_xy": xy.tolist(), "weights": a.tolist(), "p": float(p)} | rms_log(pnorm(XYZ, M, a, p))


def main() -> None:
    results: dict = {}
    for region in ("sRGB", "P3", "BT.2020"):
        XYZ = samples(region)
        block: dict = {"samples": int(len(XYZ))}
        block["luminance Y"] = rms_log(XYZ[:, 1])
        for sp in ("sRGB", "DCI-P3", "ITU-R BT.2020", "ACEScg"):
            M = np.linalg.inv(cm.space_matrix_d65(sp))
            block[f"max RGB, {sp}"] = rms_log(pnorm(XYZ, M, np.ones(3), np.inf))
        M_hue = np.linalg.inv(cm.basis_matrix(HUE_BASIS_XY))
        block["max RGB, hue basis"] = rms_log(pnorm(XYZ, M_hue, np.ones(3), np.inf))
        block["weighted p-norm, BT.2020 basis (fit a, p)"] = fit(XYZ, cm.space_primaries("ITU-R BT.2020"), False)
        block["weighted p-norm, hue basis (fit a, p)"] = fit(XYZ, HUE_BASIS_XY, False)
        block["weighted p-norm, free basis (fit xy, a, p)"] = fit(XYZ, cm.space_primaries("ITU-R BT.2020"), True)
        for p in (2.0, 3.0, 4.0, 6.0):
            block[f"weighted p-norm, free basis, p={p:.0f}"] = fit(XYZ, cm.space_primaries("ITU-R BT.2020"), True, p)
        results[region] = block
        print(f"== optimal colours with chromaticity inside {region}: {len(XYZ)} samples")
        for name, r in block.items():
            if name == "samples":
                continue
            extra = ""
            if "p" in r:
                extra = f"  p={r['p']:.2f} a={np.round(r['weights'], 3).tolist()} prim={np.round(r['primaries_xy'], 3).tolist()}"
            print(f"  {name:46s} rms={r['rms_log']:.3f} mean={r['mean_log']:+.3f} p05={r['p05']:.2f} p95={r['p95']:.2f}{extra}")
    (OUT / "solid_gauge_fit.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
