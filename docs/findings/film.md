# Film print as a reference

## Current state

- The reference is the film lab of Alcedo Studio (`D:\Projects\alcedo-film-lab`, MIT): Kodak
  VISION3 250D (5207) printed on Kodak 2383, run for each pixel alone with halation, light spread,
  and flare off. `references/film_reference.py` calls it. At -0.351 EV its mid grey has the luminance
  0.10, the mid grey of ALDRT (2026-12-03).
- In the highlights, the purity factor of the film falls as the dye coupling of ALDRT predicts.
  For a blue ramp from +2 to +6 stops the film has 0.99, 0.57, 0.32, 0.18, 0.09 and ALDRT has
  0.79, 0.56, 0.34, 0.18, 0.09 with `rolloff` 1 (2026-12-03). The default `rolloff` is now 1.9
  from a review of coloured lights: ALDRT then leaves the film in the highlights (blue: 0.33,
  0.13, 0.04 at +2, +3, +4 stops) (rendering.md, 2026-12-03, softer coloured lights).
- Below the shoulder, the film has a larger purity factor than ALDRT, and the factor depends on
  the hue: 1.5 to 2.1 for blue and cyan, 1.4 to 1.8 for red, 1.15 for yellow, against 0.9 to 1.1
  for ALDRT. In the shadows the factor of the film falls again. ALDRT does not copy these two
  properties: they are the look of this stock, and a film look is a separate module of Alcedo
  Studio (2026-12-03).
- The hue of the film moves toward two attractors as the exposure rises: yellow (the direction of
  575 nm light) and cyan-blue (near 490 nm). Reds go to yellow by up to 31 degrees; blues and
  violets go to cyan by 20 to 42 degrees. The first hue stage of ALDRT had the attractors yellow
  and 462 nm, on one straight axis, and moved blues toward violet. This was the cause of the violet
  blue of `DSC_0454_BT709_linear` in the highlights (2026-12-03).
- The hue stage of ALDRT is now a flow with the attractors of the film: zeros at 0, 70, 138, and
  222 degrees of the log-ratio plane. Its angle changes agree with the film in direction for all
  12 measured hues and are 50 to 90 % of the film in size (2026-12-03).
- The film render of `DSC_0454_BT709_linear` has contour artefacts on the blue wall. They come
  from the tables of the film lab for colours far outside its range, not from film
  (2026-12-03).

## Entries

### 2026-12-03 Roll-off of 5207 on 2383 in the coordinates of ALDRT

- **Source**: `python scripts/film/check_film_reference.py`; `python scripts/film/rolloff_study.py`
  (`results/film/rolloff_curves.json`, strips and plots in `results/film/images/`);
  `python scripts/film/logplane_study.py` (`results/film/logplane_film.json`). Film settings: the
  defaults of the print method of the film lab, with `halation_scale`, `layer_spread_scale`,
  `enlarger_flare`, `scene_flare` at 0, contrast 0, saturation 1; development inhibition on;
  display white = the clear print. The log-plane study reads the film before its display gamut
  compression. Inputs: 24 hues at half of the Oklab chroma 0.26, luminance 0.18 at stop 0.
- **Result**, purity factor k (output radius / input radius of the log ratios) by stop, -4 to +8:

  | Input angle | Rendering | -4 | -2 | 0 | +2 | +3 | +4 | +5 | +6 | +8 |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | 327 (red) | Film | 1.01 | 1.78 | 1.45 | 0.63 | 0.39 | 0.23 | 0.12 | 0.06 | 0.03 |
  | 327 (red) | ALDRT | 1.10 | 1.08 | 0.99 | 0.67 | 0.43 | 0.23 | 0.11 | 0.05 | 0.01 |
  | 1 (yellow) | Film | 0.31 | 0.82 | 1.15 | 1.08 | 0.92 | 0.70 | 0.47 | 0.29 | 0.09 |
  | 1 (yellow) | ALDRT | 0.92 | 0.92 | 0.90 | 0.79 | 0.65 | 0.44 | 0.25 | 0.13 | 0.03 |
  | 122 (green) | Film | 0.19 | 0.96 | 1.41 | 0.78 | 0.47 | 0.29 | 0.18 | 0.09 | 0.02 |
  | 122 (green) | ALDRT | 1.13 | 1.11 | 1.04 | 0.74 | 0.49 | 0.26 | 0.12 | 0.05 | 0.01 |
  | 176 (blue) | Film | 1.11 | 2.07 | 1.53 | 0.57 | 0.32 | 0.18 | 0.09 | 0.03 | 0.02 |
  | 176 (blue) | ALDRT | 1.12 | 1.09 | 0.95 | 0.56 | 0.34 | 0.18 | 0.09 | 0.04 | 0.01 |

  The film keeps yellow longer than ALDRT (0.47 against 0.25 at +5 stops).
- **Result**, change of the angle in the log-ratio plane (degrees, positive = from yellow toward
  green), at +2 / +4 / +6 stops:

  | Input angle | Film | ALDRT, first hue stage | ALDRT, hue flow | OpenDRT |
  | --- | --- | --- | --- | --- |
  | 293 (magenta-red) | 3 / 19 / - | 0 / 2 / - | 10 / 29 / 41 | 4 / 13 / - |
  | 327 (red) | 11 / 22 / 29 | 2 / 8 / 15 | 7 / 19 / 27 | 9 / 17 / 25 |
  | 347 (orange) | 8 / 14 / 17 | 1 / 4 / 7 | 2 / 7 / 10 | 6 / 11 / 16 |
  | 1 (yellow) | 1 / 6 / 5 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 4 / 6 |
  | 122 (green) | 9 / 1 / 3 | 1 / 4 / 10 | 1 / 3 / 5 | 3 / -4 / -9 |
  | 160 (480 nm) | -10 / -16 / -22 | 2 / 6 / 11 | -3 / -8 / -11 | -5 / -7 / -9 |
  | 176 (465 nm) | -12 / -23 / -42 | 1 / 2 / 3 | -5 / -12 / -16 | -8 / -11 / -12 |
  | 199 (violet-blue) | -6 / -23 / - | -3 / -8 / -12 | -4 / -10 / -13 | -9 / -12 / - |

  Angles of spectral light in the plane: 575 nm 0, 550 nm 47, 505 nm 109, 490 nm 139, 480 nm 155,
  465 nm 175, 620 nm 316, 590 nm 337.
- **Result**, `DSC_0454_BT709_linear`, check by eye of the author of the prototype: with the hue
  flow the lamp shade and the bright parts of the tin go to a cyan white, as in OpenDRT and ACES
  2.0. The wall keeps a blue with a violet part, as in the film and in AgX; OpenDRT and ACES 2.0
  show it bluer. The patches with hard borders on the wall are in every rendering: they are in
  the input, which has negative values there. `red_xmas_rec709`: the skin under red light is now
  orange-red, near the film and OpenDRT. `Sweep_sRGB_Linear_Half_Zip`: red goes through orange and
  blue through cyan to white, as in the film and OpenDRT.
- **Result**, smoothness with the hue flow (smoothness.md measure): exposure 0.0011, hue 0.0006,
  purity 0.00005; no change.
- **Not done**: other stocks; the film without development inhibition; a fit of the zeros and of
  the gain of the flow to the film (they are set by hand from the table); the patches of the wall.
- **Effect**: all statements of Current state.
