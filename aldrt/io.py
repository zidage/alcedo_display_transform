"""Image input and output of the lab."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")

import cv2
import numpy as np

from . import colorimetry as cm


def read_exr(path: str | Path, max_side: int | None = None) -> np.ndarray:
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    im = im[..., :3][..., ::-1].astype(np.float64)
    if max_side and max(im.shape[:2]) > max_side:
        s = max_side / max(im.shape[:2])
        im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    return np.nan_to_num(im, nan=0.0, posinf=0.0, neginf=0.0)


def write_png(path: str | Path, code_values: np.ndarray) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im = np.clip(code_values, 0.0, 1.0)
    cv2.imwrite(str(path), (im[..., ::-1] * 255.0 + 0.5).astype(np.uint8))


def input_matrix(space: str) -> np.ndarray:
    """Input RGB -> XYZ, neutral at D65, Y = 1 for RGB (1, 1, 1)."""
    return cm.space_matrix_d65(space)


def to_ap0(rgb: np.ndarray, space: str) -> np.ndarray:
    """Input RGB -> ACES2065-1, neutral stays neutral."""
    M = np.linalg.inv(cm.space_matrix_d65("ACES2065-1")) @ cm.space_matrix_d65(space)
    return rgb @ M.T


def read_raw_scene_linear(path: str | Path, max_side: int | None = 1600, exposure: float | None = None) -> np.ndarray:
    """RAW file -> scene-linear BT.2020 (D65), camera white balance, no tone curve.

    The exposure scale puts the median of the luminance at 0.12 when `exposure` is None.
    """
    import rawpy

    with rawpy.imread(str(path)) as raw:
        im = raw.postprocess(gamma=(1, 1), no_auto_bright=True, output_bps=16, use_camera_wb=True,
                             output_color=rawpy.ColorSpace.Rec2020, highlight_mode=rawpy.HighlightMode.Blend,
                             half_size=True)
    im = im.astype(np.float64) / 65535.0
    if max_side and max(im.shape[:2]) > max_side:
        s = max_side / max(im.shape[:2])
        im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    if exposure is None:
        Y = im @ cm.space_matrix_d65("ITU-R BT.2020")[1]
        exposure = 0.12 / max(float(np.median(Y)), 1e-6)
    return im * exposure
