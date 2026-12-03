"""Render test images with ALDRT and with the reference transforms (sRGB display, SDR 100 nits).

Run: python scripts/rendering/render_sheets.py [name filter]
Output: results/rendering/images/<name>.png, not committed. Tiles, left to right and top to
bottom: ALDRT, film print (Kodak 5207 on 2383), OpenDRT, ACES 2.0, AgX (Blender), AgX (Sobotka). Each tile has its name in the top left corner.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from aldrt import io, transform
from references import baselines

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
    ("AWGv4/B002C016_220405_B09C.00796.exr", "ARRI Wide Gamut 4", 1.0),
    ("EGamut/AAD_Filmlight_EGamut.exr", "FilmLight E-Gamut", 1.0),
]


TILES = ("ALDRT", "Film 5207 + 2383", "OpenDRT", "ACES 2.0", "AgX (Blender)", "AgX (Sobotka)")


def label(tile: np.ndarray, text: str) -> np.ndarray:
    import cv2

    im = np.ascontiguousarray((np.clip(tile, 0, 1) * 255 + 0.5).astype(np.uint8))
    cv2.putText(im, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return im.astype(np.float64) / 255.0


def render_tiles(rgb: np.ndarray, space: str, params: transform.Params) -> list[np.ndarray]:
    tiles = []
    for name in TILES:
        if name == "ALDRT":
            lin = transform.render(rgb, io.input_matrix(space), params)
        else:
            lin = baselines.reference_display_linear(name, rgb, space)
        tiles.append(label(transform.encode_srgb(lin), name))
    return tiles


def main() -> None:
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    params = transform.Params()
    for name, space, gain in IMAGES:
        if flt and flt not in name:
            continue
        rgb = io.read_exr(DATA / name, max_side=720) * gain
        t = render_tiles(rgb, space, params)
        v = np.ones((t[0].shape[0], 6, 3))
        rows = [np.concatenate([t[0], v, t[1], v, t[2]], axis=1), np.concatenate([t[3], v, t[4], v, t[5]], axis=1)]
        sheet = np.concatenate([rows[0], np.ones((6, rows[0].shape[1], 3)), rows[1]], axis=0)
        io.write_png(OUT / (Path(name).stem + ".png"), sheet)
        print(name, rgb.shape, f"max={rgb.max():.1f}")


if __name__ == "__main__":
    main()
