# Rendering

## Current state

- On 108 exposure ramps from -8 to +10 stops, the SDR and the HDR output of ALDRT stay in the
  range of the display, and the luminance never decreases with exposure (2026-12-03).
- Smoothness has its own file: [smoothness.md](smoothness.md). With the smooth forms, ALDRT is
  level with OpenDRT on the ramps of this file (0.0012 against 0.0010) (smoothness.md,
  2026-12-03).
- Hue movement above mid grey, RMS in Oklab: ACES 2.0 1.9 degrees, ALDRT without the
  hue stage 3.4, AgX (Blender) 5.9, ALDRT 6.9, AgX (Sobotka) 7.5, OpenDRT 12.0, measured with the
  first hue stage (2026-12-03, references). The hue flow that replaced it follows the film
  (film.md, 2026-12-03).
- ALDRT has less chroma at +3 stops than OpenDRT and AgX (0.058 against 0.072 and 0.066) and goes
  to white earlier than all of them (0.003 at +6 stops against 0.020 to 0.025): the roll-off of
  purity is stronger since the review of coloured lights (2026-12-03, softer coloured lights).
- The neutral scale has no clip point: SDR scene 0.18 gives 10.0 nits, 2.88 gives 75.6, 23 gives
  97.4; HDR (white 203, peak 1000) 0.18 gives 20.3, 2.88 gives 366, 23 gives 875
  (smoothness.md, 2026-12-03).
- Blue lights far outside the display gamut render as a saturated blue with less than 2 % of red
  and green, near OpenDRT (2026-12-03, softer coloured lights).
- By eye, one point of the ALDRT defaults is open against OpenDRT: the image has more contrast
  and darker skin (2026-12-03, references). The pink skin under red light went with the hue flow
  (film.md, 2026-12-03). The early
  white of the colour sweep went with the clip point (smoothness.md, 2026-12-03).
- The 2499 DRT is not in the comparison: its only public form is an encrypted file with terms
  that prohibit the extraction of the source (2026-12-03, references).
- The tone curves of two displays nest exactly: the error of the closed-form map between the HDR
  and the SDR neutral scale is 2e-16 (2026-12-03).
- On the test images of `sobotka/Testing_Imagery`, a check by eye of the SDR sheets found the
  ALDRT rendering near the ACES 2.0 rendering for natural scenes, and smoother than ACES 2.0 for
  the blue beam of `Matas_Alexa_Mini_sample_BT709`. The user has not reviewed the sheets
  (2026-12-03).
- The gamut path on the log ratios is necessary for deep red light: the straight line to grey
  turned the faces of `red_xmas_rec709` pink (2026-12-03).
- The NumPy prototype needs 3.3 s for each megapixel with the log-ratio gamut path and 0.9 s with
  the straight path. No GPU form exists (2026-12-03).

## Entries

### 2026-12-03 Softer coloured lights

- **Source**: the user reviewed the sheets and named two defects: the bottle highlights of
  `DSC_0454_BT709_linear` have a roll-off that is too weak and less soft than OpenDRT, and stage
  lights need the same check. Crops of `DSC_0454_BT709_linear`, `Matas_Alexa_Mini_sample_BT709`,
  `blue_bar_709`, `red_xmas_rec709` beside OpenDRT (temporary script); pixel values of the bottle.
- **Result**, cause 1, purity at the gamut edge. A paper label under the blue lamp
  (input Rec.709 -0.038, -0.077, 0.437): OpenDRT gives display (0, 0, 0.219), the film
  (0.014, 0.011, 0.201), ALDRT before (0.006, 0.014, 0.239). The 2 to 6 % of red and green doubled
  the luminance of the blue (0.029 against 0.016) and made it grey-violet. The source was the gamut
  cap with power 8 and the 32-norm of two channels at the edge. With power 16 and the 64-norm the
  label is (0.000, 0.015, 0.239) with the gamut flow.
- **Result**, cause 2, hue of colours far outside the display gamut. The hue flow acted only near
  the shoulder, so a deep blue at low exposure kept its violet part. `hue_flow_gamut` 0.7 moves
  such a colour by the purity that the gamut stage removes. A value of 2.0 turned the wall teal.
- **Result**, cause 3, purity in the highlights. `rolloff` 1.6, 1.9, and 2.2 with `purity` 1.25,
  1.28, and 1.3 were compared by eye: 1.9 gives the beam of `Matas_Alexa_Mini_sample_BT709` a pale,
  soft form near OpenDRT; 2.2 makes the skin of `red_xmas_rec709` pale; `hue_flow` 1.1 makes that
  skin yellow, 0.8 keeps it orange-red.
- **Result**, numbers on the ramps after the change: mean Oklab chroma at grey 0.093, at +3 stops
  0.058 (0.084 before; OpenDRT 0.072), at +6 stops 0.003.
- **Not done**: a review by the user of the new sheets; `AWGv4` and `EGamut` test images; HDR.
  The Martini label of `DSC_0454_BT709_linear` is still a little more violet and has more local
  contrast than in OpenDRT.
- **Effect**: defaults `gamut_power` 16, `distance_p` 64, `gamut_iterations` 16, `rolloff` 1.9,
  `purity` 1.28, `hue_flow` 0.8, `hue_flow_gamut` 0.7. Current state: the statement on chroma and
  the statement on open points against OpenDRT.

### 2026-12-03 References: OpenDRT and AgX

