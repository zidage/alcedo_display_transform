# Prior art, originality, and licences

## Current state

### What the originality claim rests on

- The claim is non-similarity, not non-exposure. The owner of this repository maintains ports of
  OpenDRT (GPL-3.0) in the Alcedo Studio repository. In the work on ALDRT, no OpenDRT source was
  opened by the author of the transform: the third-party transforms ran as black boxes that
  separate agents built, and those agents reported the interface only (2026-12-03, comparison
  renderers).
- A separate reviewer compared `aldrt/transform.py` and the design stage by stage with the OpenDRT
  v1.1.0 DCTL and with other public work. It found no copied code, table, constant, or comment
  text in the committed files, and no ALDRT formula that is identical to an OpenDRT formula
  (2026-12-03, originality review).
- No third-party file was ever committed. The only licence text in the repository is its own MIT
  file. OpenDRT, AgX, and the film lab load at run time from `data/third_party/` or from another
  repository, through the package `references/`, which is not part of ALDRT and is not to be
  ported or shipped (2026-12-03, originality review).

### What ALDRT shares with published work

These parts are published mathematics or public concepts. ALDRT uses them and cites them; it does
not claim them (2026-12-03, originality review).

| Part of ALDRT | Published source |
| --- | --- |
| Architecture: a norm, the ratios to it, a tone curve on the norm, purity loss and hue shift from the tone value, then the display gamut | Public concept, also in the public descriptions of OpenDRT; no stage has its formula |
| Tone curve `a u / (u + b)` with `u = (N/0.18)^g` | Naka and Rushton (1966); the Hill equation. ACES 2.0, OpenDRT, and darktable use curves of the same family |
| The tone-mapped norm near the largest channel | maxRGB tone mapping of ITU-R BT.2390 and SMPTE ST 2094-40; Evans (1974), brilliance; Heckaman and Fairchild, G0 |
| The smooth cap `x / (1 + (x/L)^n)^(1/n)`; the distance of a channel to an achromatic value, compressed and put back (stages 1 and 4) | ACES Reference Gamut Compression (Academy licence): the curve is its compression curve with the threshold 0, and the structure is the same; also a p-norm soft minimum |
| Purity as one exponent on the ratios to a norm, linked to the contrast of the tone curve | Schlick (1994); Tumblin and Turk (1999); Mantiuk, Mantiuk, Tomaszewska, and Heidrich (2009), "Color correction for tone mapping" |
| The smallest channel takes the value of a tone curve on each channel, the middle channel keeps the hue | Hue-preserving RGB tone curve of the reference code of the Adobe DNG SDK |
| RGB primaries chosen so that a tone operation keeps the hue; log-ratio chromaticity | ROMM RGB (Spaulding, Woolfe, and Giorgianni 2000); Berens and Finlayson (2000); IPT and Oklab use the same hue data |
| Hues that an intensity change leaves in place (575 nm, 505 nm) | Purdy (1931), Bezold-Brücke effect |
| Hue movement of reds through yellow and blues through cyan under compression | Known behaviour of a tone curve on each channel and of film prints |
| Mid grey at 10 nits of a 100 nit peak; HDR reference white 203 nits | ACES 2.0 documentation; ITU-R BT.2408 |
| sRGB and PQ encodings; optimal colours; false-position search | IEC 61966-2-1; SMPTE ST 2084; Schrödinger, Rösch, MacAdam; Dowell and Jarratt (1971) |

### What the lab did not find in published work

Each statement is "not found by the lab and by the reviewer", not a search of the literature or
of patents (2026-12-03, originality review).

- The measurement that the largest channel in BT.2020 follows the gauge of the object colour solid
  within 5 %, as the reason for the norm.
- A fit of RGB primaries to the loci of Hung and Berns and of Ebner and Fairchild for log-ratio
  purity paths.
- The closed form of the purity exponent: the secant of the logarithm of the tone curve between
  the smallest channel and the norm.
- The hue flow as an explicit field with attractors and repellers, with the attractors measured on
  a film print.
- The statement that the tone curves of two displays nest exactly for a neutral, with the map in
  closed form.

### Licences of what the lab uses

- Code and documents of this repository: MIT. The values in `results/film/` and the zeros of the
  hue flow come from renderings of the film lab of Alcedo Studio (MIT, same owner; film data of
  `spectral_film_lut`, MIT) (film.md, 2026-12-03).
- Python packages: colour-science and colour-datasets (BSD-3-Clause), NumPy and SciPy
  (BSD-3-Clause), OpenCV (Apache-2.0), OpenColorIO (BSD-3-Clause), rawpy (MIT) with LibRaw
  (LGPL-2.1 or CDDL). None is in the repository.
- Hue data: Hung and Berns (1995) and Ebner and Fairchild (1998), as distributed by
  colour-datasets from Zenodo. The fitted primaries are a result of the lab; the data is not in the
  repository.
- Comparison transforms, run only: OpenDRT v1.1.0 (GPL-3.0); AgX of `sobotka/AgX` (no licence
  stated); AgX of Blender v4.5.0 (Blender is GPL; the config names a licence file that is not in
  the tree); ACES 2.0 through OpenColorIO. The 2499 DRT is not used: it exists only as an
  encrypted file with terms that prohibit the extraction of the source.
- Test images: `sobotka/Testing_Imagery` states no licence. The sheets in `docs/images/` show
  renderings of four of its images and of two photos of the Alcedo Studio sample set; see
  [the credits](../images/CREDITS.md).

## Entries

### 2026-12-03 Originality review

- **Source**: a separate reviewer agent with access to the third-party sources. It compared the
  committed files with the OpenDRT v1.1.0 DCTL, the ACES Reference Gamut Compression v1.3.1 CTL,
  `sigmoid.c` of darktable, the AgX configs, and the film lab; searched the committed files and the
  Git history for foreign licence text and for 479 distinctive literals of the third-party files;
  and judged the novelty statements. It reported kinds of overlap only, no third-party internals.
- **Result**: no copied or closely derived code, table, constant, or comment text. No ALDRT
  formula identical to an OpenDRT v1.1.0 formula. Literal matches: the D65 x coordinate and the
  BT.709 luminance weights (standards). Glue code: only the names of options and of colour spaces
  that the black boxes need. Git history: no third-party file in any commit.
- **Result**, corrections that the review asked for and that this commit makes: the claim rests on
  non-similarity; the cap and the distance structure cite the ACES Reference Gamut Compression;
  the exponent on ratios cites Mantiuk et al. (2009), Schlick, and Tumblin and Turk; the tone curve
  cites Naka and Rushton; the hue-preserving curve cites the DNG SDK code, not the specification;
  the norm cites maxRGB; three novelty statements are narrower; the comparison modules moved from
  the package `aldrt` to `references`; the licences of packages and data are listed.
- **Not checked by the reviewer**: OpenDRT versions other than v1.1.0, its wiki, and its Nuke
  form; ACES 2.0 and the DNG SDK (from memory, not fetched); RawTherapee, ART, and the filmic
  module of darktable (not fetched); the contents of the AgX tables; patents. The experiment
  scripts were scanned for lines and literals, not read line by line.
- **Effect**: all sections of Current state.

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
- **Effect**: the first statement of Current state.

### 2026-12-03 Sources of the first design

Replaced in part by the entry "Originality review": the list of parts that were not found is the
list of Current state, and the hue stage of this entry (an opponent scaling) was replaced by the
hue flow.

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
