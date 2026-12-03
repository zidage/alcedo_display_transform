"""Numbers on synthetic exposure ramps: range, monotonic luminance, step smoothness, hue drift.

Each ramp is one chromaticity (36 hue directions x 3 purities inside BT.2020) from -8 to +10 stops
around mid grey in steps of 1/8 stop. ALDRT (SDR sRGB, HDR 1000 nits P3) and ACES 2.0 (SDR sRGB)
render every ramp.

Run: python scripts/rendering/measure_ramps.py
Output: results/rendering/ramp_metrics.json
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import colour

from aldrt import colorimetry as cm, io, transform
from references import baselines

OUT = ROOT / "results" / "rendering"
STOPS = np.arange(-8.0, 10.0001, 0.125)


def ramps() -> np.ndarray:
    """Scene-linear BT.2020 ramps, shape (ramp, stop, 3). Luminance of each ramp at stop 0: 0.18
    times the purity-dependent share that keeps the largest channel comparable."""
    M = cm.space_matrix_d65("ITU-R BT.2020")
    out = []
    for hue in np.arange(0.0, 360.0, 10.0):
        hsv = np.array([hue / 360.0, 1.0, 1.0])
        base = colour.HSV_to_RGB(hsv)
        for purity in (0.35, 0.7, 1.0):
            rgb = 1.0 - purity * (1.0 - base)
            rgb = rgb / (rgb @ M[1]) * 0.18  # equal luminance at stop 0
            out.append(rgb[None, :] * (2.0 ** STOPS)[:, None])
    return np.array(out)


def oklab_of_display(lin: np.ndarray, space: str) -> np.ndarray:
    XYZ = lin @ cm.space_matrix_d65(space).T
    return colour.XYZ_to_Oklab(np.maximum(XYZ, 0.0))


def metrics(lin: np.ndarray, space: str, peak: float) -> dict:
    """lin: display-linear, shape (ramp, stop, 3), 1.0 = reference white."""
    lab = oklab_of_display(lin / peak, space)
    Y = lin @ cm.space_matrix_d65(space)[1]
    dY = np.diff(Y, axis=1)
    step = np.linalg.norm(np.diff(lab, axis=1), axis=-1)
    # Smoothness: the largest change of the step between neighbours, in Oklab units.
    jerk = np.abs(np.diff(step, axis=1))
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    hue = np.arctan2(lab[..., 2], lab[..., 1])
    ref = np.argmin(np.abs(STOPS))
    dh = np.degrees(np.angle(np.exp(1j * (hue - hue[:, ref:ref + 1]))))
    w = chroma / np.maximum(chroma.max(), 1e-9)
    up = STOPS > 0
    return {
        "min": float(lin.min()), "max": float(lin.max()),
        "luminance_decreases": int(np.sum(dY < -1e-7)),
        "largest_luminance_decrease": float(-dY.min()) if dY.min() < 0 else 0.0,
        "largest_step_oklab": float(step.max()),
        "largest_step_change_oklab": float(jerk.max()),
        "p99_step_change_oklab": float(np.percentile(jerk, 99)),
        "hue_drift_rms_deg_all": float(np.sqrt(np.sum(w * dh**2) / np.sum(w))),
        "hue_drift_rms_deg_below_grey": float(np.sqrt(np.sum((w * dh**2)[:, ~up]) / np.sum(w[:, ~up]))),
        "hue_drift_rms_deg_above_grey": float(np.sqrt(np.sum((w * dh**2)[:, up]) / np.sum(w[:, up]))),
        "mean_chroma_at_grey": float(chroma[:, ref].mean()),
        "mean_chroma_plus_3_stops": float(chroma[:, np.argmin(np.abs(STOPS - 3.0))].mean()),
        "mean_chroma_plus_6_stops": float(chroma[:, np.argmin(np.abs(STOPS - 6.0))].mean()),
    }


def srgb_decode(v: np.ndarray) -> np.ndarray:
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def main() -> None:
    R = ramps()
    M_in = io.input_matrix("ITU-R BT.2020")
    results: dict = {"ramps": int(R.shape[0]), "stops": [float(STOPS[0]), float(STOPS[-1]), 0.125]}

    cases = {
        "ALDRT SDR sRGB": transform.Params(),
        "ALDRT SDR sRGB, hue_flow 0": transform.Params(hue_flow=0.0),
        "ALDRT SDR sRGB, linear gamut path": transform.Params(gamut_path="linear"),
        "ALDRT HDR 1000 nits P3 (white 203)": transform.Params(display_primaries="DCI-P3", reference_white_nits=203.0, peak_nits=1000.0),
    }
    for name, p in cases.items():
        t0 = time.perf_counter()
        lin = transform.render(R, M_in, p)
        dt = time.perf_counter() - t0
        results[name] = metrics(lin, p.display_primaries, p.headroom) | {"seconds_per_megapixel_numpy": dt / (R.size / 3) * 1e6}
    for ref in baselines.REFERENCES:
        lin = baselines.reference_display_linear(ref, R, "ITU-R BT.2020")
        results[f"{ref} SDR Rec.709"] = metrics(lin, "sRGB", 1.0)

    # Neutral scale and the nesting of the tone curves.
    g = 0.18 * 2.0 ** np.arange(-6.0, 9.0, 1.0)
    grey = np.stack([g, g, g], -1)
    sdr = transform.Params()
    hdr = cases["ALDRT HDR 1000 nits P3 (white 203)"]
    y_sdr = transform.render(grey, M_in, sdr)[:, 1]
    y_hdr = transform.render(grey, M_in, hdr)[:, 1]
    sdr_curve = transform.tonescale(g, sdr)
    a1, b1 = transform.tone_constants(sdr)
    a2, b2 = transform.tone_constants(hdr)
    # T_sdr = C(T_hdr) with C(y) = A y / (y + B): a Moebius map, from u = b2 y / (a2 - y).
    A = a1 * b2 / (b2 - b1)
    B = a2 * b1 / (b2 - b1)
    t_hdr = transform.tonescale(g, hdr)
    nest = A * t_hdr / (t_hdr + B)
    results["neutral"] = {
        "scene": g.tolist(), "sdr_display_relative": y_sdr.tolist(), "hdr_display_relative": y_hdr.tolist(),
        "hdr_nits": (y_hdr * 203.0).tolist(), "sdr_nits": (y_sdr * 100.0).tolist(),
        "nesting_max_error": float(np.max(np.abs(nest - sdr_curve))),
        "nesting_A": A, "nesting_B": B,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ramp_metrics.json").write_text(json.dumps(results, indent=2))
    for name, r in results.items():
        if isinstance(r, dict) and "min" in r:
            print(f"== {name}")
            for k, v in r.items():
                print(f"   {k:34s} {v:.5g}")
    n = results["neutral"]
    print("neutral scene:", np.round(g, 4).tolist())
    print("SDR nits     :", np.round(n["sdr_nits"], 2).tolist())
    print("HDR nits     :", np.round(n["hdr_nits"], 2).tolist())
    print("nesting error:", n["nesting_max_error"])


if __name__ == "__main__":
    main()
