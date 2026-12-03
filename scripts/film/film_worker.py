"""Worker of references.film_reference: renders a list of AP1 pixels through the print method of alcedo-film-lab.

Run it with the Python of the virtual environment of the film lab (build/tmp/p6/venv), not with the
Python of this repository:

    python -I film_worker.py JOB_DIR

Input (in JOB_DIR): `job.json` and `input.npy`, scene-linear AP1 pixels, shape (N, 3), float32.
Output (in JOB_DIR): `output.npy`, sRGB display code of the film lab, shape (N, 3), float32;
`record.json`, the settings and the options of the model; with `"stages": true` in the job also
`stage_<name>.npy`.

Fields of `job.json`:
- `film_lab`: the path of the alcedo-film-lab checkout.
- `settings`: values of `mvp_pipeline.RenderSettings` (negative, print_material, exposure_ev, ...).
- `film_options`: values of `film_preview.FilmOptions` that replace the result of
  `mvp_pipeline.film_options(settings)`.
- `stages`: true to write the intermediate values.

The render is pointwise. The pixels go to the model as images of ROWS rows. The film lab applies
no image-plane step to an image with fewer than 16 rows (its rule
'no_image_plane_steps_on_ramps'), and the development inhibition then runs as a point
calculation. The caller also sets the spatial controls to zero.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict, fields, replace
from pathlib import Path

import numpy as np

ROWS = 15  # fewer than 16: the film lab applies no image-plane step
COLUMNS = 1 << 16  # pixels of one image: ROWS * COLUMNS
STAGE_BLOCK = 1 << 15  # pixels of one block of the spectral Status M reading


def to_images(pixels: np.ndarray):
    """Blocks of the pixel list as images (ROWS, columns, 3). The last image is padded with 0.18."""
    block = ROWS * COLUMNS
    for start in range(0, len(pixels), block):
        part = pixels[start:start + block]
        columns = -(-len(part) // ROWS)
        image = np.full((ROWS * columns, 3), 0.18, dtype=np.float32)
        image[:len(part)] = part
        yield start, len(part), image.reshape(ROWS, columns, 3)


def jsonable(value):
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def main() -> int:
    job_dir = Path(sys.argv[1])
    job = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
    film_lab = Path(job["film_lab"])
    sys.path.insert(0, str(film_lab / "scripts" / "poc" / "p6_mvp_gui"))
    start_import = time.perf_counter()
    import mvp_pipeline as mp

    fp = mp.fp
    fk = fp.fk
    import_s = time.perf_counter() - start_import

    settings = replace(mp.RenderSettings(), method="print", **job["settings"])
    settings.validate()
    options = mp.film_options(settings)
    tuple_fields = {f.name for f in fields(fp.FilmOptions) if isinstance(getattr(options, f.name), tuple)}
    overrides = {k: tuple(v) if k in tuple_fields and isinstance(v, list) else v for k, v in job.get("film_options", {}).items()}
    options = replace(options, **overrides)
    if options.mask_gamma or options.negative_grade or options.cinema_look:
        raise ValueError("the worker has no form of rules contrast_mask, negative_show_grade and print_cinema_look")

    start_model = time.perf_counter()
    model = fp.FilmPreview(options)
    model_s = time.perf_counter() - start_model

    pixels = np.ascontiguousarray(np.load(job_dir / "input.npy"), dtype=np.float32)
    if pixels.ndim != 2 or pixels.shape[1] != 3:
        raise ValueError(f"input.npy must have the shape (N, 3), not {pixels.shape}")
    if not np.isfinite(pixels).all():
        raise FloatingPointError("the input has values that are not finite")
    count = len(pixels)
    stages = bool(job.get("stages"))
    output = np.empty((count, 3), dtype=np.float32)
    stage_names = ("graded_ap1", "layer_log_exposure", "negative_record", "negative_status_m", "display_linear_before_compression")
    stage = {name: np.empty((count, 3), dtype=np.float64) for name in stage_names} if stages else {}
    totals: dict[str, int] = {}
    criterion = np.asarray(model.film.negative_criterion_log_h, dtype=np.float64)

    start_render = time.perf_counter()
    for start, length, image in to_images(pixels):
        # The same order as mvp_pipeline.Pipeline.render_array: the grade of the product, then the model.
        graded = np.ascontiguousarray(fk.product_grade(image, float(settings.exposure_ev), float(settings.contrast), float(settings.saturation)), dtype=np.float32)
        code, stats = model.render(graded)
        output[start:start + length] = np.asarray(code, dtype=np.float32).reshape(-1, 3)[:length]
        for key, value in stats.items():
            if isinstance(value, (int, np.integer)):
                totals[key] = totals.get(key, 0) + int(value)
        if stages:
            # The stages of FilmPreview.render, one more time, to keep the values between them.
            entry = fp.reference_gamut_compress(graded) if options.entry_gamut_compress else graded
            q = model._image_layer_exposure(entry)[0]
            record = model.negative_image(graded)[0]
            linear = fk.print_display(record, model._print_f32, model._grid_start, model._grid_step, model.xyz_to_display)
            stage["graded_ap1"][start:start + length] = graded.reshape(-1, 3)[:length]
            stage["layer_log_exposure"][start:start + length] = (criterion + np.log10(np.maximum(q.astype(np.float64), 1e-30))).reshape(-1, 3)[:length]
            flat_record = record.astype(np.float64).reshape(-1, 3)[:length]
            stage["negative_record"][start:start + length] = flat_record
            for block in range(0, length, STAGE_BLOCK):
                stage["negative_status_m"][start + block:start + block + STAGE_BLOCK] = model.record_to_status_m(flat_record[block:block + STAGE_BLOCK])
            stage["display_linear_before_compression"][start:start + length] = linear.astype(np.float64).reshape(-1, 3)[:length]
    render_s = time.perf_counter() - start_render
    if not np.isfinite(output).all():
        raise FloatingPointError("the output has values that are not finite")
    if count and "pixels" in totals:
        totals["pixels_with_padding"] = totals.pop("pixels")

    np.save(job_dir / "output.npy", output)
    for name, values in stage.items():
        np.save(job_dir / f"stage_{name}.npy", values)

    film = model.film
    clear = model.print_dmin_xyz()
    reflector = film.white_xyz()
    record = {
        "settings": asdict(settings),
        "film_options": asdict(options),
        "output_encoding": "sRGB code of fast_kernels.finish_display (piecewise sRGB curve, clip to 0..1)",
        "negative_record": options.negative_record,
        "stage_names": list(stage_names) if stages else [],
        "display_white": options.display_white,
        "viewing_light": str(film.viewing_name),
        "xyz_perfect_reflector": reflector,
        "xyz_clear_print": clear,
        "xyz_print_of_densest_negative": model.paper_white,
        "clear_print_luminance_share_of_reflector": float(clear[1] / reflector[1]),
        "xyz_to_display": model.xyz_to_display,
        "layer_gain": model.layer_gain,
        "negative_criterion_log_h": criterion,
        "midscale_log_h": float(options.midscale_log_h),
        "negative_curve_log_h_range": [[float(c.log_h[0]), float(c.log_h[-1])] for c in model.negative_curves],
        "print_table_counts": model.table_counts,
        "inhibition": None if model.inhibition is None else {"k": model.inhibition["k"], "k_image": model.inhibition["k_image"]},
        "render_counts": totals,
        "rows_per_image": ROWS,
        "pixels": count,
        "import_s": round(import_s, 3),
        "model_s": round(model_s, 3),
        "render_s": round(render_s, 3),
    }
    (job_dir / "record.json").write_text(json.dumps(jsonable(record), indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
