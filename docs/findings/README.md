# Findings

This folder is the record of what the lab knows. It has one file for each category of experiment
data. Each file holds the present knowledge of its category and the dated entries that support it.

| File | Experiment data |
| --- | --- |
| [prior_art.md](prior_art.md) | Published transforms and colour science: what was read, what was not read, licences |
| [hue_paths.md](hue_paths.md) | Hue constancy of purity paths against psychophysical data |
| [brilliance_norm.md](brilliance_norm.md) | Norms for the tone-mapped quantity against the object colour solid |
| [rendering.md](rendering.md) | Renderings: numbers on ramps and checks of test images by eye |
| [smoothness.md](smoothness.md) | Step changes on exposure, hue, and purity sweeps, and their sources |
| [film.md](film.md) | The film print of the film lab as a reference: purity and hue by exposure |

## Structure of a findings file

1. **Current state.** A short text that states what holds now. Each statement names the date of the
   entry that supports it.
2. **Entries.** One section for each result, with the date first in the heading. The newest entry
   is at the top. An entry states its **Source** (script, command, result file), its **Result**
   (numbers, and what was not measured), and its **Effect** on Current state.

## Rules

- Change Current state in place, in the same commit as the entry.
- Keep entries. When a new entry replaces an older result, add the line
  `Replaced by the entry of <date>.` below the heading of the older entry.
- Refer to an entry by its file and date. Do not give entries or choices an identifier.
- Do not write a decision list in any file of this repository.
- Separate what was measured from what was read.
