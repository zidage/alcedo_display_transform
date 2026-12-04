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
- One point of the ALDRT defaults is open against OpenDRT: ALDRT is darker and has more contrast,
  at the level of ACES 2.0 (mid grey 0.100 against 0.124). It shows in every daylight sheet
  (2026-12-03, wide-gamut EXR and daylight RAW).
- The flare of a red light goes through orange to yellow-white in ALDRT, as in the film print;
  OpenDRT keeps it red (2026-12-03, wide-gamut EXR and daylight RAW). The pink skin under red light went with the hue flow
  (film.md, 2026-12-03). The early
  white of the colour sweep went with the clip point (smoothness.md, 2026-12-03).
- The 2499 DRT is not in the comparison: its only public form is an encrypted file with terms
  that prohibit the extraction of the source (2026-12-03, references).
- The tone curves of two displays nest exactly: the error of the closed-form map between the HDR
  and the SDR neutral scale is 2e-16 (2026-12-03).
- On the test images of `sobotka/Testing_Imagery`, a check by eye of the SDR sheets found the
  ALDRT rendering near the ACES 2.0 rendering for natural scenes, and smoother than ACES 2.0 for
  the blue beam of `Matas_Alexa_Mini_sample_BT709` (2026-12-03).
- The user reviewed the sheets and is on the whole satisfied with the look of the present defaults
  (2026-12-03, showcase).
- The display gamut stage caps each display channel alone. The chroma noise of dark saturated
  areas is then at the level of OpenDRT (0.0049 against 0.0047 on the wall of `red_xmas_rec709`);
  the path on the log ratios had 0.0083, and the straight line to grey turns deep blue to purple
  (2026-12-03, chroma noise).
- The NumPy prototype needs 1.7 s for each megapixel. No GPU form exists (2026-12-03, chroma
  noise).

## Entries

### 2026-12-03 Alcedo Studio default roll-off 1.28: skies

- **Source**: the user reviewed ALDRT in Alcedo Studio (product default look: +1.5 EV, RGB curve
  Cl. Digit, saturation +30) and found that skies go to white too fast, worst with Cl. Digit and
  better with the Kodak 2383 curve. Sweep of two Rec.709 sky colours (deep 0.10, 0.22, 0.62;
  pale 0.40, 0.55, 0.85) by exposure of Y through `transform.render`, after the product curve
  (per channel in ACEScc) and saturation (temporary script in the Alcedo session).
- **Result**: purity `(max - min) / max` of the deep sky on the display, at +2 and +3 stops of Y:
  Cl. Digit, `rolloff` 1.9, saturation 1.3: 0.26 and 0.04. Cl. Digit, 1.28, 1.3: 0.55 and 0.19,
  but the blue channel reaches 255 at +2 stops (the curve slope 1.8 stretches the log ratios).
  Cl. Digit with the shoulder of 2383, 1.28, 1.15: 0.61 and 0.29. The sky goes to white about
  1 stop later.
- **Effect**: Alcedo Studio defaults `rolloff` 1.28 (the lab keeps 1.9), import saturation +15,
  and Cl. Digit with the shoulder of 2383 (Alcedo `tone_curve_preset_study.md`, section 4.6).
  The coloured lights of the entry "Softer coloured lights" keep more purity at 1.28 than at
  the 1.9 chosen there. Current state: unchanged, since the lab defaults stay.

### 2026-12-03 Showcase stage photo and the review of the user

- **Source**: `python scripts/rendering/render_raw_sheets.py showcase`
  (`showcase/DSC_7169.NEF` of the Alcedo Studio sample set: a guitar player under blue stage light;
  31 % of the pixels are outside sRGB). The user reviewed the sheets of this day.
- **Result**, check by eye of the author of the prototype: ALDRT is near OpenDRT. The background is
  a deep blue, the skin under the blue light has no magenta part, the lit edge of the hand goes to
  a cyan white, and the guitar keeps its cream colour. ACES 2.0 turns the face and the hand
  magenta. ALDRT has a little more contrast than OpenDRT.
- **Result**, the user: the look is on the whole satisfactory at this state (commit 1b1be17 and
  this entry).
- **Effect**: Current state, the statement on the review.

### 2026-12-03 Wide-gamut EXR files and daylight RAW files

