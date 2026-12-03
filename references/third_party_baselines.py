"""Black-box third-party display transforms for comparison with ALDRT.

The transforms run from native libraries that `scripts/comparison/build.py`
builds from the unmodified third-party DCTL files under `data/third_party/`
(git-ignored). This module only loads a library, selects options of the DCTL by
name, and passes pixels through. It holds no third-party code.

    from references.third_party_baselines import opendrt, jp2499, OUTPUT_TRANSFER

    display = opendrt(rgb_linear_rec709)            # SDR, Rec.709, 2.4 power
    display_hdr = opendrt(rgb_linear_rec709, "hdr")  # Rec.2020 PQ, 1000 nits

Input: scene-linear RGB, Rec.709/sRGB primaries, D65, shape (..., 3).
Output: display code values, same shape and float dtype as the input.
"""

from __future__ import annotations

import ctypes
import os
import sys
import threading
from pathlib import Path

import numpy as np

_REPO = Path(__file__).resolve().parent.parent
_THIRD_PARTY = _REPO / "data" / "third_party"
_BUILD_COMMAND = "python scripts/comparison/build.py"

# Names of the transfer function and of the primaries of the output code values.
OUTPUT_TRANSFER = {
    "opendrt": {
        "sdr": "Pure power 2.4 (Rec.1886), Rec.709 primaries, D65, 100 nits",
        "sdr_g22": "Pure power 2.2 (sRGB display), Rec.709 primaries, D65, 100 nits",
        "hdr": "SMPTE ST 2084 PQ (absolute, 1.0 = 10000 nits), Rec.2020 primaries (limited to P3), D65, 1000 nits peak",
        "hdr_p3": "SMPTE ST 2084 PQ (absolute, 1.0 = 10000 nits), P3-D65 primaries, 1000 nits peak",
    },
    "jp2499": {},
}

# UI parameters of the DCTL to change from the defaults of the file, by the
# identifiers the DCTL declares. All other parameters keep their defaults.
_OPENDRT_INPUT = {"in_gamut": "i_rec709", "in_oetf": "ioetf_linear"}
_OPENDRT_MODES = {
    "sdr": {**_OPENDRT_INPUT, "display_encoding_preset": "rec1886"},
    "sdr_g22": {**_OPENDRT_INPUT, "display_encoding_preset": "srgb"},
    "hdr": {**_OPENDRT_INPUT, "display_encoding_preset": "rec2100pq", "tn_Lp": "1000"},
    "hdr_p3": {**_OPENDRT_INPUT, "display_encoding_preset": "dolbypq", "tn_Lp": "1000"},
}

_lock = threading.Lock()
_libraries: dict[str, ctypes.CDLL] = {}


def _library_path(name: str) -> Path:
    if sys.platform == "win32":
        file_name = f"{name}.dll"
    elif sys.platform == "darwin":
        file_name = f"lib{name}.dylib"
    else:
        file_name = f"lib{name}.so"
    return _THIRD_PARTY / name / "build" / file_name


def _load(name: str) -> ctypes.CDLL:
    library = _libraries.get(name)
    if library is not None:
        return library
    path = _library_path(name)
    if not path.is_file():
        raise FileNotFoundError(
            f"The {name} comparison library is missing: {path}\n"
            f"Build it from the repository root with:\n    {_BUILD_COMMAND} {name}"
        )
    library = ctypes.CDLL(str(path))
    library.dctl_reset.argtypes = []
    library.dctl_reset.restype = None
    library.dctl_set.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    library.dctl_set.restype = ctypes.c_int
    library.dctl_describe.argtypes = [ctypes.c_char_p, ctypes.c_int]
    library.dctl_describe.restype = ctypes.c_int
    library.dctl_apply.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_int64,
        ctypes.c_int,
        ctypes.c_int,
    ]
    library.dctl_apply.restype = None
    _libraries[name] = library
    return library


def _run(name: str, settings: dict[str, str], rgb: np.ndarray) -> np.ndarray:
    rgb = np.asarray(rgb)
    if rgb.shape[-1:] != (3,):
        raise ValueError(f"Expected an array of shape (..., 3), got {rgb.shape}.")
    result_type = rgb.dtype if rgb.dtype in (np.float32, np.float64) else np.float64
    pixels = np.ascontiguousarray(rgb.reshape(-1, 3), dtype=np.float32)
    output = np.empty_like(pixels)
    library = _load(name)
    with _lock:
        library.dctl_reset()
        for key, value in settings.items():
            status = library.dctl_set(key.encode(), value.encode())
            if status != 0:
                raise RuntimeError(
                    f"{name}: the library rejected the UI parameter {key}={value} (status {status}). "
                    f"Rebuild with: {_BUILD_COMMAND} {name}"
                )
        if pixels.shape[0]:
            library.dctl_apply(
                pixels.ctypes.data,
                output.ctypes.data,
                pixels.shape[0],
                max(pixels.shape[0], 1),
                os.cpu_count() or 1,
            )
    return output.reshape(rgb.shape).astype(result_type, copy=False)


def ui_parameters(name: str = "opendrt") -> list[dict[str, str]]:
    """List the UI parameters the DCTL declares, with the defaults of the file."""
    library = _load(name)
    with _lock:
        library.dctl_reset()
        size = library.dctl_describe(None, 0) + 1
        buffer = ctypes.create_string_buffer(size)
        library.dctl_describe(buffer, size)
    fields = ("name", "kind", "default", "current", "label", "declaration")
    return [
        dict(zip(fields, line.split("\t")))
        for line in buffer.value.decode("utf-8", "replace").splitlines()
    ]


def opendrt(rgb_linear_rec709: np.ndarray, mode: str = "sdr") -> np.ndarray:
    """OpenDRT with the default presets of the DCTL file.

    `mode` is a key of OUTPUT_TRANSFER["opendrt"]: "sdr", "sdr_g22", "hdr", "hdr_p3".
    Returns display code values in the encoding OUTPUT_TRANSFER names.
    """
    if mode not in _OPENDRT_MODES:
        raise ValueError(f"opendrt: unknown mode {mode!r}. Modes: {sorted(_OPENDRT_MODES)}")
    return _run("opendrt", _OPENDRT_MODES[mode], rgb_linear_rec709)


def jp2499(rgb_linear_rec709: np.ndarray, mode: str = "sdr") -> np.ndarray:
    """JP2499 DRT. Not available as a library.

    The public distribution is an encrypted .dctle file that only DaVinci
    Resolve can run, and its terms of use prohibit extraction of the source.
    See data/third_party/jp2499/SOURCE.json.
    """
    raise RuntimeError(
        "jp2499 is not available: the public JP2499 DRT is an encrypted .dctle file "
        "(runs only inside DaVinci Resolve; its terms of use prohibit extraction of the source), "
        f"so `{_BUILD_COMMAND}` builds no library for it. "
        "See data/third_party/jp2499/SOURCE.json and dctl_terms_of_use.md."
    )
