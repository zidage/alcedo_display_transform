# Brilliance norm

## Current state

- The gauge of the Rösch-MacAdam object colour solid is `G = Y / Y_limit(chromaticity)`: 1 for an
  optimal colour, below 1 for a colour that a surface can have, above 1 for a colour that only a
  light source can have. For chromaticities inside sRGB, the largest channel in the BT.2020 basis
  equals this gauge with an RMS error of 5 %. The luminance has an RMS error of 57 %
  (2026-12-03).
- ALDRT tone-maps the power mean with `p = 16` of the channels in the BT.2020 basis. Its RMS error
  is 6.8 % inside sRGB, 12.5 % inside P3, and 23.7 % inside BT.2020 (2026-12-03).
- A fitted weighted power norm in a free basis is not much better than the largest channel in
  BT.2020 (3.6 % against 5.0 % inside sRGB), because the gauge has an edge on the neutral axis,
  as the largest channel has (2026-12-03).
- The display primaries are below the solid: full sRGB red has the gauge 0.63. The peak limiter of
  the display stage handles this difference (2026-12-03).

## Entries

### 2026-12-03 Closed-form norms against the object colour solid

- **Source**: `python scripts/brilliance_norm/fit_solid_gauge.py` and
  `python scripts/brilliance_norm/power_mean_error.py`; `results/brilliance_norm/*.json`. Optimal
  colours: all band-pass and band-stop reflectances on a 2 nm grid under D65, CIE 1931 observer,
  thinned to an even cover of hue angle and Y. Error: RMS of `ln N` (N = 1 is exact).
- **Result** (RMS of ln N; region = chromaticities of the samples):

  | Norm | Inside sRGB | Inside P3 | Inside BT.2020 |
  | --- | --- | --- | --- |
  | Luminance Y | 0.573 | 0.627 | 0.729 |
  | Largest channel, sRGB basis | 0.208 | 0.208 | 0.244 |
  | Largest channel, P3 basis | 0.144 | 0.151 | 0.215 |
  | Largest channel, BT.2020 basis | 0.050 | 0.106 | 0.213 |
  | Largest channel, ACEScg basis | 0.051 | 0.110 | 0.218 |
  | Largest channel, rendering basis | 0.102 | 0.161 | 0.282 |
  | Power mean p = 16, BT.2020 basis | 0.068 | 0.125 | 0.237 |
  | Power mean p = 8, BT.2020 basis | 0.111 | 0.160 | 0.269 |
  | Fitted weighted power norm, free basis | 0.036 | 0.081 | 0.168 |

- **Not measured**: agreement with brightness matches of observers (Helmholtz-Kohlrausch data).
- **Effect**: the statements of Current state.
