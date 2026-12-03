"""Locate the largest changes of the Oklab step of ALDRT on exposure, hue, and purity sweeps, and
show which parameter change removes them.

Sweeps (BT.2020 input):
- exposure: 36 hues x 3 purities, -8 to +10 stops, 1/8 stop (the ramps of measure_ramps.py)
- hue: a closed hue circle of 1440 samples at 3 purities and 7 exposures
- purity: 36 hues, purity 0 to 1 in 400 samples, at 7 exposures

Number: the largest absolute second difference of the Oklab position along a sweep
("step change"), and its 99.9th percentile.

Run: python scripts/smoothness/locate_steps.py
Output: results/smoothness/step_sources.json
"""

from __future__ import annotations

import json
import sys
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import colour

from aldrt import colorimetry as cm, io, transform
from references import baselines

OUT = ROOT / "results" / "smoothness"
M2020 = cm.space_matrix_d65("ITU-R BT.2020")
STOPS = np.arange(-8.0, 10.0001, 0.125)
EXPOSURES = np.array([-4.0, -2.0, 0.0, 2.0, 4.0, 6.0, 8.0])


MAX_CHROMA = 0.26  # Oklab chroma of purity 1: outside sRGB for most hues, near the BT.2020 edge


def colour_of(hue_deg: np.ndarray, purity: np.ndarray) -> np.ndarray:
    """BT.2020 RGB of luminance 0.18 for a hue angle and a purity.

    The colours are a circle (hue) and a radius (purity) of the Oklab chroma plane at L = 0.6, so
    that the input sweeps have no corner of their own. Purity 1 is the Oklab chroma 0.26.
    """
    hue_deg, purity = np.broadcast_arrays(hue_deg, purity)
    h = np.radians(hue_deg)
    lab = np.stack([np.full_like(h, 0.6), MAX_CHROMA * purity * np.cos(h), MAX_CHROMA * purity * np.sin(h)], -1)
    rgb = colour.Oklab_to_XYZ(lab) @ np.linalg.inv(M2020).T
    return rgb / (rgb @ M2020[1])[..., None] * 0.18


def sweeps() -> dict[str, np.ndarray]:
    """Each sweep array has the shape (sweep, sample, 3); the sample axis is the swept variable."""
    hues = np.arange(0.0, 360.0, 10.0)
    pur3 = np.array([0.35, 0.7, 1.0])
    base = colour_of(hues[:, None], pur3[None, :]).reshape(-1, 3)
    exposure = base[:, None, :] * (2.0 ** STOPS)[None, :, None]
    hue_axis = np.linspace(0.0, 360.0, 1441)
    hue = colour_of(hue_axis[None, None, :], pur3[:, None, None]) * (2.0 ** EXPOSURES)[None, :, None, None]
    hue = hue.reshape(-1, hue_axis.size, 3)
    pur_axis = np.linspace(0.0, 1.0, 401)
    purity = colour_of(hues[:, None, None], pur_axis[None, None, :]) * (2.0 ** EXPOSURES)[None, :, None, None]
    purity = purity.reshape(-1, pur_axis.size, 3)
    return {"exposure": exposure, "hue": hue, "purity": purity}


def oklab(lin: np.ndarray, space: str, peak: float) -> np.ndarray:
    return colour.XYZ_to_Oklab(np.maximum((lin / peak) @ cm.space_matrix_d65(space).T, 0.0))


def step_change(lab: np.ndarray) -> np.ndarray:
    return np.linalg.norm(lab[:, 2:] - 2.0 * lab[:, 1:-1] + lab[:, :-2], axis=-1)


def numbers(render, space: str = "sRGB", peak: float = 1.0) -> dict:
    out = {}
    for name, X in SWEEPS.items():
        sc = step_change(oklab(render(X), space, peak))
        i = np.unravel_index(np.argmax(sc), sc.shape)
        out[name] = {"largest": float(sc.max()), "p999": float(np.percentile(sc, 99.9)),
                     "at_sweep": int(i[0]), "at_sample": int(i[1]) + 1}
    return out


SWEEPS = sweeps()


def main() -> None:
    M_in = io.input_matrix("ITU-R BT.2020")
    base = transform.Params()
    variants = {"ALDRT default": base}
    for key, value in ARGS_VARIANTS:
        variants[f"{key} = {value}"] = replace(base, **{key: value})
    results = {}
    for name, p in variants.items():
        results[name] = numbers(lambda X, p=p: transform.render(X, M_in, p), p.display_primaries, p.headroom)
    for ref in baselines.REFERENCES:
        results[ref] = numbers(lambda X, ref=ref: baselines.reference_display_linear(ref, X, "ITU-R BT.2020"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "step_sources.json").write_text(json.dumps(results, indent=2))
    print(f"{'case':38s} " + " ".join(f"{s + ' max':>13s} {s + ' p99.9':>14s}" for s in SWEEPS))
    for name, r in results.items():
        print(f"{name:38s} " + " ".join(f"{r[s]['largest']:13.5f} {r[s]['p999']:14.5f}" for s in SWEEPS))
    st = {}
    for name, X in SWEEPS.items():
        transform.render(X, M_in, base, st)
        print(f"largest change by the final clip on the {name} sweeps: {st['clip_change'].max():.2e}")
    d = results["ALDRT default"]
    print("largest of the default at:", {s: (d[s]["at_sweep"], d[s]["at_sample"]) for s in SWEEPS})


ARGS_VARIANTS = [
    ("gamut_path", "linear"),
    ("gamut_iterations", 24),
    ("gamut_power", 8.0),
    ("gamut_power", 32.0),
    ("distance_p", 32.0),
    ("rolloff", 1.0),
    ("hue_flow_gamut", 0.0),
    ("norm_p", 8.0),
    ("norm_p", 32.0),
    ("ratio_p", 4.0),
    ("limiter_power", 2.0),
    ("limiter_power", 8.0),
    ("reach_power", 8.0),
    ("hue_flow", 0.0),
    ("coupling", 0.0),
    ("purity", 1.0),
]

if __name__ == "__main__":
    main()
