# Rendering

## Current state

- On 108 exposure ramps from -8 to +10 stops, the SDR and the HDR output of ALDRT stay in the
  range of the display, and the luminance never decreases with exposure (2026-12-03).
- The largest change of the Oklab step between neighbour samples of a ramp is 0.0062 for ALDRT and
  0.0095 for ACES 2.0 (2026-12-03).
- The hue of ALDRT moves more than the hue of ACES 2.0 above mid grey: 6.9 degrees RMS in Oklab
  with the Bezold-Brücke shift, 3.4 degrees without it, 1.9 degrees for ACES 2.0. The shift is
  the designed part of this movement (2026-12-03).
- The tone curves of two displays nest exactly: the error of the closed-form map between the HDR
  and the SDR neutral scale is 2e-16 (2026-12-03).
- On the test images of `sobotka/Testing_Imagery`, a check by eye of the SDR sheets found the
  ALDRT rendering near the ACES 2.0 rendering for natural scenes, and smoother for the blue beam of
  `Matas_Alexa_Mini_sample_BT709`. The user has not reviewed the sheets (2026-12-03).
- The gamut path on the log ratios is necessary for deep red light: the straight line to grey
  turned the faces of `red_xmas_rec709` pink (2026-12-03).
- The NumPy prototype needs 3.3 s for each megapixel with the log-ratio gamut path and 0.9 s with
  the straight path. No GPU form exists (2026-12-03).

## Entries

### 2026-12-03 First renderings and ramp numbers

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
