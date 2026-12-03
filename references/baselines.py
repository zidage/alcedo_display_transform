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


def _srgb_decode(v: np.ndarray) -> np.ndarray:
    v = np.clip(np.asarray(v, dtype=np.float64), 0.0, 1.0)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


REFERENCES = ("ACES 2.0", "OpenDRT", "AgX (Blender)", "AgX (Sobotka)")
FILM_EXPOSURE_EV = -0.351


def reference_display_linear(name: str, rgb: np.ndarray, space: str) -> np.ndarray:
    """A reference rendering as display-linear Rec.709 light, 1.0 = SDR peak.

    The third-party transforms run as compiled or configured black boxes; their files are in
    data/third_party (not committed). See scripts/comparison.
    """
    from aldrt import colorimetry as cm
    from aldrt import io

    if name == "ACES 2.0":
        return _srgb_decode(aces2(io.to_ap0(rgb, space)))
    if name == "Film 5207 + 2383":
        from . import film_reference

        M_ap1 = np.linalg.inv(cm.space_matrix_d65("ACEScg")) @ cm.space_matrix_d65(space)
        # -0.351 EV: the mid grey of the film print then has the luminance 0.10, as ALDRT has.
        return film_reference.film_print(np.asarray(rgb, dtype=np.float64) @ M_ap1.T, exposure_ev=FILM_EXPOSURE_EV)
    M = np.linalg.inv(cm.space_matrix_d65("sRGB")) @ cm.space_matrix_d65(space)
    lin709 = np.asarray(rgb, dtype=np.float64) @ M.T
    if name == "OpenDRT":
        from . import third_party_baselines as tp

        return np.clip(tp.opendrt(lin709, mode="sdr_g22"), 0.0, 1.0) ** 2.2
    if name == "AgX (Blender)":
        from . import agx_baseline

        return _srgb_decode(agx_baseline.agx(lin709, "blender"))
    if name == "AgX (Sobotka)":
        from . import agx_baseline

        return np.clip(agx_baseline.agx(lin709, "sobotka"), 0.0, 1.0) ** 2.2
    raise ValueError(name)
