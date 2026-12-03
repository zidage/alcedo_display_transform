"""Sheets of camera RAW files: ALDRT and the reference transforms on wide-gamut camera data.

The RAW files are decoded by LibRaw (rawpy) to scene-linear BT.2020 with the camera white balance
and no tone curve; the exposure puts the median luminance at 0.12. The files are the sample set of
Alcedo Studio (not in this repository).

Run: python scripts/rendering/render_raw_sheets.py [name filter]
Output: results/rendering/images/raw_<name>.png, not committed.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import render_sheets as rs

from aldrt import io, transform

RAW_ROOT = Path(r"D:\Projects\pu-erh_lab\alcedo_studio\tests\resources\sample_images\raw")
FILES = [
    "artificial_lights/1438651342.dng", "artificial_lights/1853211847.dng", "artificial_lights/3754960364.dng",
    "artificial_lights/5348631143.dng", "blue_clipping/_DSC9729.ARW", "night/0243399137.rw2", "night/DSC_4182.NEF",
    "night/8802757000.raf", "night/P1031516.RW2", "night/4928099113.nef",
    # Daylight
    "daylight/0691416133.dng", "daylight/3224436375.rw2", "daylight/5897833591.dng", "daylight/5965296318.rw2",
    "daylight/8471933047.rw2", "landscape/_DSC0726.ARW", "landscape/_DSC4756.ARW", "plant/_DSC0180.ARW",
    "plant/_DSC0237.ARW", "portrait/1099463.RW2", "portrait/P1031513.RW2", "portrait/P1031603.RW2",
    "street/_DSC0155.NEF",
    "showcase/DSC_7169.NEF", "showcase/DSC_7169.dng",
]
SPACE = "ITU-R BT.2020"


def main() -> None:
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    params = transform.Params()
    for rel in FILES:
        if flt and flt not in rel:
            continue
        try:
            rgb = io.read_raw_scene_linear(RAW_ROOT / rel, max_side=720)
        except Exception as error:  # LibRaw of rawpy cannot read some DNG forms
            print(rel, "not decoded:", error)
            continue
        t = rs.render_tiles(rgb, SPACE, params)
        v = np.ones((t[0].shape[0], 6, 3))
        rows = [np.concatenate([t[0], v, t[1], v, t[2]], axis=1), np.concatenate([t[3], v, t[4], v, t[5]], axis=1)]
        sheet = np.concatenate([rows[0], np.ones((6, rows[0].shape[1], 3)), rows[1]], axis=0)
        name = "raw_" + rel.replace("/", "_").rsplit(".", 1)[0] + ".png"
        io.write_png(rs.OUT / name, sheet)
        neg = float(np.mean(np.any(rgb @ (np.linalg.inv(io.input_matrix("sRGB")) @ io.input_matrix(SPACE)).T < 0, axis=-1)))
        print(rel, rgb.shape, f"max={rgb.max():.1f}", f"outside sRGB: {100 * neg:.0f} % of the pixels")


if __name__ == "__main__":
    main()
