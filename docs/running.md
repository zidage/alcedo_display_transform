# Running the lab

## Packages

```
pip install numpy scipy matplotlib colour-science colour-datasets opencv-python opencolorio rawpy
```

## Layout

| Path | Content |
| --- | --- |
| `aldrt/` | The transform (`transform.py`), colorimetry helpers, image input and output |
| `references/` | Comparison renderings: ACES 2.0, OpenDRT, AgX, the film print; a package separate from ALDRT |
| `scripts/<category>/` | The experiments |
| `results/<category>/` | Text results (committed); `results/**/images/` stays local |
| `data/` | Test images and third-party programs (local only) |
| `docs/` | Design, plan, findings, and the images of the README |

## Data and comparison renderers

```
git clone --depth 1 https://github.com/sobotka/Testing_Imagery data/Testing_Imagery
python scripts/comparison/build.py        # OpenDRT as a local library; needs g++ and the DCTL of Alcedo Studio
python scripts/comparison/fetch_agx.py    # the two AgX OpenColorIO configs
```

The film print needs the film lab at `D:\Projects\alcedo-film-lab` with its virtual environment
(or the path in the environment variable `ALCEDO_FILM_LAB`). The camera RAW sheets need the sample
set of Alcedo Studio.

## Experiments

| Command | Result |
| --- | --- |
| `python scripts/hue_paths/fit_log_opponent_basis.py` | Hue constancy of log-ratio paths; the fitted basis |
| `python scripts/hue_paths/fit_basis_with_gamut_margin.py` | The rendering basis with BT.2020 inside |
| `python scripts/brilliance_norm/fit_solid_gauge.py` | Norms against the object colour solid |
| `python scripts/brilliance_norm/power_mean_error.py` | Error of the power mean by basis and power |
| `python scripts/rendering/measure_ramps.py` | Range, monotonic luminance, hue drift, chroma, tone nesting |
| `python scripts/smoothness/locate_steps.py` | Step changes on exposure, hue, and purity sweeps |
| `python scripts/smoothness/candidates.py "key=value;..."` | Step changes of a parameter set |
| `python scripts/rendering/measure_noise.py` | Chroma noise on flat dark patches |
| `python scripts/film/rolloff_study.py` | The film print against ALDRT by exposure |
| `python scripts/film/logplane_study.py` | Purity factor and hue angle of the film in ALDRT coordinates |
| `python scripts/rendering/render_sheets.py [filter]` | Sheets of six renderings of the test images |
| `python scripts/rendering/render_raw_sheets.py [filter]` | The same for camera RAW files |
| `python scripts/rendering/export_doc_images.py` | The images of the README |
