"""Render test images with ALDRT and with ACES 2.0 side by side (sRGB, SDR 100 nits).

Run: python scripts/rendering/render_sheets.py [name filter]
Output: results/rendering/images/<name>.png (left ALDRT, right ACES 2.0), not committed.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from aldrt import baselines, io, transform

DATA = ROOT / "data" / "Testing_Imagery"
OUT = ROOT / "results" / "rendering" / "images"

# (file, input colour space of colour-science, exposure scale)
IMAGES = [
    ("red_xmas_rec709.exr", "sRGB", 1.0),
    ("blue_bar_709.exr", "sRGB", 1.0),
    ("mery_lightSaber_lin_srgb.exr", "sRGB", 1.0),
    ("green_primary_light_saber_rgb.exr", "sRGB", 1.0),
    ("Matas_Alexa_Mini_sample_BT709.exr", "sRGB", 1.0),
    ("alexa_BT_709.exr", "sRGB", 1.0),
    ("Sweep_sRGB_Linear_Half_Zip.exr", "sRGB", 1.0),
    ("RGB_sweep_smooth_31x50.exr", "sRGB", 1.0),
    ("syntheticChart_rec709.01.exr", "sRGB", 1.0),
    ("sphere_light_sweep_red_yellow.exr", "sRGB", 1.0),
    ("sphere_light_sweep_blue_magenta.exr", "sRGB", 1.0),
    ("sphere_light_sweep_green_cyan.exr", "sRGB", 1.0),
    ("eisko_louise_sweep_red_yellow.exr", "sRGB", 1.0),
    ("eisko_louise_sweep_blue_magenta.exr", "sRGB", 1.0),
    ("CC24_d65adapted_bt709_cropped.exr", "sRGB", 1.0),
    ("chinese_garden_2k.exr", "sRGB", 1.0),
    ("lakeside_2k.exr", "sRGB", 1.0),
    ("DSC_0454_BT709_linear.exr", "sRGB", 1.0),
    ("Sevilla_Park_stone_ring_closeup_linear_sRGB.0001.exr", "sRGB", 1.0),
    ("AAD_BT_709_CAT_02_5600k_to_D65.exr", "sRGB", 1.0),
]


def render_pair(rgb: np.ndarray, space: str, params: transform.Params) -> tuple[np.ndarray, np.ndarray]:
    ours = transform.encode_srgb(transform.render(rgb, io.input_matrix(space), params))
    ref = baselines.aces2(io.to_ap0(rgb, space))
    return ours, ref


def main() -> None:
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    params = transform.Params()
    for name, space, gain in IMAGES:
        if flt and flt not in name:
            continue
        rgb = io.read_exr(DATA / name, max_side=1200) * gain
        ours, ref = render_pair(rgb, space, params)
        sheet = np.concatenate([ours, np.ones((ours.shape[0], 6, 3)), ref], axis=1)
        io.write_png(OUT / (Path(name).stem + ".png"), sheet)
        print(name, rgb.shape, f"max={rgb.max():.1f}")


if __name__ == "__main__":
    main()
