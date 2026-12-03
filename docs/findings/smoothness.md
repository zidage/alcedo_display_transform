# Smoothness

## Current state

- The measure is the step change: the largest second difference of the Oklab position along a
  sweep of the input. The sweeps are smooth themselves: exposure ramps, hue circles, and purity
  radii of the Oklab chroma plane (2026-12-03).
- With the present defaults, the step change of ALDRT is 0.0033 on exposure, 0.0008 on hue, and
  0.00008 on purity. OpenDRT has 0.0038, 0.0004, and 0.0002. ALDRT is below OpenDRT on exposure
  and purity and above it on hue (2026-12-03, look defaults).
- The purer gamut edge (`gamut_power` 16 in place of 8) costs the most: with 8 the exposure number
  is 0.0018. The stronger roll-off (`rolloff` 1.9) lowers the hue number from 0.0014 to 0.0008
  and raises the exposure number from 0.0020 to 0.0033 (2026-12-03, look defaults).
- The gamut stage is now a cap on each display channel with no search; the step changes are the
  same (0.0032, 0.0008, 0.00008) and the final clamp changes no value (rendering.md, 2026-12-03,
  chroma noise).
- The piecewise forms of the first design had 0.0069, 0.0021, and 0.0013. Their sources were the
  pieces of the limits: the knee and the end of the gamut compression, the hard maximum of the
  display channels in the peak limiter, and the clip of saturated colours at the peak before their
  brilliance reached it (2026-12-03).
- All limits now use one function without a piece, `cap(x, L, n) = x / (1 + (x/L)^n)^(1/n)`, and
  the tone curve has the peak as its asymptote. The final clamp of the output changes no value on
  the sweeps (2026-12-03).
- The dye coupling is a source of smoothness, not of steps: without it the step change is 0.0038
  on exposure and 0.0036 on hue (2026-12-03).
- The output never equals the peak (SDR scene 23 gives 97.4 nits) (2026-12-03).
- The step change of the neutral ramp alone is 0.0006 for ALDRT, 0.0005 for ACES 2.0 and OpenDRT.
  This is the bend of the tone curve; it is the floor of the exposure number (2026-12-03).

## Entries

### 2026-12-03 Look defaults: cost in step change

- **Source**: `python scripts/smoothness/locate_steps.py` (`results/smoothness/step_sources.json`),
  `python scripts/smoothness/candidates.py "<parameters>"`, after the change of the defaults in
  rendering.md, 2026-12-03 "Softer coloured lights".
- **Result** (exposure / hue / purity):

  | Parameters | Exposure | Hue | Purity |
  | --- | --- | --- | --- |
  | Defaults before (gamut 8, distance 32, rolloff 1, no gamut flow) | 0.00108 | 0.00062 | 0.00005 |
  | Present defaults | 0.00325 | 0.00079 | 0.00008 |
  | Present, `gamut_power` 8 | 0.00176 | 0.00079 | 0.00006 |
  | Present, `gamut_power` 32 | 0.00542 | 0.00079 | 0.00012 |
  | Present, `rolloff` 1 | 0.00204 | 0.00138 | 0.00009 |
  | Present, `hue_flow_gamut` 0 | 0.00325 | 0.00079 | 0.00008 |
  | OpenDRT | 0.00382 | 0.00039 | 0.00020 |

  Final clamp on the sweeps by search steps: 8 steps 1.1e-3, 12 steps 1.7e-5, 16 steps 0.
  Ramps of `measure_ramps.py`: largest change of the step length 0.0027 (0.0010 before).
  NumPy time: 5.6 s for each megapixel.
- **Effect**: the statements of Current state that name "look defaults".

### 2026-12-03 Sources of the step changes and the smooth forms

