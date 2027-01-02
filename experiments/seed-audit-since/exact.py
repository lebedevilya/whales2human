"""Post hoc: the sign-flip p of three cells near .01 with every sign pattern counted, in place of 10,000 random ones.

  python3 exact.py IN      in the root of a checkout; IN holds DominicaCodas.csv and pacific_coda_data.csv"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

for study, cell, load in (("s01-113-cv-vs-duration", "G2", "load_s01"), ("s01-5r1-cv-vs-duration", "G4", "load_s01"),
                          ("s02-final-step-ratio-vs-duration", "G2", "load_s02")):
    spec = importlib.util.spec_from_file_location("score", Path("experiments") / study / "score.py")
    score = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(score)
    score.unit_stats = lambda by_unit, *_: np.array(list(by_unit.values()), float)  # the values of the units, not their p
    x = score.evaluate_spec(getattr(score, load)(Path(sys.argv[1])), cell, 0)
    sums = np.zeros(1)
    for v in x:
        sums = np.concatenate([sums - v, sums + v])
    hits = int((abs(sums) / len(x) >= abs(x.mean()) - 1e-15).sum())
    print(f"{study} {cell}: {len(x)} units, mean {x.mean():.4f}, p = {hits}/{len(sums)} = {hits / len(sums):.4f}")
