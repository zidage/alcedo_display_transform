"""Copy chosen sheets of results/rendering/images to docs/images as JPEG for the README.

Run: python scripts/rendering/export_doc_images.py   (after render_sheets.py and render_raw_sheets.py)
"""

from __future__ import annotations

from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "results" / "rendering" / "images"
DST = ROOT / "docs" / "images"
# Only sheets of files of sobotka/Testing_Imagery: the photos of the Alcedo Studio sample set stay local.
SHEETS = {
    "Matas_Alexa_Mini_sample_BT709.png": "stage_beams.jpg",
    "DSC_0454_BT709_linear.png": "blue_lamp.jpg",
    "red_xmas_rec709.png": "red_lights.jpg",
    "blue_bar_709.png": "blue_bar.jpg",
    "alexa_BT_709.png": "portrait_charts.jpg",
    "Sweep_sRGB_Linear_Half_Zip.png": "exposure_sweep.jpg",
}


def main() -> None:
    DST.mkdir(parents=True, exist_ok=True)
    for src, dst in SHEETS.items():
        im = cv2.imread(str(SRC / src), cv2.IMREAD_COLOR)
        if im is None:
            raise FileNotFoundError(SRC / src)
        cv2.imwrite(str(DST / dst), im, [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(dst, im.shape[1], "x", im.shape[0], (DST / dst).stat().st_size // 1024, "KiB")


if __name__ == "__main__":
    main()
