"""Checks of references.film_reference.film_print (Kodak 5207 printed on Kodak 2383).

Run: python scripts/film/check_film_reference.py

Prints:
- the settings of the film lab for the render;
- the neutral scale: input greys 0.18 * 2^k, k = -8..+8, to display-linear R, G, B;
- the mid grey with the RAW defaults of the film lab (+1.5 EV, contrast 15);
- the pointwise check: a list of random colours and the same list in another order give the same
  value per colour (comparison: largest absolute difference of display-linear values, limit 0);
- the smallest and the largest output of random saturated AP1 colours over +-8 stops;
- the run time of 1 megapixel;
and writes the film render of data/Testing_Imagery/DSC_0454_BT709_linear.exr at 960 pixels to
build/tmp/film_reference/DSC_0454_film.png (sRGB code).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from aldrt import colorimetry as cm  # noqa: E402
from references import film_reference as fr  # noqa: E402
from aldrt import io as lab_io  # noqa: E402

IMAGE = REPO_ROOT / "data" / "Testing_Imagery" / "DSC_0454_BT709_linear.exr"
IMAGE_OUT = REPO_ROOT / "build" / "tmp" / "film_reference" / "DSC_0454_film.png"
LUMA_709 = np.array([0.2126, 0.7152, 0.0722])
REPORTED_SETTINGS = ("negative", "print_material", "method", "scene_light", "spectral_prior", "foliage", "exposure_ev", "contrast", "saturation",
                     "stock_character", "overexposure_stops", "inhibition_scale", "layer_spread_scale", "halation_scale", "scene_flare",
                     "print_grey_shift", "print_contrast", "print_flash", "enlarger_flare", "viewing_flare", "print_timing", "display_white", "gamut_compress")
REPORTED_OPTIONS = ("display_white", "surround_exponent", "print_midscale_status_a", "midscale_log_h", "viewing_cct_k", "printer_lamp", "printer_filter",
                    "grey_anchor", "balance_light", "scene_light", "neutral_printing", "print_slope_match", "entry_gamut_compress", "gamut_compress",
                    "gamut_threshold", "gamut_limit", "gamut_power", "negative_dye_basis", "negative_record", "light_spectra", "interlayer_gain",
                    "inhibition_total", "inhibition_image", "inhibition_cross_share", "scatter_um", "halation", "adjacency_gain", "layer_spread_um",
                    "enlarger_flare", "mask_gamma", "negative_grade", "cinema_look", "uv_smooth")


def srgb_encode(linear: np.ndarray) -> np.ndarray:
    x = np.clip(linear, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def saturated_colours(count: int, rng: np.random.Generator) -> np.ndarray:
    """AP1 colours on the boundary of AP1 (one channel 0, one channel 1, one random), each with a random scale of 0.18 * 2^(-8..+8)."""
    rgb = np.empty((count, 3))
    order = np.argsort(rng.random((count, 3)), axis=1)
    rows = np.arange(count)
    rgb[rows, order[:, 0]] = 1.0
    rgb[rows, order[:, 1]] = rng.random(count)
    rgb[rows, order[:, 2]] = 0.0
    return rgb * (0.18 * 2.0 ** rng.uniform(-8.0, 8.0, count))[:, None]


def main() -> int:
    rng = np.random.default_rng(20261203)

    stops = np.arange(-8, 9)
    greys = 0.18 * 2.0 ** stops
    stages = fr.film_print(np.repeat(greys[:, None], 3, axis=1), return_stages=True)
    record = stages["record"]
    print("film lab settings (mvp_pipeline.RenderSettings):")
    for name in REPORTED_SETTINGS:
        print(f"  {name} = {record['settings'][name]}")
    print("film lab options of the model (film_preview.FilmOptions):")
    for name in REPORTED_OPTIONS:
        print(f"  {name} = {record['film_options'][name]}")
    print(f"viewing light {record['viewing_light']}; display white {record['display_white']}; Y of the clear print / Y of the perfect reflector = {record['clear_print_luminance_share_of_reflector']:.4f}")
    print(f"print table counts {record['print_table_counts']}")

    print("\nneutral scale, exposure_ev = 0 (stops from 0.18, input, display-linear R G B, Y; layer log10 H; negative Status M):")
    neutral = stages["display_linear"]
    for k, grey, out, log_h, status_m in zip(stops, greys, neutral, stages["layer_log_exposure"], stages["negative_status_m"]):
        print(f"  {k:+3d}  {grey:10.6f}  {out[0]:.5f} {out[1]:.5f} {out[2]:.5f}  Y {out @ LUMA_709:.5f}   logH {log_h[0]:+.3f} {log_h[1]:+.3f} {log_h[2]:+.3f}   M {status_m[0]:.3f} {status_m[1]:.3f} {status_m[2]:.3f}")
    print(f"  mid grey exposure of the negative (12.5 / ISO lux seconds): log10 H = {record['midscale_log_h']:.4f}")

    grey = np.full((1, 3), 0.18)
    raw_default = fr.film_print(grey, exposure_ev=1.5, contrast=15.0)[0]
    plus = fr.film_print(grey, exposure_ev=1.5)[0]
    print("\nmid grey 0.18 with other entries:")
    print(f"  exposure_ev 1.5, contrast 0 : {np.round(plus, 5).tolist()}  Y {plus @ LUMA_709:.5f}")
    print(f"  exposure_ev 1.5, contrast 15 (RAW defaults of the film lab): {np.round(raw_default, 5).tolist()}  Y {raw_default @ LUMA_709:.5f}")

    colours = saturated_colours(200_000, rng)
    first = fr.film_print(colours)
    order = rng.permutation(len(colours))
    second = fr.film_print(colours[order])
    difference = float(np.abs(second - first[order]).max())
    print(f"\npointwise check: {len(colours)} random saturated AP1 colours, rendered in two orders; largest absolute difference {difference:.3e} (limit 0): {'pass' if difference == 0.0 else 'FAIL'}")
    print(f"saturated AP1 colours over +-8 stops: output min {first.min(axis=0).round(6).tolist()}, max {first.max(axis=0).round(6).tolist()}, finite {bool(np.isfinite(first).all())}")
    print(f"  render counts of the film lab: {fr.last_record['render_counts']}")

    megapixel = saturated_colours(1_000_000, rng).reshape(1000, 1000, 3)
    start = time.perf_counter()
    fr.film_print(megapixel)
    wall = time.perf_counter() - start
    timing = fr.last_record
    print(f"\nrun time of 1 megapixel: {wall:.1f} s in total (import {timing['import_s']} s, model {timing['model_s']} s, render {timing['render_s']} s in the worker)")

    rec709 = lab_io.read_exr(IMAGE, max_side=960)
    to_ap1 = np.linalg.inv(cm.space_matrix_d65("ACEScg")) @ cm.space_matrix_d65("sRGB")
    start = time.perf_counter()
    film = fr.film_print(rec709 @ to_ap1.T)
    lab_io.write_png(IMAGE_OUT, srgb_encode(film))
    print(f"\n{IMAGE.name}: {rec709.shape[1]} x {rec709.shape[0]}, input Y median {np.median(rec709 @ LUMA_709):.4f}, film render in {time.perf_counter() - start:.1f} s -> {IMAGE_OUT}")
    print(f"  output min {film.min(axis=(0, 1)).round(5).tolist()}, max {film.max(axis=(0, 1)).round(5).tolist()}, mean {film.mean(axis=(0, 1)).round(5).tolist()}")
    return 0 if difference == 0.0 else 1


if __name__ == "__main__":
    sys.exit(main())
