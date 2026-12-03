# Hue paths

## Current state

- A purity change on the log ratios of an RGB basis moves a colour on a ray of the log-ratio plane.
  With a fitted basis, these rays agree with constant perceived hue as well as IPT and better than
  Oklab, CAM16-UCS, and straight lines in chromaticity (2026-12-03, first entry).
- The rendering basis of ALDRT has the primaries xy `(0.7967, 0.2906)`, `(0.0239, 1.1994)`,
  `(0.1186, -0.0793)` and the white D65. It holds BT.2020 with a ratio margin of 0.05 and has a hue
  spread of 3.68 degrees (2026-12-03, second entry).
- A basis that holds only the data has a spread of 3.50 degrees, but the blue primary of sRGB is
  on its edge, and blue lights render violet. The margin is necessary (2026-12-03, second entry).

## Entries

### 2026-12-03 Basis with a gamut margin

- **Source**: `python scripts/hue_paths/fit_basis_with_gamut_margin.py`,
  `results/hue_paths/basis_with_gamut_margin.json`. Margin = smallest ratio of a channel to the
  largest channel over the primaries of the gamut.
- **Result** (hue spread in degrees, all loci):

  | Condition | Spread | Margin sRGB | Margin P3 | Margin BT.2020 |
  | --- | --- | --- | --- | --- |
  | P3 margin 0.05 | 3.59 | 0.051 | 0.050 | -0.053 |
  | BT.2020 margin 0.02 | 3.70 | 0.083 | 0.080 | 0.020 |
  | BT.2020 margin 0.05 | 3.68 | 0.100 | 0.078 | 0.050 |
  | BT.2020 margin 0.10 | 3.73 | 0.146 | 0.117 | 0.100 |
  | BT.2020 margin 0.15 | 3.84 | 0.193 | 0.159 | 0.150 |

  With the basis of the first entry, the sRGB blue primary has the red ratio -0.012. The reach
  stage raised the red channel, and the image `blue_bar_709` rendered violet (check by eye).
- **Effect**: the rendering basis of Current state.

### 2026-12-03 Hue constancy of the log-ratio plane

- **Source**: `python scripts/hue_paths/fit_log_opponent_basis.py`,
  `results/hue_paths/log_opponent_hue_constancy.json`. Data: Hung and Berns (1995), constant and
  variable lightness, and Ebner and Fairchild (1998), from `colour-datasets`, adapted to D65 with
  CAT16. Metric: RMS deviation of the hue angle in each locus, weighted by the radius, then RMS
  over the loci.
- **Result** (degrees):

  | Chroma plane | All | Hung-Berns CL | Hung-Berns VL | Ebner-Fairchild |
  | --- | --- | --- | --- | --- |
  | Straight lines in u'v' | 4.75 | 2.68 | 7.19 | 3.39 |
  | CIELAB | 5.01 | 3.74 | 7.11 | 3.71 |
  | CAM16-UCS | 5.07 | 3.52 | 7.42 | 3.57 |
  | ICtCp | 4.22 | 2.08 | 6.40 | 3.18 |
  | Jzazbz | 3.78 | 1.81 | 5.82 | 2.71 |
  | Oklab | 3.72 | 1.90 | 5.68 | 2.69 |
  | IPT | 3.56 | 1.85 | 5.40 | 2.62 |
  | Log ratios, sRGB basis | 7.09 | 6.38 | 8.03 | 6.83 |
  | Log ratios, BT.2020 basis | 4.44 | 3.92 | 5.69 | 3.60 |
  | Log ratios, ACEScg basis | 4.35 | 3.71 | 5.72 | 3.46 |
  | Log ratios, fitted basis | 3.50 | 2.11 | 5.02 | 2.84 |

  The fit gave the same primaries from two start points:
  `(0.98, 0.2834)`, `(0.2057, 0.763)`, `(0.1508, 0.0238)`.
- **Not measured**: data beyond the gamut of the CRT displays of the two studies.
- **Effect**: the first statement of Current state.
