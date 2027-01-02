"""
random_noise_control.py — is it the ADVERSARIAL samples that help, or just extra samples?

    python3 src/random_noise_control.py --models XGBoost

A control for O3 (added 2 Jan 2027). The defence adds packets that fooled a
model. The control adds the same NUMBER of packets, of the same classes, made
from the same training rows with the same list of allowed changes, but picked
at random instead of picked because they fooled the model. Everything else
(seeds, parts, test rows, attacks) is the same as in phase3_defence.py, and the
test set is only used to measure.

  none         the undefended model
  adversarial  the defence of O3, rebuilt with the same seed
  random       the control

Each is attacked with the known and the unseen list (120 tries) and with the
dense attack of independent_checks.py. Main ("report") constraint set.
Writes results/audit/tables/noise_control_<model>.csv. Changes no other result.
"""
import argparse
import time

import numpy as np
import pandas as pd

import config
import constraints as K
import independent_checks as IC
import phase3_defence as P3
from data_loader import encode, load_raw, variant_b
from models import fit_model
from phase2_attacks import candidate_changes, run_attack, unseen_changes, valid_candidates
from utils import Logger, save_table

log = Logger("random_noise_control")
CSET, BUDGET, PER_CLASS = "report", 120, 1200


def random_samples(Xtr, ytr, wanted, test_keys, classes, rng):
    """For each class c, wanted[c] random allowed versions of random training packets of that class."""
    grid = candidate_changes(CSET, rng, BUDGET)
    X, Y, seen = [], [], set()
    for c, n in wanted.items():
        rows = np.array([i for i in np.where(ytr == c)[0] if K.in_attack_scope(Xtr[i])])
        tries = 0
        while n and tries < 200_000:
            tries += 1
            cand = valid_candidates(Xtr[rng.choice(rows)], grid, BUDGET, classes[c])
            if not len(cand):
                continue
            v = cand[rng.integers(len(cand))] + 0.0
            if v.tobytes() in test_keys or (v.tobytes(), c) in seen:
                continue
            seen.add((v.tobytes(), c)); X.append(v); Y.append(c); n -= 1
    return np.array(X), np.array(Y, dtype=int)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="RandomForest,XGBoost,MLP")
    ap.add_argument("--seeds", default="42,43,44")
    args = ap.parse_args()
    t0 = time.time()
    X, y, _ = encode(load_raw(config.FULL_CSV))
    vb = variant_b(X, y)
    classes = sorted(y.unique())
    to_int = {c: i for i, c in enumerate(classes)}
    Xtr, Xte = vb["X_train"].to_numpy(float) + 0.0, vb["X_test"].to_numpy(float) + 0.0
    ytr, yte = vb["y_train"].map(to_int).to_numpy(), vb["y_test"].map(to_int).to_numpy()
    test_keys = P3.row_keys(Xte)
    d = {"Xte": Xte, "yte": yte, "to_int": to_int, "legit": to_int[config.NORMAL_CLASS]}

    for name in args.models.split(","):
        rows = []
        for seed in map(int, args.seeds.split(",")):
            parts = P3.training_parts(ytr, vb["groups_train"], seed)
            A, ay, _ = P3.make_training_samples(
                P3.part_models(name, Xtr, ytr, parts, seed), Xtr, ytr, parts, test_keys, classes,
                CSET, BUDGET, PER_CLASS, seed)
            wanted = {int(c): int(n) for c, n in zip(*np.unique(ay, return_counts=True))}
            R, ry = random_samples(Xtr, ytr, wanted, test_keys, classes, np.random.default_rng(seed + 5000))
            assert len(R) == len(A) and not (P3.row_keys(R) & test_keys)
            unseen = unseen_changes(CSET, np.random.default_rng(seed + 1000), 4 * BUDGET)
            for kind, (S, sy) in {"none": (A[:0], ay[:0]), "adversarial": (A, ay), "random": (R, ry)}.items():
                model = fit_model(name, np.vstack([Xtr, S]), np.concatenate([ytr, sy]), seed)
                r = {"model": name, "seed": seed, "added": kind, "samples": len(S),
                     "macro_f1": round(P3.macro_f1(model, Xte, yte, classes), 4)}
                for k, g in (("known", None), ("unseen", unseen)):
                    res, _, _ = run_attack(model, Xte, yte, classes, CSET, BUDGET, PER_CLASS,
                                           np.random.default_rng(seed), grid=g)
                    r[k] = round(P3.mean_of(res, "attack_success_rate"), 2)
                w = {c: IC.shortest_wait(model, d, c) for c in IC.ATTACKS}
                for cap, tag in ((1.0, "1s"), (60.0, "60s")):
                    v = {c: 100 * float(np.mean(w[c] <= cap + 1e-12)) for c in IC.ATTACKS}
                    r[f"dense_{tag}"] = round(np.mean(list(v.values())), 2)
                    r[f"dense_{tag}_no_malformed"] = round(
                        np.mean([v[c] for c in v if c != "malformed"]), 2)
                    r[f"malformed_{tag}"] = round(v["malformed"], 2)
                rows.append(r); log(f"[{(time.time() - t0) / 60:.1f} min] {r}")
        save_table(pd.DataFrame(rows), f"noise_control_{name}", log, subdir="audit")
        log(pd.DataFrame(rows).to_string(index=False))
    log.save()


if __name__ == "__main__":
    main()
