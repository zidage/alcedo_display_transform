"""The film print (5207 on 2383) in the coordinates of ALDRT: purity factor and hue angle in the
log-ratio plane of the rendering basis, by exposure.

For each input hue (24 hues, purity 0.5, circle of the Oklab chroma plane) and stop, the script
takes the input and the output of a rendering to the rendering basis and reads
- k = radius of the output log ratios / radius of the input log ratios (the purity factor)
- dtheta = angle of the output - angle of the input in the log-ratio plane
- t = brilliance of the output (power mean p = 16 in BT.2020)
The angle is measured from the yellow-blue axis of ALDRT (0 = yellow, 90 = the green end of the
red-green axis; see transform.E_YB, E_RG).

Run: python scripts/film/logplane_study.py
Output: results/film/logplane_film.json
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

from aldrt import colorimetry as cm, io, transform
from references import baselines, film_reference

OUT = ROOT / "results" / "film"
STOPS = np.arange(-4.0, 8.0001, 1.0)
HUES = np.arange(0.0, 360.0, 15.0)
PURITY = 0.5
MAX_CHROMA = 0.26
M_AP1 = cm.space_matrix_d65("ACEScg")
M709 = cm.space_matrix_d65("sRGB")
M_709_TO_RENDER = transform.M_XYZ_TO_RENDER @ M709
M_AP1_TO_RENDER = transform.M_XYZ_TO_RENDER @ M_AP1
M_RENDER_TO_2020 = np.linalg.inv(cm.space_matrix_d65("ITU-R BT.2020")) @ transform.M_RENDER_TO_XYZ

# Orthonormal frame of the log-ratio plane: e1 = yellow, e2 perpendicular toward the green end.
E1 = transform.E_YB
_e2 = transform.E_RG - (transform.E_RG @ E1) * E1
E2 = _e2 / np.linalg.norm(_e2)


def plane(R: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """angle (deg), radius, validity of rendering-basis RGB in the log-ratio plane."""
    ok = np.all(R > 1e-6, axis=-1)
    c = np.log(np.maximum(R, 1e-6))
    c = c - c.mean(axis=-1, keepdims=True)
    a, b = c @ E1, c @ E2
    return np.degrees(np.arctan2(b, a)) % 360.0, np.hypot(a, b), ok


def brilliance(R: np.ndarray) -> np.ndarray:
    return transform.smooth_max(R @ M_RENDER_TO_2020.T, 16.0)


def wavelength_angles() -> dict:
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    white = cm.xy_to_XYZ(cm.D65_XY)
    out = {}
    for nm in (450, 465, 475, 480, 485, 490, 500, 505, 520, 550, 570, 575, 580, 590, 600, 620):
        XYZ = np.asarray(cmfs[nm], dtype=np.float64)
        mix = 0.5 * XYZ / XYZ[1] + 0.5 * white
        ang, _r, _ok = plane((transform.M_XYZ_TO_RENDER @ mix)[None, :])
        out[nm] = float(ang[0])
    return out


def main() -> None:
    X = np.zeros((len(HUES), len(STOPS), 3))
    for j, hd in enumerate(HUES):
        h = np.radians(hd)
        lab = np.array([0.6, MAX_CHROMA * PURITY * np.cos(h), MAX_CHROMA * PURITY * np.sin(h)])
        rgb = np.linalg.inv(M_AP1) @ colour.Oklab_to_XYZ(lab)
        X[j] = (rgb / (rgb @ M_AP1[1]) * 0.18)[None, :] * (2.0 ** STOPS)[:, None]
    th_in, r_in, _ = plane(X @ M_AP1_TO_RENDER.T)

    film = film_reference.film_print(X, exposure_ev=-0.351, return_stages=True)
    outs = {
        "Film 5207 + 2383 (before display compression)": film["display_linear_before_compression"],
        "ALDRT": transform.render(X, io.input_matrix("ACEScg"), transform.Params(display_primaries="ITU-R BT.2020")) @ (
            np.linalg.inv(M709) @ cm.space_matrix_d65("ITU-R BT.2020")).T,
        "OpenDRT": baselines.reference_display_linear("OpenDRT", X, "ACEScg"),
    }
    results = {"stops": STOPS.tolist(), "hues_oklab": HUES.tolist(), "input_angle": th_in[:, 0].tolist(),
               "input_radius": r_in[:, 0].tolist(), "wavelength_angles": wavelength_angles(), "renderings": {}}
    print("log-plane angle of spectral light:", {k: round(v) for k, v in results["wavelength_angles"].items()})
    for name, lin in outs.items():
        R = lin @ M_709_TO_RENDER.T
        th, r, ok = plane(R)
        k = np.where(ok, r / r_in, np.nan)
        dth = np.where(ok & (r > 0.02), (th - th_in + 180.0) % 360.0 - 180.0, np.nan)
        t = brilliance(np.maximum(R, 0.0))
        results["renderings"][name] = {"k": np.round(k, 4).tolist(), "dtheta": np.round(dth, 2).tolist(),
                                       "brilliance": np.round(t, 4).tolist(), "angle": np.round(th, 2).tolist()}
        print(f"\n== {name}: purity factor k (rows: input log-plane angle; columns: stops {STOPS[0]:.0f}..{STOPS[-1]:.0f})")
        for j in range(0, len(HUES), 2):
            print(f"  {th_in[j, 0]:5.0f} | " + " ".join(f"{v:5.2f}" for v in k[j]))
        print(f"== {name}: angle change dtheta (deg)")
        for j in range(0, len(HUES), 2):
            print(f"  {th_in[j, 0]:5.0f} | " + " ".join(f"{v:5.0f}" for v in dth[j]))
        print(f"== {name}: output brilliance, hue mean: " + " ".join(f"{v:5.2f}" for v in np.nanmean(t, axis=0)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "logplane_film.json").write_text(json.dumps(results))


if __name__ == "__main__":
    main()
