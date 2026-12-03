"""Noise that a rendering makes visible in flat, dark, saturated areas.

For patches of test images that hold one surface with sensor noise, the script takes the Oklab
values of the rendering, removes a smooth trend (a 9 x 9 box mean), and reports the RMS of the
remainder on L and on the chroma plane (a, b), and the share of pixels whose hue is more than 30
degrees from the hue of the patch.

Run: python scripts/rendering/measure_noise.py ["key=value;..." ...]   (ALDRT parameter sets)
Output: results/rendering/noise.json (for the default set and the references)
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

from aldrt import colorimetry as cm, io, transform  # sets the OpenEXR flag of OpenCV
from references import baselines

import cv2  # noqa: E402

# (image, x0, y0, x1, y1 as fractions of the frame)
PATCHES = {
    "red_xmas wall": ("red_xmas_rec709.exr", 0.62, 0.10, 0.72, 0.30),
    "red_xmas jacket": ("red_xmas_rec709.exr", 0.02, 0.62, 0.12, 0.80),
    "red_xmas cheek": ("red_xmas_rec709.exr", 0.80, 0.42, 0.85, 0.50),
    "blue_bar ceiling": ("blue_bar_709.exr", 0.62, 0.10, 0.74, 0.22),
    "DSC_0454 wall": ("DSC_0454_BT709_linear.exr", 0.66, 0.06, 0.80, 0.18),
}
M709 = cm.space_matrix_d65("sRGB")


def noise(lin: np.ndarray) -> dict:
    lab = colour.XYZ_to_Oklab(np.maximum(lin @ M709.T, 1e-9)).astype(np.float32)
    smooth = cv2.blur(lab, (9, 9))
    res = (lab - smooth)[5:-5, 5:-5]
    mean = lab.reshape(-1, 3).mean(axis=0)
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
    dh = np.abs((hue - np.degrees(np.arctan2(mean[2], mean[1])) + 180.0) % 360.0 - 180.0)
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    return {"rms_L": float(np.sqrt(np.mean(res[..., 0] ** 2))),
            "rms_ab": float(np.sqrt(np.mean(res[..., 1] ** 2 + res[..., 2] ** 2))),
            "hue_outliers": float(np.mean((dh > 30.0) & (chroma > 0.02))),
            "mean_L": float(mean[0]), "mean_chroma": float(np.hypot(mean[1], mean[2]))}


def parse(spec: str) -> transform.Params:
    p = transform.Params()
    for kv in filter(None, spec.split(";")):
        k, v = kv.split("=")
        cur = getattr(p, k)
        setattr(p, k, v if isinstance(cur, str) else type(cur)(v))
    return p


def main() -> None:
    specs = [""] + sys.argv[1:]
    results: dict = {}
    cache: dict = {}
    for pname, (image, x0, y0, x1, y1) in PATCHES.items():
        if image not in cache:
            cache[image] = io.read_exr(ROOT / "data" / "Testing_Imagery" / image)
        rgb = cache[image]
        h, w = rgb.shape[:2]
        patch = rgb[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
        rows = {}
        for spec in specs:
            rows["ALDRT " + (spec or "default")] = noise(transform.render(patch, io.input_matrix("sRGB"), parse(spec)))
        for ref in ("OpenDRT", "ACES 2.0", "AgX (Blender)"):
            rows[ref] = noise(baselines.reference_display_linear(ref, patch, "sRGB"))
        results[pname] = rows
        print(f"== {pname}  ({patch.shape[1]} x {patch.shape[0]} px)")
        for n, r in rows.items():
            print(f"   {n:60s} rms L {r['rms_L']:.4f}  rms ab {r['rms_ab']:.4f}  hue outliers {100 * r['hue_outliers']:5.1f} %  "
                  f"L {r['mean_L']:.3f} C {r['mean_chroma']:.3f}")
    if len(specs) == 1:
        (ROOT / "results" / "rendering" / "noise.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
