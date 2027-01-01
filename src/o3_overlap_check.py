"""
o3_overlap_check.py — why do so many disguised packets equal a real test row,
and does dropping them change the O3 result?

    python3 src/o3_overlap_check.py            # seed 42, report set, no O3 run needed

phase3_defence.py makes its training samples from training rows, then drops any
that is identical to a test row. On the real data that removed most of them.
This script answers, per model:
  1. How many DIFFERENT disguised packets are there, and what is the true label
     of the real packets they are identical to?
  2. strict (drop them, as in O3) versus keep (leave them in): attack success
     after the defence, per class, and clean macro F1.
  3. Of the disguises that still beat the defended model, how many are identical
     to a real LEGITIMATE packet? No detector that sees only these 20 fields can
     separate those two packets, whatever it is trained on.
  4. Before any model is involved: how many attacker packets of each class equal
     a real legitimate packet on every field except tcp.time_delta (so that
     waiting is all the attacker has to do)? And what is the commonest one?
"""
import argparse
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

import config
import constraints as K
import phase3_defence as D
from data_loader import encode, load_raw, variant_b
from models import fit_model
from phase2_attacks import ATTACK_CLASSES, run_attack, unseen_changes
from utils import Logger, save_table

log = Logger("o3_overlap_check")


def label_lookup(X, y, classes):
    """exact packet -> the set of true labels it has in these rows"""
    d = defaultdict(set)
    for r, c in zip(X, y):
        d[r.tobytes()].add(classes[c])
    return d


def timing_only_lookalikes(Xte, yte, Xall, yall, classes):
    """Part 4. Uses the data only, no model."""
    t = K.IDX["tcp.time_delta"]
    rest = [i for i in range(len(K.FEATURES)) if i != t]
    legit_i = classes.index(config.NORMAL_CLASS)
    shapes = {r.tobytes() for r in Xall[yall == legit_i][:, rest]}
    log("\n### Attacker packets that differ from a real legitimate packet ONLY in timing ###")
    out, seen = [], Counter()
    for cls in ATTACK_CLASSES:
        rows = np.array([x for x in Xte[yte == classes.index(cls)] if K.in_attack_scope(x)])
        same = [r.tobytes() for r in rows[:, rest] if r.tobytes() in shapes]
        seen.update(same)
        out.append({"class": cls, "attacker_packets": len(rows), "timing_only": len(same),
                    "pct": round(100 * len(same) / len(rows), 2)})
    df = pd.DataFrame(out)
    save_table(df, "o3_timing_only_lookalikes", log, subdir="phase3")
    log(df.to_string(index=False))
    if seen:
        shape, n = seen.most_common(1)[0]
        v = np.frombuffer(shape)
        log(f"  commonest shape ({n} attacker test packets): " + ", ".join(
            f"{K.FEATURES[i]}={v[j]:g}" for j, i in enumerate(rest) if v[j] != 0))
        match = (Xall[:, rest] == v).all(axis=1)
        for c in np.unique(yall[match]):
            d = Xall[match & (yall == c)][:, t]
            log(f"  all packets of this shape labelled {classes[c]}: {len(d)}; time since previous "
                f"packet, median {np.median(d):.4f}s; 0.9s or more: {int((d >= 0.9).sum())}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=120)
    ap.add_argument("--per-class", type=int, default=1200)
    ap.add_argument("--models", default="RandomForest,XGBoost,MLP")
    ap.add_argument("--set", default="report")
    args = ap.parse_args()
    seed, cset = config.SEED, args.set

    X, y, _ = encode(load_raw(config.FULL_CSV))
    vb = variant_b(X, y)
    classes = sorted(y.unique())
    m = {c: i for i, c in enumerate(classes)}
    Xtr = vb["X_train"].to_numpy(dtype=float) + 0.0
    Xte = vb["X_test"].to_numpy(dtype=float) + 0.0
    ytr, yte = vb["y_train"].map(m).to_numpy(), vb["y_test"].map(m).to_numpy()
    in_train, in_test = label_lookup(Xtr, ytr, classes), label_lookup(Xte, yte, classes)
    legit = config.NORMAL_CLASS
    is_legit = lambda v: legit in in_train.get(v.tobytes(), ()) or legit in in_test.get(v.tobytes(), ())
    timing_only_lookalikes(Xte, yte, np.vstack([Xtr, Xte]), np.concatenate([ytr, yte]), classes)
    parts = D.training_parts(ytr, vb["groups_train"], seed)
    grid = unseen_changes(cset, np.random.default_rng(seed + 1000), 4 * args.budget)
    cache = {"known": {}, "unseen": {}}

    def attack(model, kind):
        return run_attack(model, Xte, yte, classes, cset, args.budget, args.per_class,
                          np.random.default_rng(seed), grid=None if kind == "known" else grid,
                          cache=cache[kind])

    out = []
    for name in args.models.split(","):
        log(f"\n### {name} ({cset} set, seed {seed}) ###")
        pm = D.part_models(name, Xtr, ytr, parts, seed)
        A, L, _ = D.make_training_samples(pm, Xtr, ytr, parts, set(), classes, cset,
                                          args.budget, args.per_class, seed)
        hit = np.array([v.tobytes() in in_test for v in A], dtype=bool)
        log(f"  different disguised packets: {len(A)}; identical to a test row: {int(hit.sum())}")
        pairs = Counter((classes[c], "+".join(sorted(in_test[v.tobytes()])))
                        for v, c in zip(A[hit], L[hit]))
        for (c, t), n in pairs.most_common():
            log(f"    made from {c:10s} = a test packet whose true label is {t}: {n}")

        models = {"undefended": fit_model(name, Xtr, ytr, seed)}
        for rule, sel in (("strict", ~hit), ("keep", np.ones(len(A), dtype=bool))):
            models[rule] = fit_model(name, np.vstack([Xtr, A[sel]]),
                                     np.concatenate([ytr, L[sel]]), seed)
        for rule, model in models.items():
            f1 = D.macro_f1(model, Xte, yte, classes)
            for kind in ("known", "unseen"):
                rows, vec, lab = attack(model, kind)
                for r in rows:
                    won = [v for v, c in zip(vec, lab) if classes[c] == r["class"]]
                    out.append({"model": name, "rule": rule, "attack": kind, "class": r["class"],
                                "attacked": r["evaluated"], "evasions": len(won),
                                "success_pct": r.get("attack_success_rate", float("nan")),
                                "different_disguises": len({v.tobytes() for v in won}),
                                "identical_to_real_legit": sum(map(is_legit, won)),
                                "clean_f1": round(f1, 4)})
                mean = D.mean_of(rows, "attack_success_rate")
                same = sum(map(is_legit, vec))
                log(f"  {rule:10s} {kind:6s} F1 {f1:.4f}  mean attack success {mean:6.2f}%  "
                    f"evasions {len(vec)}, identical to a real legitimate packet: {same}")

    df = pd.DataFrame(out)
    save_table(df, f"o3_overlap_check_{cset}", log, subdir="phase3")
    log("\n" + df[df["class"].isin(["malformed", "flood"])].to_string(index=False))
    log.save()


if __name__ == "__main__":
    main()
