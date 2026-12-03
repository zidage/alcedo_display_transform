"""Step changes of the piecewise forms of commit 36d7048 and of the present forms on the same
smooth sweeps, plus the neutral ramp alone.

Run: python scripts/smoothness/before_after.py
Output: results/smoothness/before_after.json
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import locate_steps as ls

from aldrt import io, transform

OLD_COMMIT = "36d7048"


def load_old():
    src = subprocess.run(["git", "show", f"{OLD_COMMIT}:aldrt/transform.py"], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", check=True).stdout
    path = ROOT / "build" / "tmp" / "transform_36d7048.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(src.replace("from . import colorimetry as cm", "from aldrt import colorimetry as cm"), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("transform_old", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["transform_old"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    old = load_old()
    M_in = io.input_matrix("ITU-R BT.2020")
    results = {
        f"piecewise forms ({OLD_COMMIT})": ls.numbers(lambda X: old.render(X, M_in, old.Params())),
        "smooth forms": ls.numbers(lambda X: transform.render(X, M_in, transform.Params())),
    }
    g = (0.18 * 2.0 ** ls.STOPS)[None, :, None] * np.ones(3)
    for name, fn in [(f"piecewise forms ({OLD_COMMIT})", lambda X: old.render(X, M_in, old.Params())),
                     ("smooth forms", lambda X: transform.render(X, M_in, transform.Params()))]:
        results[name]["neutral"] = float(ls.step_change(ls.oklab(fn(g), "sRGB", 1.0)).max())
    for ref in ls.baselines.REFERENCES:
        lin = ls.baselines.reference_display_linear(ref, g, "ITU-R BT.2020")
        results[ref] = {"neutral": float(ls.step_change(ls.oklab(lin, "sRGB", 1.0)).max())}
    out = ROOT / "results" / "smoothness"
    out.mkdir(parents=True, exist_ok=True)
    (out / "before_after.json").write_text(json.dumps(results, indent=2))
    for name, r in results.items():
        print(f"{name:34s} " + " ".join(f"{k}={v['largest'] if isinstance(v, dict) else v:.5f}" for k, v in r.items()))


if __name__ == "__main__":
    main()
