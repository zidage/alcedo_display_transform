"""Reference renderings to compare ALDRT with. ACES 2.0 comes from OpenColorIO (BSD-3-Clause)."""

from __future__ import annotations

import functools

import numpy as np


@functools.lru_cache(maxsize=8)
def _processor(display: str, view: str, src: str):
    import PyOpenColorIO as ocio

    cfg = ocio.Config.CreateFromFile("ocio://studio-config-latest")
    tr = ocio.DisplayViewTransform(src=src, display=display, view=view)
    return cfg.getProcessor(tr).getDefaultCPUProcessor()


def aces2(rgb_ap0: np.ndarray, display: str = "sRGB - Display",
          view: str = "ACES 2.0 - SDR 100 nits (Rec.709)") -> np.ndarray:
    """ACES 2.0 output transform of OpenColorIO. Input: ACES2065-1. Output: display code values."""
    cpu = _processor(display, view, "ACES2065-1")
    out = np.ascontiguousarray(rgb_ap0, dtype=np.float32).copy()
    shape = out.shape
    out = out.reshape(-1, 3)
    cpu.applyRGB(out)
    return out.reshape(shape)


def per_channel(rgb_display_basis: np.ndarray, tone) -> np.ndarray:
    """The tone curve on each channel of the display basis (the classic film-style rendering)."""
    return tone(np.maximum(rgb_display_basis, 0.0))
