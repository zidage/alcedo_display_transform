"""Film print reference: scene-linear AP1 pixels through the spectral film simulation of
alcedo-film-lab (negative, print material, viewing), as a pointwise rendering.

The film lab has its own virtual environment, so the render runs in a subprocess of that Python
(`scripts/film/film_worker.py`). The arrays go through .npy files in a folder under
`build/tmp/film_reference/`; the folder is removed after the call. Nothing is kept between calls.

Conventions of `film_print`:
- Input: scene-linear ACEScg (AP1), a neutral has equal channels. The film lab places a neutral of
  0.18 * 2^exposure_ev on the mid grey exposure of the negative (12.5 / ISO lux seconds).
- Output: display-linear Rec. 709 primaries, D65, float64, in 0..1. The film lab writes sRGB code;
  this module decodes it with the inverse of the piecewise sRGB curve.
- White: for a cine print material the film lab maps the clear print (the lowest density of the
  print, under the projection light) to display 1.0 (its display white 'print_dmin', with a
  Bradford adaptation to D65). For a paper its default is the perfect reflector. Control
  `display_white` selects 'print_dmin', 'paper' or 'reflector'.
- The grade of the product before the film is off here (contrast 0, saturation 1), and
  `exposure_ev` is the only exposure change. The film lab default for a RAW file is +1.5 EV and
  contrast 15.
- Pointwise: halation, light spread and enlarger flare are zero, the lens flare is zero unless the
  caller sets `scene_flare` (a neutral addition per pixel), and the worker sends the pixels as
  images with fewer than 16 rows, for which the film lab applies no image-plane step. The
  development inhibition stays on as a point calculation.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
FILM_LAB = Path(os.environ.get("ALCEDO_FILM_LAB", r"D:\Projects\alcedo-film-lab"))
WORKER = REPO_ROOT / "scripts" / "film" / "film_worker.py"
JOB_ROOT = REPO_ROOT / "build" / "tmp" / "film_reference"

# Values of mvp_pipeline.RenderSettings that this module sets. The other values keep the defaults
# of the film lab.
POINTWISE_SETTINGS = {"halation_scale": 0.0, "layer_spread_scale": 0.0, "enlarger_flare": 0.0, "scene_flare": 0.0}
NO_GRADE_SETTINGS = {"contrast": 0.0, "saturation": 1.0}
SPATIAL_SETTINGS = ("halation_scale", "layer_spread_scale", "enlarger_flare")
# Values of film_preview.FilmOptions that have an image-plane effect or no form in the worker.
BLOCKED_FILM_OPTIONS = ("scatter_um", "halation", "adjacency_gain", "layer_spread_um", "mask_gamma", "negative_grade", "cinema_look")

last_record: dict | None = None  # the record of the last call: the settings and the options of the film lab


def film_lab_python() -> Path:
    venv = FILM_LAB / "build" / "tmp" / "p6" / "venv"
    path = venv / "Scripts" / "python.exe" if sys.platform == "win32" else venv / "bin" / "python"
    if not path.exists():
        raise FileNotFoundError(f"the Python of the film lab is not at {path}")
    return path


def srgb_decode(code: np.ndarray) -> np.ndarray:
    """Inverse of the piecewise sRGB curve of the film lab (fast_kernels.finish_display)."""
    code = np.asarray(code, dtype=np.float64)
    return np.where(code <= 12.92 * 0.0031308, code / 12.92, ((code + 0.055) / 1.055) ** 2.4)


def film_print(rgb_linear_ap1: np.ndarray, negative: str = "kodak_5207", print_material: str = "kodak_2383",
               exposure_ev: float = 0.0, *, return_stages: bool = False, **controls) -> np.ndarray | dict:
    """Scene-linear AP1, shape (..., 3), to display-linear Rec. 709 (D65), same shape, float64.

    controls: values of `mvp_pipeline.RenderSettings` of the film lab (for example `scene_light`,
    `display_white`, `gamut_compress`, `print_contrast`, `overexposure_stops`, `inhibition_scale`,
    `contrast`, `saturation`), and `film_options`, a dict of values of `film_preview.FilmOptions`
    that replace the options of the model (for example `{"surround_exponent": 1.0}` or
    `{"entry_gamut_compress": False}`).

    return_stages: returns a dict of arrays with the shape of the input:
    `display_linear` (the result), `display_linear_before_compression` (the print in linear
    Rec. 709 before the display gamut compression and the clip), `layer_log_exposure` (log10 lux
    seconds of the red, green and blue sensitive layer, on the axis of the characteristic curves),
    `negative_record` (the amounts of the cyan, magenta and yellow dye of the negative for the
    record 'dye_amount'), `negative_status_m` (the Status M density of the negative on the scale
    of the published curves), `graded_ap1` (the input after the exposure), and `record` (the
    settings of the film lab).
    """
    global last_record
    rgb = np.asarray(rgb_linear_ap1, dtype=np.float64)
    if rgb.shape[-1:] != (3,):
        raise ValueError(f"the last axis must have 3 values, not shape {rgb.shape}")
    controls = dict(controls)
    film_options = dict(controls.pop("film_options", {}))
    for name in SPATIAL_SETTINGS:
        if controls.get(name, 0.0) != 0.0:
            raise ValueError(f"{name} is an image-plane effect; film_print is a pointwise rendering")
    for name in BLOCKED_FILM_OPTIONS:
        if name in film_options:
            raise ValueError(f"film option {name} is not available in the pointwise rendering")
    if controls.get("method", "print") != "print":
        raise ValueError("film_print renders the method 'print' only")
    settings = {**NO_GRADE_SETTINGS, **POINTWISE_SETTINGS, **controls, "negative": negative, "print_material": print_material, "exposure_ev": float(exposure_ev)}

    job_dir = JOB_ROOT / f"job_{os.getpid()}_{uuid.uuid4().hex[:12]}"
    job_dir.mkdir(parents=True)
    try:
        np.save(job_dir / "input.npy", np.ascontiguousarray(rgb.reshape(-1, 3), dtype=np.float32))
        job = {"film_lab": str(FILM_LAB), "settings": settings, "film_options": film_options, "stages": bool(return_stages)}
        (job_dir / "job.json").write_text(json.dumps(job, indent=1) + "\n", encoding="utf-8", newline="\n")
        done = subprocess.run([str(film_lab_python()), "-I", str(WORKER), str(job_dir)], capture_output=True, text=True, cwd=str(FILM_LAB))
        if done.returncode != 0:
            raise RuntimeError(f"the film worker stopped with code {done.returncode}:\n{done.stdout}\n{done.stderr}")
        record = json.loads((job_dir / "record.json").read_text(encoding="utf-8"))
        record["worker_stdout"] = done.stdout.strip()
        display = srgb_decode(np.load(job_dir / "output.npy")).reshape(rgb.shape)
        last_record = record
        if not return_stages:
            return display
        result: dict = {"display_linear": display, "record": record}
        for name in record["stage_names"]:
            result[name] = np.load(job_dir / f"stage_{name}.npy").reshape(rgb.shape)
        return result
    finally:
        shutil.rmtree(job_dir, ignore_errors=True)
