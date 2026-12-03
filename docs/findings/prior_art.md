# Prior art and clean-room record

## Current state

- ALDRT is written from published colour science and from the mathematics in
  [the design](../design.md). No source code of OpenDRT was read for this lab, and no code of
  OpenDRT, darktable, or another GPL work is in this repository (2026-12-03).
- ACES 2.0 is used only as a comparison rendering, through the OpenColorIO 2.6 library
  (BSD-3-Clause). No ACES code is in this repository (2026-12-03).
- OpenDRT and AgX are comparison renderings that run as black boxes. An isolated agent built the
  glue code in `scripts/comparison/`, `aldrt/third_party_baselines.py`, and `aldrt/agx_baseline.py`
  and reported only the interface. The author of ALDRT did not read the third-party files. The
  third-party files are in `data/third_party/` and are not in the repository
  (2026-12-03, comparison renderers).
- The film lab of Alcedo Studio (MIT, with film data of `spectral_film_lut`, MIT) is a measured
  reference: ALDRT reads its renderings through `aldrt/film_reference.py` and holds no code or data
  of it (film.md, 2026-12-03).
- The 2499 DRT has no usable public source: only an encrypted file, with terms that prohibit the
  extraction of the source (2026-12-03, comparison renderers).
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

### 2026-12-03 Comparison renderers

- **Source**: `python scripts/comparison/build.py` and `python scripts/comparison/fetch_agx.py`;
  the reports of the two agents that built them.
- **Result**:

  | Transform | Origin | Version | Licence | Form of use |
  | --- | --- | --- | --- | --- |
  | OpenDRT | `alcedo_studio/src/config/DRTs/OpenDRT.dctl` of Alcedo Studio | v1.1.0, SHA-256 `645ba897...` | GPL-3.0 | DCTL compiled without a change into a local library |
  | AgX | `https://github.com/sobotka/AgX` | commit `a66ad4b` | none stated | OpenColorIO config |
  | AgX of Blender | `projects.blender.org/blender/blender`, `release/datafiles/colormanagement` | tag v4.5.0 | Blender is GPL; the config names a licence file that is not in the tree | OpenColorIO config |
  | 2499 DRT | `https://github.com/JuanPabloZambrano/DCTL`, `2499_DRT` | 1.2.3, commit `88b5fbc` | own terms of use, no source | not usable |

  The glue code holds the names of the DCTL options that select the input and the output, and no
  third-party algorithm text.
- **Not done**: a rendering of the 2499 DRT. Its terms permit a LUT for personal use, which needs
  DaVinci Resolve.
- **Effect**: the two statements of Current state that name "comparison renderers".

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