- **Source**: `python scripts/rendering/measure_ramps.py`, `results/rendering/ramp_metrics.json`;
  `python scripts/rendering/render_sheets.py`, sheets of four tiles (ALDRT, ACES 2.0, OpenDRT, AgX
  of Blender). References, all as black boxes, SDR Rec.709: OpenDRT v1.1.0 (the DCTL file of
  Alcedo Studio compiled without a change, default presets, input linear Rec.709, display preset
  `srgb`, decoded with the power 2.2); AgX of `sobotka/AgX` commit `a66ad4b` (view AgX, decoded with
  the power 2.2); AgX of Blender v4.5.0 (display sRGB, view AgX, decoded with the sRGB function).
  The ramps have BT.2020 colours, so OpenDRT and AgX get negative Rec.709 values for the pure
  ramps.
- **Result**, ramps:

  | Number | ALDRT | ACES 2.0 | OpenDRT | AgX (Blender) | AgX (Sobotka) |
  | --- | --- | --- | --- | --- | --- |
  | Luminance decreases | 0 | 0 | 0 | 0 (largest 6e-8) | 0 |
  | Largest Oklab step | 0.0176 | 0.0195 | 0.0192 | 0.0171 | 0.0142 |
  | Largest step change | 0.0062 | 0.0095 | 0.0010 | 0.0054 | 0.0014 |
  | Hue drift, all (deg) | 5.22 | 1.56 | 9.50 | 4.55 | 7.25 |
  | Hue drift above grey (deg) | 6.89 | 1.92 | 12.00 | 5.95 | 7.51 |
  | Mean Oklab chroma at grey | 0.096 | 0.100 | 0.094 | 0.100 | 0.081 |
  | Mean Oklab chroma at +3 stops | 0.088 | 0.097 | 0.072 | 0.066 | 0.058 |
  | Mean Oklab chroma at +6 stops | 0.015 | 0.025 | 0.020 | 0.025 | 0.017 |

  Neutral scale of OpenDRT (default preset): scene 0 gives the code value 0.020, not 0.
- **Result**, checks by eye of the author of the prototype:
  - `red_xmas_rec709`: skin under red light is orange-red in OpenDRT, deep red in ACES 2.0, red
    with a pink part in ALDRT, pink and pale in AgX.
  - `Matas_Alexa_Mini_sample_BT709`: the blue beam is violet and saturated in ALDRT, has a hard
    edge in ACES 2.0, is blue and soft in OpenDRT, and pale in AgX.
  - `Sweep_sRGB_Linear_Half_Zip`: ALDRT is white from about +8 stops, OpenDRT from about +11; the
    upper rows of OpenDRT go through a warm white. The blue row of ALDRT and of OpenDRT has no
    hard band; the blue row of ACES 2.0 has one.
  - `alexa_BT_709`: ALDRT has the most contrast and the darkest skin of the four.
- **2499 DRT**: `https://github.com/JuanPabloZambrano/DCTL`, folder `2499_DRT`, commit `88b5fbc`,
  version 1.2.3. The transform exists only as an encrypted `.dctle` file. Its terms of use prohibit
  the extraction of the source and permit LUTs for personal use. No rendering was made.
- **Not done**: the HDR outputs of OpenDRT; a review by the user.
- **Effect**: the statements of Current state that name "references".

### 2026-12-03 First renderings and ramp numbers

The ACES 2.0 comparison of this entry is kept; the entry "References" adds OpenDRT and AgX.

- **Source**: `python scripts/rendering/measure_ramps.py`, `results/rendering/ramp_metrics.json`;
  `python scripts/rendering/render_sheets.py`, sheets in `results/rendering/images/` (not
  committed; left ALDRT, right ACES 2.0 SDR 100 nits Rec.709 of OpenColorIO 2.6.0).
- **Result**, ramps (36 hue directions, 3 purities, BT.2020 input, steps of 1/8 stop):

  | Number | ALDRT SDR sRGB | ALDRT, no hue shift | ALDRT HDR 1000 nits P3 | ACES 2.0 SDR sRGB |
  | --- | --- | --- | --- | --- |
  | Output range | 0 to 1 | 0 to 1 | 0 to 4.926 | 0 to 1 |
  | Luminance decreases | 0 | 0 | 0 | 0 |
  | Largest Oklab step | 0.0176 | 0.0175 | 0.0180 | 0.0195 |
  | Largest step change | 0.0062 | 0.0059 | 0.0057 | 0.0095 |
  | Hue drift above grey (deg) | 6.89 | 3.36 | 5.81 | 1.92 |
  | Hue drift below grey (deg) | 0.80 | 0.20 | 0.13 | 0.32 |
  | Mean Oklab chroma at grey | 0.096 | 0.096 | 0.066 | 0.100 |
  | Mean Oklab chroma at +3 stops | 0.088 | 0.097 | 0.116 | 0.097 |
  | Mean Oklab chroma at +6 stops | 0.015 | 0.023 | 0.060 | 0.025 |

  Neutral scale (scene value to nits): SDR 0.18 to 10.0, 0.72 to 37.4, 2.88 to 77.9, 23 to 100.
  HDR (white 203, peak 1000) 0.18 to 20.3, 0.72 to 98.8, 2.88 to 370, 23 to 900.
- **Result**, checks by eye of the author of the prototype on SDR sheets:
  - `red_xmas_rec709`: first form (basis without margin, straight gamut path) pink and pale; final
    form deep red, no hard areas.
  - `blue_bar_709`: first form violet; final form blue.
  - `Matas_Alexa_Mini_sample_BT709`: the blue beam has a hard edge in ACES 2.0 and none in ALDRT.
  - `alexa_BT_709`, `lakeside_2k`: near ACES 2.0; ALDRT has a little more contrast.
  - `sphere_light_sweep_red_yellow`: the bright cores are paler in ALDRT than in ACES 2.0.
- **Not done**: a view of the HDR output on an HDR display; RAW files of the Alcedo Studio sample
  set; a review by the user; a comparison with OpenDRT.
- **Effect**: the statements of Current state.
