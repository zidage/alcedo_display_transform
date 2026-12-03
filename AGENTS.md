# AGENTS.md

Guidance for AI agents that work in this repository.

## Project overview

This repository holds the research and the Python reference of **ALDRT**, the display transform of
[Alcedo Studio](https://github.com/zidage/AlcedoStudio).

- [docs/plan.md](docs/plan.md): the goal, the constraints from the user, the steps.
- [docs/design.md](docs/design.md): the specification of the transform. Change it in the same
  commit as `aldrt/transform.py`.
- [docs/findings/](docs/findings/README.md): what the lab knows, by category and by date.
- `aldrt/`: the reference implementation and its helpers.
- `references/`: comparison renderings; not part of ALDRT.
- `scripts/<category>/`: the experiment scripts (committed).
- `results/<category>/`: text results (committed). `results/**/images/` is not committed.
- `data/`: test images (not committed). `build/tmp/`: temporary files (not committed).

## Clean-room rule

The purpose of ALDRT is a transform without GPL code. Do not open, copy, or port the source code
of OpenDRT, darktable, RawTherapee, or another GPL work for this repository, and do not read the
OpenDRT files of the Alcedo Studio repository or `data/third_party/`. Work from papers, public
descriptions, and mathematics.

- The comparison renderings (ACES 2.0, OpenDRT, AgX, the film print) are in the package
  `references/`. It is not part of ALDRT. Nothing of `aldrt/` imports it.
- Change the glue code in `scripts/comparison/` and in `references/` only through a separate agent
  that reports the interface alone.
- The film lab (`D:\Projects\alcedo-film-lab`, MIT) is open to read.
- Do not fit a parameter of ALDRT to the output of OpenDRT by a numeric search. A choice of a
  default by eye beside the comparison sheets is acceptable.
- Record each source in `docs/findings/prior_art.md`. State what ALDRT shares with published work;
  claim as new only what the lab and a reviewer did not find elsewhere.

## Findings, not decisions

Do not write a decision list, and do not give results or choices an identifier. A result is a
dated entry in the findings file of its category; the entry and the change of Current state are in
the same commit. The complete rules are in [docs/findings/README.md](docs/findings/README.md).

## Rules for the work

- Measure before you state. Each statement of Current state names its entry.
- State what was not measured and what only the author of a change checked by eye.
- Do not add a fallback or a weaker substitute for a stage. If a stage fails, report the cause.
- Write English with short sentences. Do not use the terms `gate`, `contract`, `golden`, `smoke`,
  or `envelope` in their jargon sense. Do not use the middle dot character.
- Use LF line endings.
- Commits and pull requests carry no attribution of an AI tool.
