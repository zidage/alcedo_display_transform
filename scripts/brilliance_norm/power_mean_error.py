"""Error of the power mean of the channels against the gauge of the object colour solid, for the
bases and powers that ALDRT can use.

Run: python scripts/brilliance_norm/power_mean_error.py
Output: results/brilliance_norm/power_mean_error.json
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fit_solid_gauge as f

from aldrt import colorimetry as cm, transform


def main() -> None:
    bases = {
        "rendering basis": transform.M_XYZ_TO_RENDER,
        "BT.2020": np.linalg.inv(cm.space_matrix_d65("ITU-R BT.2020")),
        "ACEScg": np.linalg.inv(cm.space_matrix_d65("ACEScg")),
    }
    results: dict = {}
    for region in ("sRGB", "P3", "BT.2020"):
        XYZ = f.samples(region)
        for name, M in bases.items():
            for p in (np.inf, 32.0, 16.0, 8.0, 4.0):
                R = np.maximum(XYZ @ M.T, 0.0)
                N = R.max(axis=1) if np.isinf(p) else np.mean(R**p, axis=1) ** (1.0 / p)
                r = f.rms_log(N)
                results[f"{region} | {name} | p={p}"] = r
                print(f"{region:8s} {name:16s} p={p:5.0f} rms={r['rms_log']:.3f} mean={r['mean_log']:+.3f} p05={r['p05']:.2f} p95={r['p95']:.2f}")
    out = ROOT / "results" / "brilliance_norm"
    out.mkdir(parents=True, exist_ok=True)
    (out / "power_mean_error.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
