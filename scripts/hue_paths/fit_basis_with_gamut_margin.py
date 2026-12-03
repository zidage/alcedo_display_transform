"""Fit the rendering basis to the constant-hue loci with a second condition: the basis holds a
display gamut with a margin, so that the log ratios of display colours stay finite and well away
from the pole of the logarithm.

margin = smallest ratio (channel / largest channel) over the primaries of the named gamut.

Run: python scripts/hue_paths/fit_basis_with_gamut_margin.py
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aldrt import colorimetry as cm
from fit_log_opponent_basis import log_plane, score

OUT = Path(__file__).resolve().parents[2] / "results" / "hue_paths"
CORNERS = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.float64)


def gamut_margin(M_xyz_to_basis: np.ndarray, gamut: str) -> float:
    R = CORNERS @ (M_xyz_to_basis @ cm.space_matrix_d65(gamut)).T
    return float(np.min(R / R.max(axis=1, keepdims=True)))


def fit(gamut: str, margin: float, start: np.ndarray):
    def loss(q):
        try:
            M = np.linalg.inv(cm.basis_matrix(q.reshape(3, 2)))
        except np.linalg.LinAlgError:
            return 1e9
        short = max(0.0, margin - gamut_margin(M, gamut))
        return score(log_plane(M))["all"] + 1e4 * short * short

    best = None
    for s in (start, start + np.array([[0.05, -0.01], [0.0, 0.03], [-0.01, -0.02]])):
        res = minimize(loss, s.ravel(), method="Nelder-Mead",
                       options={"xatol": 1e-6, "fatol": 1e-6, "maxiter": 8000, "maxfev": 16000})
        if best is None or res.fun < best.fun:
            best = res
    xy = best.x.reshape(3, 2)
    M = np.linalg.inv(cm.basis_matrix(xy))
    return {"primaries_xy": xy.tolist(), "margin": gamut_margin(M, gamut),
            "margin_sRGB": gamut_margin(M, "sRGB"), "margin_P3": gamut_margin(M, "DCI-P3"),
            "margin_BT2020": gamut_margin(M, "ITU-R BT.2020")} | score(log_plane(M))


def main() -> None:
    start = np.array([[0.98, 0.2834], [0.2057, 0.763], [0.1508, 0.0238]])
    results = {}
    for gamut, margin in [("DCI-P3", 0.05), ("DCI-P3", 0.10), ("ITU-R BT.2020", 0.02),
                          ("ITU-R BT.2020", 0.05), ("ITU-R BT.2020", 0.10), ("ITU-R BT.2020", 0.15)]:
        r = fit(gamut, margin, start)
        results[f"{gamut} margin {margin:.2f}"] = r
        print(f"{gamut:14s} margin>={margin:.2f}: all={r['all']:.2f} HB-CL={r['HungBerns/CL']:.2f} "
              f"HB-VL={r['HungBerns/VL']:.2f} EF={r['EbnerFairchild']:.2f} worst={r['worst_locus']:.2f} "
              f"margins sRGB={r['margin_sRGB']:.3f} P3={r['margin_P3']:.3f} 2020={r['margin_BT2020']:.3f} "
              f"prim={np.round(r['primaries_xy'], 4).tolist()}")
    (OUT / "basis_with_gamut_margin.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
