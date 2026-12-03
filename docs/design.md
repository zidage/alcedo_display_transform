# ALDRT design

ALDRT (Alcedo Display Transform) changes scene-linear RGB into display-linear RGB for an SDR or an
HDR display. This file is the specification of the prototype in `aldrt/transform.py`. The
measurements that support each statement are in [findings](findings/README.md).

## Principles

ALDRT has five principles. Each one is one closed-form stage.

| Principle | Source | Stage |
| --- | --- | --- |
| Tone-map brilliance, not luminance | Gauge of the Rösch-MacAdam object colour solid; Evans (brilliance, zero grey content); Helmholtz-Kohlrausch effect | 2 |
| Change purity in the density domain | Film: dye densities add, so a purity change is one factor on the log ratios of the channels | 3 |
| Couple purity to the tone curve | Film: the dye amount of a layer follows the slope of its characteristic curve | 3 |
| Move the hue as a film print does | Film print (5207 on 2383): under shoulder compression, hues go to yellow and to cyan-blue. The Bezold-Brücke effect has the same yellow | 3b |
| One family of tone curves for all displays | Möbius maps are closed under composition | 2 |
| No piece and no threshold in a stage | Each limit is the same smooth cap; a kink of a stage is a visible band in a gradient | 1, 4 |

ALDRT has no colour appearance model in the pixel path, no table, no search, and no
neighbourhood: every stage is a closed form. The perceptual data is in the constants: the rendering basis comes from a fit to
constant-hue data.

## Symbols

| Symbol | Meaning |
| --- | --- |
| `x` | scene-linear input RGB, neutral = equal channels, mid grey = 0.18 |
| `R` | RGB in the rendering basis |
| `N` | brilliance of the scene colour |
| `N'` | brilliance of the display colour, 1.0 = reference white |
| `h` | headroom: peak luminance / reference white luminance (1 for SDR) |
| `rho_i` | ratio `R_i / N` |
| `c_i` | log ratio `ln rho_i` |
| `k` | purity factor on the log ratios |
| `d` | display-linear RGB in the display primaries |

## Stage 0: bases

All bases have the white D65, and the neutral axis of the input stays neutral.

- **Rendering basis** (ratios): primaries xy `(0.7967, 0.2906)`, `(0.0239, 1.1994)`,
  `(0.1186, -0.0793)`. It is the basis whose log-ratio plane has the best hue constancy on the
  data of Hung and Berns and of Ebner and Fairchild, with BT.2020 inside at a ratio margin of 0.05.
- **Norm basis** (brilliance): BT.2020. The largest channel in this basis reproduces the gauge of
  the object colour solid with an RMS error of 5 % for chromaticities inside sRGB.

## The smooth cap

Every limit of ALDRT uses one function. It is the compression curve of the ACES Reference Gamut
Compression with the threshold 0, which is also a p-norm soft minimum of `x` and `L`:

```
cap(x, L, n) = x / (1 + (x / L)^n)^(1/n)        x >= 0
```

It has the slope 1 at 0, stays below `min(x, L)`, and tends to `L`. It has no threshold and no
piece, so it is smooth to every order. The power `n` sets how near the function stays to
`min(x, L)`. The transform has no `if`, no clamp that changes a value, and no hard maximum of
channels in the path of a colour; the largest channel is always a power norm.

## Stage 1: reach

A colour outside the rendering basis has a negative channel. With `top = max(R)`, the distance of
a channel is `dist_i = (top - R_i) / top`, and the new distance is `cap(dist_i, 0.995, 32)`. Each
channel is then at least 0.005 of the largest channel, so all log ratios are finite. A BT.2020
primary (distance 0.95) changes its distance by 0.7 %.

## Stage 2: brilliance and tone

```
N  = ( mean_i ( B_i ^ p ) ) ^ (1/p)        B = R in the norm basis, p = 16
u  = (N / 0.18) ^ g                        g = contrast (1.20)
N' = a u / (u + b)
```

