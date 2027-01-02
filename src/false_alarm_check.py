"""
false_alarm_check.py — does the defence simply raise an alarm on every changed packet?

    python3 src/false_alarm_check.py --models XGBoost

A defended model could look robust because it calls anything unusual an attack.
Mohamed and Taherdoost (2026) found this on another dataset. Here each legitimate
MQTT packet of the test set that a client sent, and that the model labels correctly,
is changed once at random within the main constraint set. A normal client could send
it, so it should still be labelled legitimate. Models and seeds are those of
random_noise_control.py. Writes results/audit/tables/false_alarms_<model>.csv
"""
import argparse

import numpy as np
import pandas as pd

import config
import constraints as K
import phase3_defence as P3
from data_loader import encode, load_raw, variant_b
from models import fit_model
from phase2_attacks import candidate_changes, valid_candidates
from random_noise_control import BUDGET, CSET, PER_CLASS, random_samples
from utils import Logger, save_table

log = Logger("false_alarm_check")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="RandomForest,XGBoost,MLP")
    args = ap.parse_args()
    X, y, _ = encode(load_raw(config.FULL_CSV))
    vb = variant_b(X, y)
    classes = sorted(y.unique())
    to_int = {c: i for i, c in enumerate(classes)}
    Xtr, Xte = vb["X_train"].to_numpy(float) + 0.0, vb["X_test"].to_numpy(float) + 0.0
    ytr, yte = vb["y_train"].map(to_int).to_numpy(), vb["y_test"].map(to_int).to_numpy()
    test_keys, legit = P3.row_keys(Xte), to_int[config.NORMAL_CLASS]
    rows_legit = [i for i in np.where(yte == legit)[0] if K.in_attack_scope(Xte[i])]
    gap = K.IDX["tcp.time_delta"]
    for name in args.models.split(","):
        rows = []
        for seed in (42, 43, 44):
            rng = np.random.default_rng(seed + 9000)
            grid = candidate_changes(CSET, rng, BUDGET)
            pairs = [(i, c[rng.integers(len(c))] + 0.0) for i in rows_legit
                     if len(c := valid_candidates(Xte[i], grid, BUDGET, config.NORMAL_CLASS))]
            idx, V = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
            parts = P3.training_parts(ytr, vb["groups_train"], seed)
            A, ay, _ = P3.make_training_samples(
                P3.part_models(name, Xtr, ytr, parts, seed), Xtr, ytr, parts, test_keys, classes,
                CSET, BUDGET, PER_CLASS, seed)
            wanted = {int(c): int(n) for c, n in zip(*np.unique(ay, return_counts=True))}
            R, ry = random_samples(Xtr, ytr, wanted, test_keys, classes, np.random.default_rng(seed + 5000))
            for kind, (S, sy) in {"none": (A[:0], ay[:0]), "adversarial": (A, ay), "random": (R, ry)}.items():
                m = fit_model(name, np.vstack([Xtr, S]), np.concatenate([ytr, sy]), seed)
                clean = m.predict(Xte[idx]) != legit
                alarm = m.predict(V) != legit
                short = V[:, gap] - Xte[idx, gap] <= 1.0
                ok = ~clean
                rows.append({"model": name, "seed": seed, "added": kind, "packets": len(idx),
                             "alarm_unchanged_pct": round(100 * clean.mean(), 2),
                             "alarm_changed_pct": round(100 * alarm[ok].mean(), 2),
                             "alarm_changed_up_to_1s_pct": round(100 * alarm[ok & short].mean(), 2)})
                log(str(rows[-1]))
        save_table(pd.DataFrame(rows), f"false_alarms_{name}", log, subdir="audit")
    log.save()


if __name__ == "__main__":
    main()