- **Source**: `python scripts/smoothness/locate_steps.py`, `results/smoothness/step_sources.json`;
  `python scripts/smoothness/before_after.py`, `results/smoothness/before_after.json`;
  `python scripts/rendering/measure_ramps.py`. Sweeps, BT.2020 input, luminance 0.18 at stop 0:
  exposure (36 hues, 3 purities, -8 to +10 stops, 1/8 stop), hue (1440 samples of a circle at 3
  purities and 7 exposures from -4 to +8 stops), purity (400 samples from grey to the Oklab chroma
  0.26 for 36 hues and 7 exposures). The first run used sweeps of the HSV hexagon of BT.2020; their
  corners gave every transform a hue step of about 0.007, so the sweeps changed to circles.
- **Result**, largest step change on the same sweeps:

  | Transform | Exposure | Hue | Purity | Neutral ramp |
  | --- | --- | --- | --- | --- |
  | ALDRT, piecewise forms (commit 36d7048) | 0.0069 | 0.0021 | 0.0013 | 0.0015 |
  | ALDRT, smooth forms | 0.0014 | 0.0006 | 0.00005 | 0.0006 |
  | OpenDRT | 0.0038 | 0.0004 | 0.0002 | 0.0005 |
  | AgX (Sobotka) | 0.0016 | 0.0019 | 0.0015 | 0.0017 |
  | AgX (Blender) | 0.0073 | 0.0018 | 0.0009 | 0.0027 |
  | ACES 2.0 | 0.0106 | 0.0039 | 0.0014 | 0.0005 |

  99.9th percentile of the step change, exposure / hue / purity: ALDRT 0.0011 / 0.0001 / 0.00004;
  OpenDRT 0.0020 / 0.0001 / 0.00002.
- **Result**, sources. On the piecewise forms, a gamut threshold of 0.80 in place of 0.95 cut the
  exposure number from 0.0083 to 0.0036 (HSV sweeps): the gamut knee was the largest source. The
  peak limiter of the piecewise forms let the largest channel of a saturated colour pass the peak
  before the brilliance reached it; the final clamp then cut that channel.
- **Result**, one parameter changed on the smooth forms (exposure / hue / purity):

  | Change | Exposure | Hue | Purity |
  | --- | --- | --- | --- |
  | Default | 0.00138 | 0.00059 | 0.00005 |
  | `gamut_power` 4 | 0.00110 | 0.00045 | 0.00004 |
  | `gamut_power` 16 | 0.00241 | 0.00075 | 0.00008 |
  | `limiter_power` 8 | 0.00198 | 0.00058 | 0.00005 |
  | `norm_p` 8 | 0.00153 | 0.00063 | 0.00005 |
  | `norm_p` 32 | 0.00132 | 0.00058 | 0.00005 |
  | `gamut_iterations` 24 | 0.00137 | 0.00059 | 0.00005 |
  | `gamut_path` linear | 0.00139 | 0.00067 | 0.00005 |
  | `bezold_bruecke` 0 | 0.00124 | 0.00060 | 0.00005 |
  | `coupling` 0 | 0.00379 | 0.00361 | 0.00094 |

  The 8 search steps of the gamut stage are enough: 24 steps change nothing. The power of the
  brilliance norm is not a source.
- **Result**, ramps of `measure_ramps.py` (HSV ramps, the measure of rendering.md): the largest
  change of the step length is 0.0012 for ALDRT (0.0062 before), 0.0010 for OpenDRT. Mean Oklab
  chroma of ALDRT at grey 0.092 (0.096 before), at +3 stops 0.084 (0.088), at +6 stops 0.015.
  The nesting error of the tone curves stays 2e-16.
- **Result**, check by eye of the author of the prototype: `Sweep_sRGB_Linear_Half_Zip` now goes
  to white over a longer range, near OpenDRT; `red_xmas_rec709` is a little paler than with the
  piecewise forms.
- **Not measured**: steps across image space in photographs (noise, gradients of real skies);
  steps in the HDR output on these sweeps; a perceptual threshold for the step change.
- **Effect**: all statements of Current state.