`N` equals the grey value on the neutral axis and tends to the largest channel for a saturated
colour. `a` and `b` come from two conditions: mid grey goes to `mid_grey_out` (0.10), and the
asymptote is the peak: `a = h`, `b = h / mid_grey_out - 1`. The curve has no clip point. For SDR,
the scene value 5.76 (5 stops above mid grey) gives 0.877 of the peak, and 46 gives 0.989.

The curve is a hyperbola in `u`. Hyperbolas through the origin are Möbius maps and are closed under
composition. For two displays 1 (lower peak) and 2 (higher peak) with the same `g`:

```
T1 = C(T2),   C(y) = A y / (y + B),   A = a1 b2 / (b2 - b1),   B = a2 b1 / (b2 - b1)
```

The SDR rendering of a neutral is thus an exact closed-form tone map of the HDR rendering. A gain
map between the two renderings is a closed form of `N'`.

For `h -> infinity` the curve tends to `0.10 (N / 0.18)^g`: a scene-linear image with the contrast
`g`.

## Stage 3: purity in the density domain

A purity change multiplies all log ratios by `k`: `rho_i -> rho_i ^ k`. In a film, this is a change
of the dye amounts. The colour moves on a ray of the log-ratio plane, which is a line of constant
perceived hue to the accuracy of the fit. A larger `k` makes the smaller channels smaller and
keeps the brilliance: the colour gets denser, not lighter.

The factor follows the tone curve as the dye of a film layer does. In a film, each layer has the
tone curve of its own exposure, and the ratio of two layers changes by the slope of the logarithm
of the curve between the two exposures. ALDRT takes this slope once, between the smallest channel
and `N`, and uses it for all channels:

```
depth  = ln( N / smooth_min(R) )
secant = 1 - ( ln(u + b) - ln(u e^(-g depth) + b) ) / (g depth)
k      = purity * secant ^ rolloff          purity = 1.28, rolloff = 1.9
```

With `rolloff = 1` the factor is that of a film layer. The default 1.9 takes purity from the
highlights earlier, which gives softer coloured lights; at mid grey the factor is 1.05.

For a colour near the neutral axis, `secant = 1 - N'/a`: the purity factor is the part of the
range that is not used. For a deep colour the secant is larger, so saturated colours keep their
purity longer than pale colours. The smallest channel gets the value that a tone curve on each
channel gives; the middle channel keeps the hue.

### Stage 3b: hue flow

Under shoulder compression, the hue of a film print moves toward two attractors: yellow (the
direction of 575 nm light) and cyan-blue (near 490 nm). ALDRT applies this movement as a rotation
in the log-ratio plane. The angle `theta` of a colour is measured from the yellow axis toward
green. The shift field has four zeros `z`: the attractors at 0 and 138 degrees and the repellers
at 70 and 222 degrees:

```
field(theta) = G * product_i sin( (theta - z_i) / 2 )          G = 180 degrees
w            = 1 - (1 - t^2)^hue_flow * q^hue_flow_gamut       t = N'/h, hue_flow = 0.80, hue_flow_gamut = 0.7
shift        = w * field(theta) * r^2 / (r^2 + 0.15^2)         r = radius of the log ratios
```

`q = cap(D0, 1, n) / D0` is the part of the purity that the display gamut stage will keep, from
the gamut distance `D0` of the colour before the hue flow. A colour far outside the display gamut
thus takes the hue flow at every exposure: a deep blue light renders blue, not violet.

The rotation by `shift` keeps the radius. Because `w <= 1` and `theta + field(theta)` rises with
`theta`, a colour does not pass its attractor and two hues do not change their order. The factor
with `r` takes the shift to zero at the neutral axis, so the stage is smooth there.

Red and orange lights go through yellow to white. Blue and violet lights go through cyan to white.
Yellow and cyan-blue keep their hue. The zeros and the gain are set from the measured film
([film.md](findings/film.md)).

The output of the stage is `R' = N' rho'/brilliance(rho')`: the display colour has the brilliance
`N'` exactly.

## Stage 4: display gamut and peak

With the grey `G = N'` of equal brilliance, the distance of a display channel below the grey is
`D_i = (G - d_i)/G`. A channel is negative when `D_i > 1`. Each channel alone takes the cap:

```
d_i = G (1 - cap(D_i, 1, 16))        for D_i > 0;   a channel above the grey is not changed
```

