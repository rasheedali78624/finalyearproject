"""
near_duplicate_check.py — how alike are the test rows and the training rows?

    python3 src/near_duplicate_check.py               # counts and scores by similarity
    python3 src/near_duplicate_check.py --templates   # the template split, described below

Exact copies were removed when the de-duplicated split was built. This program
asks what similarity is LEFT. It counts exact overlap a second time with a
different method from dedup_analysis.py, and then, for every test row of the
de-duplicated split, finds how many of the 20 fields must be ignored before
the row matches a training row:

  level 1, time only    the same packet with another time gap
  level 1, one field    differs from a training row in exactly one field
  level 2               differs in exactly two fields
  further               no training row within two fields

It also scores the three models on each group. The "further" group is the
closest thing to independent packets that this file can offer. It is NOT a
session split: the processed file has no address, port or session field.

--templates goes one step further than the stricter split of independent_checks.py
(part D). A "template" is a packet without its time gap AND without its message
ID, the two fields that were found to separate most near copies. All packets of
one template stay on the same side, in five different splits.

Reads the data and changes nothing. Writes results/audit/tables/near_copies_*.csv
"""
import argparse
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

import config
from data_loader import encode, load_raw, variant_b
from models import MODEL_NAMES, fit_model
from utils import Logger, save_table

log = Logger("near_duplicate_check")


def field_codes(A, B):
    """Each distinct value of each field becomes a random 64-bit number.
    A row is then the XOR of its fields, and a field is ignored by leaving it out."""
    rng = np.random.default_rng(0)
    out = []
    for j in range(A.shape[1]):
        _, code = np.unique(np.r_[A[:, j], B[:, j]], return_inverse=True)
        table = rng.integers(1, 2**63 - 1, code.max() + 1, dtype=np.int64)
        out.append(table[code])
    return np.array(out)            # fields x rows


def matches(codes, n, ignore):
    keep = [j for j in range(len(codes)) if j not in ignore]
    row = np.bitwise_xor.reduce(codes[keep], axis=0)
    return np.isin(row[n:], row[:n])


def exact_recount():
    """Published split: share of test rows that are also training rows, via plain Python sets."""
    (Xa, _, _), (Xb, _, _) = (encode(load_raw(p)) for p in (config.TRAIN_CSV, config.TEST_CSV))
    cols = list(Xa.columns)
    train = set(Xa.itertuples(index=False, name=None))
    hit = sum(r in train for r in Xb[cols].itertuples(index=False, name=None))
    log(f"published split, 20 fields: {hit:,} of {len(Xb):,} test rows are also in training "
        f"= {100 * hit / len(Xb):.2f}%")
    return {"check": "published split, exact overlap on 20 fields", "rows": hit,
            "of": len(Xb), "pct": round(100 * hit / len(Xb), 2)}


def template_split():
    X, y, _ = encode(load_raw(config.FULL_CSV))
    v = variant_b(X, y)
    feats, classes = list(v["X_train"].columns), sorted(y.unique())
    A = np.vstack([v["X_train"].to_numpy(float), v["X_test"].to_numpy(float)]) + 0.0
    lab = pd.concat([v["y_train"], v["y_test"]]).map({c: i for i, c in enumerate(classes)}).to_numpy()
    drop = [feats.index("tcp.time_delta"), feats.index("mqtt.msgid")]
    tem = pd.factorize(pd.Series([r.tobytes() for r in np.delete(A, drop, axis=1)]))[0]
    log(f"{len(A):,} distinct records come from {tem.max() + 1:,} templates")
    n = pd.DataFrame([{"class": c, "records": int((lab == i).sum()),
                       "templates": len(set(tem[lab == i])),
                       "largest_template_pct": round(100 * np.bincount(tem[lab == i]).max() / (lab == i).sum(), 2)}
                      for i, c in enumerate(classes)])
    save_table(n, "template_counts", log, subdir="audit"); log(n.to_string(index=False))
    rows = []
    for s in range(42, 47):
        fold = np.empty(len(A), int)
        for k, (_, idx) in enumerate(StratifiedGroupKFold(10, shuffle=True, random_state=s).split(A, lab, tem)):
            fold[idx] = k
        te = fold < 3
        for m in MODEL_NAMES:
            p = fit_model(m, A[~te], lab[~te]).predict(A[te])
            r = {"split": s, "model": m, "test_rows": int(te.sum()), "macro_f1": round(f1_score(
                lab[te], p, average="macro", labels=range(len(classes)), zero_division=0), 4)}
            for i, c in enumerate(classes):
                q = lab[te] == i
                r[c] = f"{100 * np.mean(p[q] == i):.1f}% of {q.sum()}" if q.any() else "none"
            rows.append(r)
    rows = pd.DataFrame(rows)
    save_table(rows, "template_split", log, subdir="audit"); log(rows.to_string(index=False))
    log(rows.groupby("model").macro_f1.agg(["mean", "min", "max"]).round(4).to_string())
    log.save()


