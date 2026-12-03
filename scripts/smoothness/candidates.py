"""Step changes (measure of locate_steps.py) of parameter sets of ALDRT.

Usage: python scripts/smoothness/candidates.py "key=value;key=value" ...
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import locate_steps as ls

from aldrt import io, transform


def parse(spec: str) -> transform.Params:
    p = transform.Params()
    for kv in filter(None, spec.split(";")):
        k, v = kv.split("=")
        cur = getattr(p, k)
        setattr(p, k, v if isinstance(cur, str) else type(cur)(v))
    return p


def main() -> None:
    M_in = io.input_matrix("ITU-R BT.2020")
    print(f"{'parameters':70s} exposure      hue   purity")
    for spec in [""] + sys.argv[1:]:
        p = parse(spec)
        r = ls.numbers(lambda X, p=p: transform.render(X, M_in, p))
        print(f"{spec or 'default':70s} {r['exposure']['largest']:.5f}  {r['hue']['largest']:.5f}  {r['purity']['largest']:.5f}")


if __name__ == "__main__":
    main()
