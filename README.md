# Alcedo Display Transform (ALDRT)

A display transform for [Alcedo Studio](https://github.com/zidage/AlcedoStudio): scene-linear RGB
to an SDR or HDR display. It is designed in this lab from published colour science and from
measurements, and it is released under the MIT licence.

![Stage light beams, six renderings](docs/images/stage_beams.jpg)

*Each sheet: ALDRT, a film print (Kodak 5207 on 2383), OpenDRT; ACES 2.0, AgX of Blender, AgX of
Sobotka. sRGB display, 100 nits. [Image credits](docs/images/CREDITS.md).*

## The idea

ALDRT has the common architecture of a norm, the ratios to it, and a tone curve on the norm. The
lab's part is how each step is chosen and measured:

1. **The norm follows the object colour solid.** The tone curve acts on a smooth form of the
   largest channel in BT.2020. This value tells how near a colour is to the brightest surface of
   its chromaticity, within 5 %; the luminance differs from that by 57 %.
2. **Purity is one exponent on the channel ratios, in a fitted basis.** In this basis the path of a
   colour toward white keeps the perceived hue about as well as IPT and Oklab do (3.68 degrees
   against 3.56 and 3.72 on the data of Hung and Berns and of Ebner and Fairchild).
3. **The exponent comes from the tone curve**, as the dye of a film layer follows its
   characteristic curve: pale colours go to white early, saturated colours hold longer.
4. **The hue moves as it does in a film print** under highlight compression: red lights go
   through yellow to white, blue lights through cyan. The two attractors were measured on a film
   print.
5. **One tone curve family for all displays.** For a neutral, the SDR curve is an exact
   closed-form map of the HDR curve.
6. **Every limit is one smooth function**, and each stage is a closed form for a single pixel.

The complete specification, with every formula and parameter, is in
[docs/design.md](docs/design.md).

## Results

| Measure | ALDRT | OpenDRT | ACES 2.0 | AgX (Blender) |
| --- | --- | --- | --- | --- |
| Largest step change on exposure sweeps (Oklab) | 0.0032 | 0.0038 | 0.0106 | 0.0073 |
| Largest step change on hue sweeps | 0.0008 | 0.0004 | 0.0039 | 0.0018 |
| Largest step change on purity sweeps | 0.00008 | 0.0002 | 0.0014 | 0.0009 |
| Chroma noise on a dark red wall (RMS, Oklab) | 0.0049 | 0.0047 | 0.0083 | 0.0069 |

A lower value is smoother. The numbers, their scripts, and the limits of each measurement are in
[docs/findings/](docs/findings/README.md).

![A room under a blue lamp](docs/images/blue_lamp.jpg)
![Faces under red lights](docs/images/red_lights.jpg)
![A bar under blue neon light](docs/images/blue_bar.jpg)
![A portrait with colour charts](docs/images/portrait_charts.jpg)
![An exposure sweep of 12 hues](docs/images/exposure_sweep.jpg)

## Use

```python
from aldrt import io, transform

sdr = transform.Params()                                                    # sRGB, 100 nits
hdr = transform.Params(display_primaries="DCI-P3", reference_white_nits=203, peak_nits=1000)
display_linear = transform.render(scene_rgb, io.input_matrix("ACEScg"), hdr)  # 1.0 = 203 nits
```

The experiments and the comparison sheets: see [docs/running.md](docs/running.md).

## Status

A NumPy research prototype (1.7 s for each megapixel). Yurun Zi reviewed the SDR look on test
images. Next steps: a view of the HDR output on an HDR display, a GPU form, and the integration in
Alcedo Studio. [docs/plan.md](docs/plan.md) has the steps.

## Authorship

The research in this repository is the work of Claude Fable 5.2, an AI model of Anthropic: the
design of the transform, the experiments, the code, and the documents. Yurun Zi set the goal and
the first plan, and reviewed and accepted the results.

## Originality and licence

MIT. See [LICENSE](LICENSE). All code in the repository is written in this lab. The parts that
ALDRT shares with published work, the parts that are specific to this lab, and the result of an
independent comparison with OpenDRT are in
[docs/findings/prior_art.md](docs/findings/prior_art.md).
