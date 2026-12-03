"""AgX reference renderings to compare ALDRT with, used as a black box.

Both variants run the unmodified public OpenColorIO configs through PyOpenColorIO. This module
holds no part of the transform: only file locations and the display/view names of the configs.
The config files are third-party material and live in data/third_party/agx/ (git-ignored);
scripts/comparison/fetch_agx.py downloads them and writes SOURCES.json with URL and commit.

    from references.agx_baseline import agx, OUTPUT_TRANSFER
    display = agx(rgb_linear_rec709, variant="blender")
"""

from __future__ import annotations

import functools
from pathlib import Path

import numpy as np

AGX_DIR = Path(__file__).resolve().parents[1] / "data" / "third_party" / "agx"
FETCH_SCRIPT = "scripts/comparison/fetch_agx.py"

# variant -> (config file, scene-linear Rec.709 colour space of the config, display, view)
VARIANTS = {
    "sobotka": ("sobotka/config.ocio", "Linear BT.709", "sRGB", "AgX"),
    "blender": ("blender/config.ocio", "Linear Rec.709", "sRGB", "AgX"),
}

# Transfer function of the code values that agx() returns (what the config calls its sRGB display).
OUTPUT_TRANSFER = {
    "sobotka": "gamma 2.2",
    "blender": "sRGB piecewise",
}


@functools.lru_cache(maxsize=None)
def _processor(variant: str):
    try:
        config_rel, src, display, view = VARIANTS[variant]
    except KeyError:
        raise ValueError(f"unknown AgX variant {variant!r}; use one of {sorted(VARIANTS)}") from None
    config_path = AGX_DIR / config_rel
    if not config_path.is_file():
        raise FileNotFoundError(
            f"AgX config for variant {variant!r} is missing: {config_path}. "
            f"Download it with: python {FETCH_SCRIPT}")

    import PyOpenColorIO as ocio

    try:
        cfg = ocio.Config.CreateFromFile(str(config_path))
        transform = ocio.DisplayViewTransform(src=src, display=display, view=view)
        return cfg.getProcessor(transform).getDefaultCPUProcessor()
    except ocio.Exception as err:
        raise RuntimeError(
            f"AgX config for variant {variant!r} did not load ({config_path}): {err}. "
            f"Download it again with: python {FETCH_SCRIPT} --force") from err


def agx(rgb_linear_rec709: np.ndarray, variant: str = "sobotka") -> np.ndarray:
    """AgX base rendering for an sRGB display.

    Input: scene-linear Rec.709/sRGB primaries, D65, shape (..., 3), mid grey 0.18.
    Output: display code values in [0, 1], same shape, float32, encoded with
    OUTPUT_TRANSFER[variant]. Non-finite input values are replaced (NaN -> 0, +inf -> largest
    float32, -inf -> 0) before the transform; the result is clipped to [0, 1].
    """
    cpu = _processor(variant)
    rgb = np.asarray(rgb_linear_rec709)
    if rgb.shape[-1:] != (3,):
        raise ValueError(f"expected shape (..., 3), got {rgb.shape}")
    out = np.nan_to_num(rgb.astype(np.float32), nan=0.0, neginf=0.0)  # astype copies
    shape = out.shape
    out = np.ascontiguousarray(out.reshape(-1, 3))
    cpu.applyRGB(out)
    return np.clip(out, 0.0, 1.0).reshape(shape)
