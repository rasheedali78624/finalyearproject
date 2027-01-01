"""
phase3_defence.py — Objective O3: a constraint-aware robust detection framework,
re-attacked after it has been trained.

    python3 src/phase3_defence.py --harden            # does not need phase2 first
    python3 src/phase3_defence.py --seeds 42          # one repeat only (faster)

REWRITTEN 1 Jan 2027. The first version made its training samples from TEST
rows and then tested on the same rows, with the same list of changes. Now:

1. Training samples come from TRAINING rows only. The training data is cut into
   3 parts. A model learns on two parts, and the third part (rows it has never
   seen) is attacked. This is done three times so every part is used once. The
   test set is never touched here.
2. Primary defence, ADVERSARIAL TRAINING: the packets that got through are added
   to the training data with their TRUE attack label and the model is retrained.
3. Secondary defence, FEATURE HARDENING (--harden): the same, but also without
   the fields in HARDEN_DROP.
4. The undefended and defended models face exactly the same attacks, on the test set:
     known  = the O2 list of changes. The training samples used this same list.
     unseen = delays, paddings and keep-alives drawn from the whole allowed
              range, which the defence was not trained on. The harder test.
5. Everything is repeated for several seeds (model, parts, sampled packets and
   the unseen list change; the Variant B train/test split stays fixed), so each
   figure has a mean and a range.

Table columns (attack figures are % of detected attack packets that get through,
averaged over the five attack classes):
  known_before / known_after     attack success with the known list
  unseen_before / unseen_after   attack success with the unseen list
  old_samples_after   share of the disguises that beat the undefended model
                      (known list) which still beat the defended one
  end_to_end_after    unseen list, also counting attack packets the defended
                      model misses without any attack
Writes results/phase3/tables/ and, for O4, results/phase3/models/ (first seed).
"""
import argparse
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

import config
import constraints as K
import evaluate as ev
from data_loader import encode, load_raw, variant_b
from models import fit_model
from phase2_attacks import run_attack, unseen_changes
from utils import Logger, pct, save_table

log = Logger("phase3_defence")
# Fields hardening removes: the semantic shortcut (Phase 1) plus its dependents.
HARDEN_DROP = ["mqtt.qos", "mqtt.msgid", "mqtt.hdrflags"]
N_PARTS = 3
MODELS_OUT = config.PROJECT_ROOT / "results" / "phase3" / "models"


class Sliced:
    """A model trained on some of the columns, usable on rows with all of them."""

    def __init__(self, model, keep):
        self.model, self.keep = model, keep

    def predict(self, X):
        return self.model.predict(np.asarray(X)[:, self.keep])


def macro_f1(model, X, y_int, classes):
    return ev.scores(y_int, model.predict(X), classes)["macro_f1"]


def mean_of(rows, col, skip=()):
    """Average of one result column over the attack classes that have a value."""
    vals = [r[col] for r in rows if r["class"] not in skip and not pd.isna(r.get(col))]
    return float(np.mean(vals)) if vals else float("nan")


def training_parts(ytr, groups, seed):
    """Cut the training rows into parts; rows with identical features stay together."""
    sgkf = StratifiedGroupKFold(n_splits=N_PARTS, shuffle=True, random_state=seed)
    return list(sgkf.split(np.zeros(len(ytr)), ytr, groups))


def part_models(mname, Xtr, ytr, parts, seed):
    """One model per part, each trained WITHOUT that part."""
    return [fit_model(mname, Xtr[fit_i], ytr[fit_i], seed) for fit_i, _ in parts]


