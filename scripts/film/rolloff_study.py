"""How a film print (Kodak 5207 on 2383, the film lab) takes colours to white, against ALDRT and
the reference transforms.

For 12 hues at 2 purities (circle of the Oklab chroma plane, as in scripts/smoothness), an
exposure ramp from -6 to +9 stops goes through each rendering. The script writes
- results/film/rolloff_curves.json: for each rendering and ramp, the display values by stop:
  largest channel, luminance, Oklab chroma, Oklab hue, smallest / largest channel
- results/film/images/rolloff_strips.png: the ramps as colour strips (rows = renderings)
- results/film/images/rolloff_plots.png: the curves

Run: python scripts/film/rolloff_study.py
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

import colour
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from aldrt import colorimetry as cm, io, transform
from references import baselines, film_reference

OUT = ROOT / "results" / "film"
STOPS = np.arange(-6.0, 9.0001, 0.25)
HUES = np.arange(0.0, 360.0, 30.0)
PURITIES = (0.5, 1.0)
MAX_CHROMA = 0.26
M_AP1 = cm.space_matrix_d65("ACEScg")
M709 = cm.space_matrix_d65("sRGB")


def ramps_ap1() -> np.ndarray:
    """(purity, hue, stop, 3) scene-linear AP1, luminance 0.18 at stop 0; plus a neutral ramp at
    hue index -1 is handled by the caller."""
    out = np.zeros((len(PURITIES), len(HUES), len(STOPS), 3))
    for i, pu in enumerate(PURITIES):
        for j, hd in enumerate(HUES):
            h = np.radians(hd)
            lab = np.array([0.6, MAX_CHROMA * pu * np.cos(h), MAX_CHROMA * pu * np.sin(h)])
            rgb = np.linalg.inv(M_AP1) @ colour.Oklab_to_XYZ(lab)
            rgb = rgb / (rgb @ M_AP1[1]) * 0.18
            out[i, j] = rgb[None, :] * (2.0 ** STOPS)[:, None]
    return out


def renderings(X: np.ndarray, film_ev: float) -> dict[str, np.ndarray]:
    M_in = io.input_matrix("ACEScg")
    out = {
        "Film 5207 + 2383": film_reference.film_print(X, exposure_ev=film_ev),
        "ALDRT": transform.render(X, M_in, transform.Params()),
    }
    for ref in ("OpenDRT", "ACES 2.0", "AgX (Blender)"):
        out[ref] = baselines.reference_display_linear(ref, X, "ACEScg")
    return out


def curves(lin: np.ndarray) -> dict:
    lab = colour.XYZ_to_Oklab(np.maximum(lin @ M709.T, 1e-9))
    mx = lin.max(axis=-1)
    return {
        "largest_channel": mx, "luminance": lin @ M709[1],
        "oklab_chroma": np.hypot(lab[..., 1], lab[..., 2]),
        "oklab_hue": np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360.0,
        "min_over_max": lin.min(axis=-1) / np.maximum(mx, 1e-9),
    }


def main() -> None:
    X = ramps_ap1()
    grey = (0.18 * 2.0 ** STOPS)[:, None] * np.ones(3)
    # Exposure of the film so that its mid grey has the luminance of the ALDRT mid grey (0.10).
    evs = np.linspace(-1.5, 0.5, 9)
    y = np.array([film_reference.film_print(np.full((1, 3), 0.18), exposure_ev=float(e))[0] @ M709[1] for e in evs])
    film_ev = float(np.interp(0.10, y, evs))
    print("film exposure for a mid grey of 0.10:", round(film_ev, 3))
    rend = renderings(X, film_ev)
    rend_grey = renderings(grey, film_ev)
    data = {"stops": STOPS.tolist(), "hues": HUES.tolist(), "purities": list(PURITIES), "film_exposure_ev": film_ev, "renderings": {}}
    for name, lin in rend.items():
        c = curves(lin)
        cg = curves(rend_grey[name])
        data["renderings"][name] = {k: np.round(v, 5).tolist() for k, v in c.items()} | {
            "neutral_largest_channel": np.round(cg["largest_channel"], 5).tolist()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rolloff_curves.json").write_text(json.dumps(data))

    # Strips: one block for each hue (purity 1), rows = renderings, columns = stops.
    names = list(rend)
    cell_w, cell_h, gap = 14, 26, 8
    blocks = []
    for j in range(len(HUES)):
        rows = [np.repeat(np.repeat(transform.encode_srgb(rend[n][1, j])[None, :, :], cell_h, 0), cell_w, 1) for n in names]
        blocks.append(np.concatenate(rows, axis=0))
        blocks.append(np.full((gap, blocks[-1].shape[1], 3), 0.18))
    io.write_png(OUT / "images" / "rolloff_strips.png", np.concatenate(blocks[:-1], axis=0))
    print("strip rows per hue block, top to bottom:", names)

    # Plots: chroma, hue shift, largest channel by stop for 6 hues at purity 1.
    fig, axes = plt.subplots(3, 6, figsize=(24, 11), sharex=True)
    colours = {"Film 5207 + 2383": "k", "ALDRT": "tab:red", "OpenDRT": "tab:blue", "ACES 2.0": "tab:green", "AgX (Blender)": "tab:orange"}
    for col, j in enumerate(range(0, len(HUES), 2)):
        for n in names:
            c = curves(rend[n][1, j])
            ref = np.argmin(np.abs(STOPS + 2.0))
            dh = (c["oklab_hue"] - c["oklab_hue"][ref] + 180.0) % 360.0 - 180.0
            axes[0, col].plot(STOPS, c["oklab_chroma"], colours[n], label=n)
            axes[1, col].plot(STOPS, np.where(c["oklab_chroma"] > 0.01, dh, np.nan), colours[n])
            axes[2, col].plot(STOPS, c["largest_channel"], colours[n])
        axes[0, col].set_title(f"input Oklab hue {HUES[j]:.0f} deg, purity 1")
        axes[2, col].set_xlabel("stops from mid grey")
    axes[0, 0].set_ylabel("Oklab chroma of the output")
    axes[1, 0].set_ylabel("hue change from -2 stops (deg)")
    axes[2, 0].set_ylabel("largest display channel")
    axes[0, 0].legend(fontsize=8)
    for a in axes.ravel():
        a.grid(alpha=0.3)
    for a in axes[1]:
        a.set_ylim(-40, 40)
    fig.tight_layout()
    fig.savefig(OUT / "images" / "rolloff_plots.png", dpi=70)


if __name__ == "__main__":
    main()