The new distance is below 1, so no channel is negative. A channel on the gamut edge (`D_i = 1`)
goes to 0.958 and a channel far outside to within 1 % of the edge. A colour far outside the
display gamut goes to the nearest edge or primary of the display: a deep blue light becomes the
blue of the display.

A channel depends on no other channel. Sensor noise in one channel thus stays in that channel and
is compressed by the cap. A common purity scale on the log ratios (`gamut_path = "log"`, the
earlier default) keeps the hue of the rendering basis, but it raises small noisy channels by a
power below 1 and doubles the chroma noise of dark saturated areas; it also needs a search. A
straight line to the grey (`gamut_path = "linear"`) turns deep blue to purple.

**Peak limiter.** The largest display channel of a saturated colour is above its brilliance by
the excess `E` (the 64-norm of the positive `(d_i - G)/G`). The room below the peak is
`h/G - 1`. The colour keeps the part `phi = cap(room / E, 1, 4)` of its excess: it is scaled by
`(1 + E phi) / (1 + E)`. Because `phi <= room / E`, the largest channel stays below the peak. A
neutral has `E = 0` and is not changed.

## Parameters

| Parameter | Default | Function |
| --- | --- | --- |
| `reference_white_nits`, `peak_nits` | 100, 100 | Display. HDR: 203 and the peak of the display |
| `display_primaries` | sRGB | Primaries of the output |
| `mid_grey_out` | 0.10 | Display-relative output of scene 0.18 |
| `contrast` | 1.20 | Slope of the tone curve below the shoulder |
| `purity` | 1.28 | Purity factor before the coupling; 1.05 at mid grey |
| `rolloff` | 1.9 | Power on the dye coupling: a larger value takes purity from the highlights earlier |
| `coupling` | 1.0 | Part of the dye coupling that is applied |
| `hue_flow` | 0.80 | Rate of the hue flow under shoulder compression; 0 keeps the hue |
| `hue_flow_gamut` | 0.7 | Rate of the hue flow from the purity that the display gamut removes |
| `hue_flow_zeros_deg` | 0, 70, 138, 222 | Attractors (first and third) and repellers of the hue flow |
| `norm_p` | 16 | Power of the brilliance norm |
| `gamut_power` | 16 | Power of the gamut cap: a larger value keeps more purity at the gamut edge and gives a sharper bend |
| `limiter_power`, `reach_power` | 4, 32 | Powers of the caps of the peak limiter and of the reach |

## Sources of the parts

ALDRT uses published mathematics for several parts. The complete list, and the parts that the lab
did not find elsewhere, are in [prior_art.md](findings/prior_art.md).

| Part | Source |
| --- | --- |
| Tone curve `a u / (u + b)` | Naka and Rushton (1966); the Hill equation |
| Norm near the largest channel | maxRGB tone mapping (ITU-R BT.2390, SMPTE ST 2094-40); Evans (1974) |
| Smooth cap; distance of a channel to an achromatic value (stages 1 and 4) | ACES Reference Gamut Compression |
| Exponent on the ratios to a norm, linked to the tone curve | Schlick (1994); Tumblin and Turk (1999); Mantiuk et al. (2009) |
| Middle channel placed by hue between the largest and the smallest | Hue-preserving RGB tone curve of the Adobe DNG SDK |
| Primaries chosen for hue constancy; log-ratio chromaticity | ROMM RGB (Spaulding et al. 2000); Berens and Finlayson (2000) |
| Hues at 575 nm and 505 nm as the axes of the log-ratio plane | Purdy (1931) |
| Mid grey 0.10; reference white 203 nits | ACES 2.0 documentation; ITU-R BT.2408 |

## Known limits

- The display gamut stage uses 16 search steps for each pixel; with 8 steps the final clamp changes
  values by up to 0.001. The other stages are closed forms.
- The transform has no inverse form.
- The purity factor does not change with the luminance of the display. The Hunt effect predicts a
  lower factor for a brighter display.
- The tone curve has no separate toe control.
- The output never equals the peak. Scene values above 5 stops over mid grey use the last 12 % of
  the SDR range.