def make_training_samples(models, Xtr, ytr, parts, test_keys, classes, cset, budget,
                          per_class, seed):
    """
    Successful disguises made from TRAINING rows only. Repeated vectors are kept
    once (as in Variant B), and any that happens to equal a test row is removed.
    Returns (X, y, number removed because they equal a test row).
    """
    advX, advY = [], []
    for model, (_, held_i) in zip(models, parts):
        _, vec, lab = run_attack(model, Xtr[held_i], ytr[held_i], classes, cset, budget,
                                 max(1, per_class // N_PARTS), np.random.default_rng(seed))
        advX += vec; advY += lab
    seen, keep, in_test = set(), [], 0
    for i, (v, c) in enumerate(zip(advX, advY)):
        key = v.tobytes()
        if key in test_keys:
            in_test += 1
        elif (key, c) not in seen:
            seen.add((key, c)); keep.append(i)
    X = np.array([advX[i] for i in keep]).reshape(-1, Xtr.shape[1])
    return X, np.array([advY[i] for i in keep], dtype=int), in_test


def row_keys(X):
    """Exact identity of each row (+0.0 turns -0.0 into 0.0 so they match)."""
    return {r.tobytes() for r in (np.asarray(X, dtype=float) + 0.0)}


def show(vals, digits):
    """mean (lowest to highest) over the seeds."""
    v = np.asarray(vals, dtype=float)
    if np.isnan(v).all():
        return "n/a"
    m = f"{np.nanmean(v):.{digits}f}"
    return m if len(v) == 1 else f"{m} ({np.nanmin(v):.{digits}f}-{np.nanmax(v):.{digits}f})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=120)
    ap.add_argument("--per-class", type=int, default=1200)
    ap.add_argument("--models", default="RandomForest,XGBoost,MLP")
    ap.add_argument("--sets", default="report,extended")
    ap.add_argument("--seeds", default="42,43,44", help="one full repeat per seed")
    ap.add_argument("--harden", action="store_true", help="also run feature-hardening defence")
    args = ap.parse_args()
    seeds = [int(s) for s in args.seeds.split(",")]
    csets = [c.strip() for c in args.sets.split(",")]
    names = [m.strip() for m in args.models.split(",")]
    t0 = time.time()

    X, y, _ = encode(load_raw(config.FULL_CSV))
    vb = variant_b(X, y)
    assert list(vb["X_train"].columns) == K.FEATURES, "feature order mismatch with constraints.py"
    classes = sorted(y.unique())
    legit_int = classes.index(config.NORMAL_CLASS)
    to_int = {c: i for i, c in enumerate(classes)}
    Xtr = vb["X_train"].to_numpy(dtype=float) + 0.0
    Xte = vb["X_test"].to_numpy(dtype=float) + 0.0
    ytr, yte = vb["y_train"].map(to_int).to_numpy(), vb["y_test"].map(to_int).to_numpy()
    test_keys = row_keys(Xte)
    keep = [i for i, f in enumerate(K.FEATURES) if f not in HARDEN_DROP]

    log("=" * 72)
    log("PHASE 3 (O3) — ADVERSARIAL TRAINING + RE-ATTACK")
    log("Training samples are made from TRAINING rows only; the test set only measures.")
    log(f"budget {args.budget}; up to {args.per_class}/class; seeds {seeds}; harden={args.harden}")
    log(f"train {len(ytr):,}  test {len(yte):,}")
    log("=" * 72)

    # old models must not survive into O4 if this run stops half way
    MODELS_OUT.mkdir(parents=True, exist_ok=True)
    for old in MODELS_OUT.glob("*.joblib"):
        old.unlink()

    rows, class_rows = [], []
    for seed in seeds:
        parts = training_parts(ytr, vb["groups_train"], seed)
        grids = {c: unseen_changes(c, np.random.default_rng(seed + 1000), 4 * args.budget)
                 for c in csets}
        cache = {(c, k): {} for c in csets for k in ("known", "unseen")}

        def attack(model, cset, kind):
            """Same rows, same changes, same order for every model with this seed."""
            return run_attack(model, Xte, yte, classes, cset, args.budget, args.per_class,
                              np.random.default_rng(seed),
                              grid=None if kind == "known" else grids[cset],
                              cache=cache[cset, kind])

        for mname in names:
            base = fit_model(mname, Xtr, ytr, seed)
            base_f1 = macro_f1(base, Xte, yte, classes)
            pmodels = part_models(mname, Xtr, ytr, parts, seed)
            log(f"\n### seed {seed}  {mname} — clean macro F1 undefended {base_f1:.4f}"
                f"  [{(time.time()-t0)/60:.1f} min]")
            if seed == seeds[0]:
                joblib.dump(base, MODELS_OUT / f"{mname}_base.joblib")
            for cset in csets:
                advX, advY, in_test = make_training_samples(
                    pmodels, Xtr, ytr, parts, test_keys, classes, cset, args.budget,
                    args.per_class, seed)
                # the rule this rewrite exists for: nothing from the test set in training
                assert not (row_keys(advX) & test_keys), "test rows in the defence training data"
                log(f"  [{cset}] {len(advX)} training samples, all made from training rows "
                    f"({in_test} dropped for matching a test row)")

                before, old = {}, None
                for kind in ("known", "unseen"):
                    before[kind], vec, _ = attack(base, cset, kind)
                    if kind == "known":
                        old = np.array(vec)

                Xat = np.vstack([Xtr, advX]); yat = np.concatenate([ytr, advY])
                defended = {"adversarial_training": fit_model(mname, Xat, yat, seed)}
                if seed == seeds[0]:
                    joblib.dump(defended["adversarial_training"],
                                MODELS_OUT / f"{mname}_def_{cset}.joblib")
                if args.harden:
                    defended["adv_training+feature_hardening"] = Sliced(
                        fit_model(mname, Xat[:, keep], yat, seed), keep)

                for dname, model in defended.items():
                    after = {k: attack(model, cset, k)[0] for k in ("known", "unseen")}
                    f1 = macro_f1(model, Xte, yte, classes)
                    r = {"seed": seed, "model": mname, "constraint_set": cset, "defence": dname,
                         "samples": len(advX), "f1_before": base_f1, "f1_after": f1,
                         "old_samples_after": (pct(int(np.sum(model.predict(old) == legit_int)), len(old))
                                               if len(old) else float("nan")),
                         "end_to_end_after": mean_of(after["unseen"], "end_to_end_miss_pct")}
                    for k in ("known", "unseen"):
                        r[f"{k}_before"] = mean_of(before[k], "attack_success_rate")
                        r[f"{k}_after"] = mean_of(after[k], "attack_success_rate")
                        r[f"{k}_after_no_malformed"] = mean_of(
                            after[k], "attack_success_rate", skip=("malformed",))
                        for b, a in zip(before[k], after[k]):
                            class_rows.append({
                                "seed": seed, "model": mname, "constraint_set": cset,
                                "defence": dname, "attack": k, "class": b["class"],
                                "packets_after": a["evaluated"],
                                "before": b.get("attack_success_rate", float("nan")),
                                "after": a.get("attack_success_rate", float("nan"))})
                    rows.append(r)
                    log(f"    {dname}: F1 {f1:.4f} ({f1-base_f1:+.4f}); "
                        f"known {r['known_before']:.2f}% -> {r['known_after']:.2f}%; "
                        f"unseen {r['unseen_before']:.2f}% -> {r['unseen_after']:.2f}%")

    raw = pd.DataFrame(rows)
    save_table(raw.round(4), "o3_defence_per_seed", log, subdir="phase3")
    by = ["model", "constraint_set", "defence"]
    summary = []
    for key, g in raw.groupby(by, sort=False):
        d = dict(zip(by, key))
        d["samples"] = show(g["samples"], 0)
        for c in ("f1_before", "f1_after"):
            d[c] = show(g[c], 4)
        for c in ("known_before", "known_after", "unseen_before", "unseen_after",
                  "unseen_after_no_malformed", "old_samples_after", "end_to_end_after"):
            d[c] = show(g[c], 2)
        summary.append(d)
    summary = pd.DataFrame(summary)
    save_table(summary, "o3_defence_results", log, subdir="phase3")

    per_class = []
    for key, g in pd.DataFrame(class_rows).groupby(by + ["attack", "class"], sort=False):
        d = dict(zip(by + ["attack", "class"], key))
        d.update(packets_after=show(g["packets_after"], 0), before=show(g["before"], 2),
                 after=show(g["after"], 2))
        per_class.append(d)
    per_class = pd.DataFrame(per_class)
    save_table(per_class, "o3_defence_per_class", log, subdir="phase3")

    log(f"\nSUMMARY — mean (lowest-highest) over {len(seeds)} seed(s)")
    for _, r in summary.iterrows():
        log(f"\n{r.model} | {r.constraint_set} | {r.defence} | {r.samples} samples")
        for c in summary.columns[4:]:
            log(f"    {c:26s} {r[c]}")
    log("\nPER CLASS — unseen changes, report set, adversarial training")
    pc = per_class[(per_class.attack == "unseen") & (per_class.constraint_set == "report")
                   & (per_class.defence == "adversarial_training")]
    log(pc[["model", "class", "packets_after", "before", "after"]].to_string(index=False))
    log(f"\nTotal {(time.time()-t0)/60:.1f} min")
    log.save()


if __name__ == "__main__":
    main()