- **Source**: `python scripts/rendering/render_sheets.py` with `AWGv4/B002C016_220405_B09C.00796.exr`
  (linear ARRI Wide Gamut 4) and `EGamut/AAD_Filmlight_EGamut.exr` (linear FilmLight E-Gamut);
  `python scripts/rendering/render_raw_sheets.py` with 13 daylight RAW files of the Alcedo Studio
  sample set (`daylight`, `landscape`, `plant`, `portrait`, `street`). Sheets of six tiles. Check by
  eye of the author of the prototype on 2 EXR sheets and 5 RAW sheets
  (`daylight/5897833591`, `daylight/8471933047`, `portrait/P1031603`, `plant/_DSC0237`,
  `landscape/_DSC0726`); the other 8 RAW sheets were rendered and not viewed.
- **Result**, `AWGv4` (a diver with a red light): no artefact. The flare of the red light goes
  through orange to a yellow-white core in ALDRT, as in the film print; in OpenDRT it stays red
  with a smaller pink-white core. The lit face is red in both.
- **Result**, `EGamut` (colour charts in a white tent): the colours are near OpenDRT and ACES 2.0.
  The white tent is a little darker in ALDRT than in OpenDRT.
- **Result**, daylight RAW files: no artefact and no hue defect seen. In each viewed sheet ALDRT
  is near ACES 2.0 in brightness and contrast, and darker with more contrast than OpenDRT and AgX.
  Mid grey on the neutral scale: ALDRT 0.100, OpenDRT 0.124 (display-linear); scene 1.0: ALDRT
  0.46, OpenDRT 0.52.
- **Not done**: a review by the user; a change of `mid_grey_out` or `contrast`.
- **Effect**: Current state, the statement on the open point against OpenDRT.

### 2026-12-03 Chroma noise and the per-channel gamut cap

- **Source**: the user saw green noise in `red_xmas_rec709`. `python scripts/rendering/measure_noise.py`
  (`results/rendering/noise.json`): flat patches with sensor noise, Oklab of the rendering minus a
  9 x 9 box mean, RMS on L and on the chroma plane. `python scripts/rendering/render_raw_sheets.py`:
  9 camera RAW files of the Alcedo Studio sample set (artificial light, night, blue clipping)
  through LibRaw to scene-linear BT.2020.
- **Result**, RMS of the chroma noise (a, b):

  | Patch | ALDRT, log path | ALDRT, linear path | ALDRT, channel cap | OpenDRT | ACES 2.0 |
  | --- | --- | --- | --- | --- | --- |
  | `red_xmas` wall | 0.0083 | 0.0060 | 0.0049 | 0.0047 | 0.0083 |
  | `red_xmas` jacket | 0.0132 | 0.0112 | 0.0112 | 0.0115 | 0.0149 |
  | `red_xmas` cheek | 0.0046 | 0.0040 | 0.0036 | 0.0033 | 0.0056 |
  | `blue_bar` ceiling | 0.0142 | 0.0142 | 0.0143 | 0.0149 | 0.0197 |
  | `DSC_0454` wall | 0.0019 | 0.0009 | 0.0006 | 0.0008 | 0.0018 |

  The hue flow was not the source: without it the log path has 0.0080 on the wall.
- **Result**, cause. The log path solves one purity scale `s` for all log ratios. A colour far
  outside the gamut has `s` near 0.4, and a small channel `e` becomes `e^s`: its noise grows, and
  the noise of the most negative channel moves `s` and through it the other channels.
- **Result**, the other paths by eye: the linear path turns the deep blue of
  `DSC_0454_BT709_linear` to purple, also with `hue_flow_gamut` 2.5. The channel cap gives a
  saturated blue bottle near OpenDRT, a red-orange skin in `red_xmas_rec709`, and a soft beam in
  `Matas_Alexa_Mini_sample_BT709`.
- **Result**, numbers with the channel cap: step change 0.0032 / 0.0008 / 0.00008 (no change);
  final clamp 0 on the sweeps; NumPy time 1.7 s for each megapixel (5.6 s with the search).
  Camera RAW sheets by eye (`artificial_lights/3754960364`, `artificial_lights/1853211847`,
  `night/4928099113`): no defect seen; ALDRT has a little more contrast than OpenDRT.
- **Not done**: `night/DSC_4182.NEF` (the LibRaw of rawpy does not read it); the other 6 RAW sheets
  were rendered but not viewed; `AWGv4` and `EGamut` EXR files.
- **Effect**: default `gamut_path` "channel". Current state: the noise statement, the time, and the
  statement on the gamut path.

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
