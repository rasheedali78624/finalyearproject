"""
random_group_splits.py — how much does the score depend on WHICH packets are held out?

    python3 src/random_group_splits.py --group shape      # same packet apart from the time gap
    python3 src/random_group_splits.py --group template   # ... and apart from the message ID
    python3 src/random_group_splits.py --group record     # identical records only, for comparison

WHY (2 Jan 2027). The stricter split of independent_checks.py (part D) was made
five times with scikit-learn's StratifiedGroupKFold. That tool places large
groups first, in order of size, so with large groups it returns almost the same
split for every seed: all five test sets held the same number of rows of each
class. Their range therefore understates the real variation.

Here groups are drawn in a truly random order. A group goes to the test side if
its main class still has less than 30 percent of its rows there. Groups are
large, so the share that is reached differs between splits; it is saved too.

Reads the data and changes nothing. Writes results/audit/tables/random_splits_<group>.csv
"""
import argparse

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

import config
from data_loader import encode, load_raw, variant_b
from models import MODEL_NAMES, fit_model
from utils import Logger, save_table

log = Logger("random_group_splits")
IGNORE = {"record": [], "shape": ["tcp.time_delta"], "template": ["tcp.time_delta", "mqtt.msgid"]}


def random_split(groups, main_class, counts, seed, share=0.30):
    """True for test rows. counts[g] = rows of group g; main_class[g] = its most common class."""
    total = np.bincount(main_class, weights=counts)
    placed, test = np.zeros_like(total), np.zeros(len(counts), bool)
    for g in np.random.default_rng(seed).permutation(len(counts)):
        c = main_class[g]
        if placed[c] < share * total[c]:
            test[g] = True
            placed[c] += counts[g]
    return test[groups]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=IGNORE, default="shape")
    ap.add_argument("--splits", type=int, default=20)
    args = ap.parse_args()
    log.name += "_" + args.group
    X, y, _ = encode(load_raw(config.FULL_CSV))
    v = variant_b(X, y)
    feats, classes = list(v["X_train"].columns), sorted(y.unique())
    A = np.vstack([v["X_train"].to_numpy(float), v["X_test"].to_numpy(float)]) + 0.0
    lab = pd.concat([v["y_train"], v["y_test"]]).map({c: i for i, c in enumerate(classes)}).to_numpy()
    B = np.delete(A, [feats.index(f) for f in IGNORE[args.group]], axis=1)
    groups = pd.factorize(pd.Series([r.tobytes() for r in B]))[0]
    table = pd.crosstab(groups, lab).to_numpy()
    counts, main_class = table.sum(1), table.argmax(1)
    log(f"{len(A):,} records, {len(counts):,} groups")
    rows, seen = [], set()
    for s in range(args.splits):
        te = random_split(groups, main_class, counts, s)
        assert not set(groups[te]) & set(groups[~te])
        seen.add(te.tobytes())
        for m in MODEL_NAMES:
            p = fit_model(m, A[~te], lab[~te]).predict(A[te])
            r = {"split": s, "model": m, "test_rows": int(te.sum()), "macro_f1": round(f1_score(
                lab[te], p, average="macro", labels=range(len(classes)), zero_division=0), 4)}
            for i, c in enumerate(classes):
                q = lab[te] == i
                r[f"{c}_rows"] = int(q.sum())
                r[f"{c}_recall"] = round(100 * float(np.mean(p[q] == i)), 2) if q.any() else np.nan
            rows.append(r)
    rows = pd.DataFrame(rows)
    save_table(rows, f"random_splits_{args.group}", log, subdir="audit")
    log(f"different test sets: {len(seen)} of {args.splits}")
    log(rows.groupby("model").macro_f1.agg(["mean", "std", "min", "max"]).round(4).to_string())
    w = rows.pivot(index="split", columns="model", values="macro_f1")
    log("best model in each split: " + w.idxmax(axis=1).value_counts().to_string().replace("\n", "; "))
    log(rows.groupby("model")[[c for c in rows if c.endswith("recall")]].mean().round(1).to_string())
    log.save()


if __name__ == "__main__":
    main()
