"""compare_runs.py - do two runs of this project give the same numbers?

    python3 src/compare_runs.py <saved results folder> <new results folder>

Compares every CSV table that both folders hold, cell by cell. Timing columns are
skipped, because speed changes a little on every run.
"""
import sys
from pathlib import Path

import pandas as pd

old, new = Path(sys.argv[1]), Path(sys.argv[2])
TIMING = ("latency", "time_s", "runtime", "seconds")
same = different = cells = 0
missing = []
for f in sorted(new.rglob("tables/*.csv")):
    rel = f.relative_to(new)
    if not (old / rel).exists():
        missing.append(str(rel))
        continue
    a, b = pd.read_csv(old / rel), pd.read_csv(f)
    cols = [c for c in b.columns if not any(t in c for t in TIMING)]
    problem = ""
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        problem = f"different shape {a.shape} and {b.shape}"
    else:
        for c in cols:
            bad = ~((a[c] == b[c]) | (a[c].isna() & b[c].isna()))
            cells += len(b)
            if bad.any():
                i = bad.idxmax()
                problem += f"\n      {c}: {int(bad.sum())} of {len(b)} rows, first: saved {a[c][i]}, new {b[c][i]}"
    different += bool(problem)
    same += not problem
    print(("DIFFERENT " if problem else "same      ") + str(rel) + problem)
print(f"\n{same} tables identical, {different} different, {cells:,} numbers and labels compared (timings skipped)")
for m in missing:
    print("no saved copy to compare:", m)
sys.exit(1 if different else 0)
