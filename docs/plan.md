# Plan

## Goal

An output transform of our own for Alcedo Studio, for SDR and HDR displays, that replaces the
OpenDRT code (GPL-3.0) of the application. The lab holds the research, the Python reference, and
the measurements. The production code (Vulkan and Metal) is done in the Alcedo Studio repository.

## Constraints from the user

- The design is independent: it starts from colour science, from the public material of ACES 2.0
  and OpenDRT, and from film processing. No GPL code goes into the result (2026-12-03).
- The transform supports HDR (2026-12-03).
- New ideas are wanted; the design does not have to follow an existing transform (2026-12-03).
- Test images: `https://github.com/sobotka/Testing_Imagery`, cloned to `data/Testing_Imagery`
  (2026-12-03).
- The comparison shows OpenDRT, the 2499 DRT, and AgX beside ACES 2.0 (2026-12-03).
- The film data of the film lab (for example 250D on 2383) is a model for the roll-off
  (2026-12-03).

## Steps

1. **Foundations.** Hue model and brilliance norm from data. Done 2026-12-03:
   [hue_paths.md](findings/hue_paths.md), [brilliance_norm.md](findings/brilliance_norm.md).
2. **Reference transform.** NumPy form of all stages, SDR and HDR. First form done 2026-12-03:
   [design.md](design.md), `aldrt/transform.py`.
3. **Measurement.** Ramp numbers and sheets against ACES 2.0, OpenDRT, and AgX. Done 2026-12-03:
   [rendering.md](findings/rendering.md). The 2499 DRT has no usable source.
4. **Smoothness.** Sources of step changes found and removed; ALDRT is level with OpenDRT. Done
   2026-12-03: [smoothness.md](findings/smoothness.md).
5. **Film reference.** Roll-off of 5207 on 2383 measured; the hue stage follows its attractors.
   Done 2026-12-03: [film.md](findings/film.md).
6. **Look review.** Sheets of the test images and of RAW files of the Alcedo Studio sample set,
   SDR and HDR, reviewed by the user. Defaults of `purity`, `contrast`, `mid_grey_out`, and
   `hue_flow` change in place from the review.
7. **Open design items.** A closed form or a fixed low step count for the display gamut stage;
   the purity factor as a function of the display luminance (Hunt effect); a toe control; the
   brightness of saturated colours against Helmholtz-Kohlrausch data.
8. **Shader reference.** One Slang file and one Metal file with the same numbers as the NumPy form
   to 1e-5, plus the time for each megapixel on the GPU.
9. **Integration plan** for Alcedo Studio: the DRT method, its parameters, the HDR encodings, and
   the archive of the OpenDRT code.

## Items that need the user

- A review of the sheets in `results/rendering/images/` (step 6).
- The 2499 DRT: a 3D LUT (65 points, input linear Rec.709 through a log shaper, output Rec.709
  SDR) that the user exports from DaVinci Resolve, or the choice to leave it out.
