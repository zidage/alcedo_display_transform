# Alcedo Display Transform (ALDRT)

Research lab for the output transform of [Alcedo Studio](https://github.com/zidage/AlcedoStudio):
scene-linear RGB to an SDR or HDR display. ALDRT is an independent design. It takes its structure
from film (densities, dye coupling) and its constants from psychophysical data.

- [docs/design.md](docs/design.md): the specification of the transform.
- [docs/plan.md](docs/plan.md): the goal, the constraints, and the steps.
- [docs/findings/](docs/findings/README.md): what the lab measured.

## The design in five statements

1. **Tone-map brilliance, not luminance.** The tone curve acts on a norm that approximates the
   gauge of the object colour solid: how near a colour is to the brightest surface of its
   chromaticity. The largest channel in BT.2020 has an error of 5 % against this gauge; the
   luminance has 57 %.
2. **Change purity in the density domain.** Purity is one factor on the log ratios of the channels,
   as a change of dye amounts in a film. In a basis that is fitted to constant-hue data, these
   paths keep the perceived hue as well as IPT (3.68 degrees against 3.56; Oklab 3.72).
3. **Couple purity to the tone curve as a dye layer does.** The factor is the secant of the tone
   curve between the smallest channel and the brilliance. Pale colours go to white early,
   saturated colours hold.
4. **Move the hue as a film print does** under shoulder compression: red lights go through yellow
   to white, blue and violet lights go through cyan. The attractors are measured on Kodak 5207
   printed on 2383.
5. **One family of tone curves.** The SDR tone curve is an exact closed-form map of the HDR tone
   curve, for each pair of displays.

No colour appearance model, table, search, or neighbourhood is in the pixel path. No stage has a piece or
a threshold: every limit is one smooth cap, and the step changes on exposure, hue, and purity
sweeps are level with OpenDRT or below it.

## Use

```
pip install numpy scipy colour-science colour-datasets opencv-python opencolorio
git clone --depth 1 https://github.com/sobotka/Testing_Imagery data/Testing_Imagery

python scripts/hue_paths/fit_log_opponent_basis.py
python scripts/hue_paths/fit_basis_with_gamut_margin.py
python scripts/brilliance_norm/fit_solid_gauge.py
python scripts/brilliance_norm/power_mean_error.py
python scripts/rendering/measure_ramps.py
python scripts/smoothness/locate_steps.py        # needs the comparison renderers
python scripts/comparison/build.py               # OpenDRT as a local library (needs g++)
python scripts/comparison/fetch_agx.py           # AgX OpenColorIO configs
python scripts/film/rolloff_study.py             # needs D:\Projects\alcedo-film-lab and its venv
python scripts/rendering/render_sheets.py        # ALDRT, film print, OpenDRT, ACES 2.0, AgX
python scripts/rendering/render_raw_sheets.py    # the same on camera RAW files
python scripts/rendering/measure_noise.py
```

```python
from aldrt import io, transform
p = transform.Params(display_primaries="DCI-P3", reference_white_nits=203, peak_nits=1000)
display_linear = transform.render(scene_rgb, io.input_matrix("ACEScg"), p)   # 1.0 = 203 nits
```

## Status

Research prototype (NumPy). The defaults are not reviewed. No GPU form exists.

## Licence

MIT. See [LICENSE](LICENSE). The repository holds no code of ACES, OpenDRT, or a GPL work; see
[docs/findings/prior_art.md](docs/findings/prior_art.md).
