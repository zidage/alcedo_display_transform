# Prior art and clean-room record

## Current state

- ALDRT is written from published colour science and from the mathematics in
  [the design](../design.md). No source code of OpenDRT was read for this lab, and no code of
  OpenDRT, darktable, or another GPL work is in this repository (2026-12-03).
- ACES 2.0 is used only as a comparison rendering, through the OpenColorIO 2.6 library
  (BSD-3-Clause). No ACES code is in this repository (2026-12-03).
- The code and the documents of this repository have the MIT licence. The test images of
  `data/Testing_Imagery` are not part of the repository.
- Three parts of ALDRT have a known relation to published work (2026-12-03):
  the hyperbola `a u / (u + b)` of the tone curve is the Michaelis-Menten and Naka-Rushton form,
  which ACES 2.0 and OpenDRT also use in their public descriptions; a tone curve on the largest and
  the smallest channel with the middle channel placed by hue is the principle of the
  hue-preserving RGB tone curve of the DNG specification; a distance compression relative to an
  achromatic value is the principle of the ACES Reference Gamut Compression. The ALDRT forms of
  these parts were derived in this lab.

## Entries

### 2026-12-03 Sources of the first design

- **Source**: concept-level public descriptions and published papers, from memory of the author of
  the prototype; no code was opened. ACES 2.0: Hellwig and Fairchild (2022) colour appearance
  model, a tone curve on the lightness correlate, chroma compression, gamut compression toward
  cusps of the display gamut with tables. OpenDRT: tone curve on a norm with RGB ratios kept,
  purity compression, HDR by a peak luminance parameter. Film: characteristic curves on log
  exposure, dye densities that add, coupling between layers.
- **Result**: the parts of ALDRT that the lab did not find in these descriptions are: the gauge of
  the object colour solid as the tone-mapped quantity; the fitted log-ratio basis as the hue model;
  the purity factor from the secant of the tone curve; the Bezold-Brücke shift as an opponent
  scaling under shoulder compression; the exact nesting of the tone curves of two displays. This
  is not a search of the literature or of patents.
- **Not done**: a patent search; a comparison with the OpenDRT rendering.
- **Effect**: the statements of Current state.