def main():
    summary = [exact_recount()]
    X, y, _ = encode(load_raw(config.FULL_CSV))
    v = variant_b(X, y)
    feats = list(v["X_train"].columns)
    classes = sorted(y.unique())
    to_int = {c: i for i, c in enumerate(classes)}
    A, B = v["X_train"].to_numpy(float) + 0.0, v["X_test"].to_numpy(float) + 0.0
    ya, yb = v["y_train"].map(to_int).to_numpy(), v["y_test"].map(to_int).to_numpy()
    n, codes = len(A), field_codes(A, B)
    t = feats.index("tcp.time_delta")

    exact = matches(codes, n, ())
    one = {j: matches(codes, n, (j,)) for j in range(len(feats))}
    any_one = np.any(list(one.values()), axis=0)
    any_two = any_one.copy()
    for p in combinations(range(len(feats)), 2):
        any_two |= matches(codes, n, p)
    for name, m in (("exact", exact), ("time only", one[t]), ("any single field", any_one),
                    ("one or two fields", any_two)):
        summary.append({"check": f"de-duplicated split, {name}", "rows": int(m.sum()),
                        "of": len(B), "pct": round(100 * m.mean(), 2)})
    summary = pd.DataFrame(summary)
    save_table(summary, "near_copies_summary", log, subdir="audit"); log(summary.to_string(index=False))

    f = pd.DataFrame([{"ignored_field": feats[j], "test_rows": int(m.sum()),
                       "pct": round(100 * m.mean(), 2),
                       "not_found_by_time": int((m & ~one[t]).sum())} for j, m in one.items()])
    f = f.sort_values("test_rows", ascending=False)
    save_table(f, "near_copies_by_field", log, subdir="audit"); log(f.to_string(index=False))

    c = pd.DataFrame([{"class": k, "test_rows": int((yb == i).sum()),
                       "time_only_pct": round(100 * one[t][yb == i].mean(), 2),
                       "one_field_pct": round(100 * any_one[yb == i].mean(), 2),
                       "one_or_two_fields_pct": round(100 * any_two[yb == i].mean(), 2)}
                      for i, k in enumerate(classes)])
    save_table(c, "near_copies_by_class", log, subdir="audit"); log(c.to_string(index=False))

    groups = {"time only": one[t], "one other field": any_one & ~one[t],
              "two fields": any_two & ~any_one, "further": ~any_two}
    rows = []
    for m in MODEL_NAMES:
        p = fit_model(m, A, ya).predict(B)
        for g, mask in groups.items():
            r = {"model": m, "group": g, "test_rows": int(mask.sum()),
                 "accuracy": round(float((p[mask] == yb[mask]).mean()), 4),
                 "macro_f1_classes_present": round(f1_score(
                     yb[mask], p[mask], average="macro", labels=np.unique(yb[mask]), zero_division=0), 4)}
            for i, k in enumerate(classes):
                s = mask & (yb == i)
                r[k] = f"{100 * (p[s] == i).mean():.1f}% of {s.sum()}" if s.any() else "none"
            rows.append(r)
    rows = pd.DataFrame(rows)
    save_table(rows, "near_copies_scores", log, subdir="audit"); log(rows.to_string(index=False))
    log.save()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", action="store_true")
    template_split() if ap.parse_args().templates else main()
