"""
independent_checks.py — a sceptical re-check of O1-O4 (final audit).

    python3 src/independent_checks.py                        # everything
    python3 src/independent_checks.py --only E --models MLP  # one part, one model

It reads the data and the saved results, and never changes either. Its attack
(part E) is written separately from constraints.py / phase2_attacks.py on
purpose, so a mistake there is not repeated here.

  A  raw files: checksums, size, labels, missing values, duplicates
  B  O1: retrain on Variant B and compare with the saved baseline table
  C  O3: trace every defence training sample back to a TRAINING row
  D  near-copies: test rows that match a training row on all but timing,
     and the score when those are kept apart (stricter split)
  E  a much stronger attacker (thousands of tries instead of 120), and how
     long it must wait: attack success by longest extra delay
  H  O4: recompute the trade-off table from the O3 table

To run parts side by side, give each a share of the processor, e.g.
    LOKY_MAX_CPU_COUNT=3 OMP_THREAD_LIMIT=3 python3 src/independent_checks.py --only D

"Report" constraint set only. Writes results/audit/.
"""
import argparse
import hashlib
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

import config
import constraints as K
import phase3_defence as P3
from data_loader import encode, load_raw, variant_b
from models import MODEL_NAMES, fit_model
from utils import Logger, save_table

log = Logger("independent_checks")   # renamed per part in main()
RES = config.PROJECT_ROOT / "results"
T, TL, ML, KA, MT = (K.FEATURES.index(f) for f in
                     ("tcp.time_delta", "tcp.len", "mqtt.len", "mqtt.kalive", "mqtt.msgtype"))
CLIENT_TYPES = [1, 3, 6, 8, 10, 12, 14]     # packets a client sends (MQTT 3.1.1, 2.2.1)
VARIABLE_LENGTH = [1, 3, 8, 10]             # of those, the ones that can be longer
ATTACKS = ["dos", "flood", "bruteforce", "malformed", "slowite"]


def head(letter, text):
    log("\n" + "=" * 72); log(f"{letter}. {text}"); log("=" * 72)


def macro(y, p):
    return f1_score(y, p, average="macro", labels=list(range(6)), zero_division=0)


# --------------------------------------------------------------------------- A
def check_files():
    head("A", "RAW FILES")
    raws = {}
    for p in (config.FULL_CSV, config.TRAIN_CSV, config.TEST_CSV):
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        r = raws[p.name] = load_raw(p)
        blank = int((r.apply(lambda s: s.str.strip()) == "").sum().sum())
        log(f"{p.name}: {p.stat().st_size:,} bytes  sha256 {h}")
        log(f"   rows {len(r):,}  columns {r.shape[1]}  blank cells {blank}  "
            f"exact duplicate rows {int(r.duplicated().sum()):,}")
    full = raws[config.FULL_CSV.name]
    counts = full[config.LABEL_COL].value_counts()
    log(counts.to_string()); log(f"largest / smallest class = {counts.max() / counts.min():.1f}")
    const = sorted(c for c in full.columns if full[c].nunique() == 1)
    log(f"constant columns: {len(const)}; same 12 as config: "
        f"{const == sorted(config.BRIEF_CONSTANT_COLS)}")


# --------------------------------------------------------------------------- B
def check_o1(d, names):
    head("B", "O1: RETRAIN ON VARIANT B, COMPARE WITH THE SAVED TABLE")
    t = pd.read_csv(RES / "phase1" / "tables" / "baseline_results.csv")
    for m in names:
        new = macro(d["yte"], fit_model(m, d["Xtr"], d["ytr"]).predict(d["Xte"]))
        old = float(t[(t.variant == "B") & (t.model == m)].test_macro_f1.iloc[0])
        log(f"   {m:12s} macro F1 now {new:.4f}  saved {old:.4f}  same: {abs(new - old) < 5e-5}")


# --------------------------------------------------------------------------- C
def check_o3_samples(d, names, seed=42):
    head("C", f"O3: WHERE DO THE DEFENCE TRAINING SAMPLES COME FROM? (seed {seed})")
    Xtr, ytr, Xte, yte = d["Xtr"], d["ytr"], d["Xte"], d["yte"]
    log(f"   groups in both train and test: {len(set(map(bytes, Xtr)) & set(map(bytes, Xte)))}")
    parts = P3.training_parts(ytr, d["groups"], seed)
    for i, (fit_i, held_i) in enumerate(parts):
        both = {Xtr[j].tobytes() for j in fit_i} & {Xtr[j].tobytes() for j in held_i}
        log(f"   part {i}: model learns {len(fit_i):,} rows, {len(held_i):,} are attacked; "
            f"identical packets in both: {len(both)}")
    fixed = [i for i in range(Xtr.shape[1]) if i not in (T, TL, ML, KA)]
    test_keys = P3.row_keys(Xte)
    for m in names:
        models = P3.part_models(m, Xtr, ytr, parts, seed)
        A, ay, dropped = P3.make_training_samples(models, Xtr, ytr, parts, test_keys,
                                                  d["classes"], "report", 120, 1200, seed)
        from_train = 0
        for a, c in zip(A, ay):
            src = (ytr == c) & (Xtr[:, fixed] == a[fixed]).all(1) & (Xtr[:, T] <= a[T] + 1e-12) \
                & (Xtr[:, ML] <= a[ML]) & np.isclose(
                    a[TL] - Xtr[:, TL], a[ML] - Xtr[:, ML] + ((a[ML] > 127) & (Xtr[:, ML] <= 127)))
            from_train += bool(src.any())
        in_test = sum((a + 0.0).tobytes() in test_keys for a in A)
        saved = joblib.load(P3.MODELS_OUT / f"{m}_def_report.joblib")
        again = fit_model(m, np.vstack([Xtr, A]), np.concatenate([ytr, ay]), seed)
        same = float(np.mean(saved.predict(Xte) == again.predict(Xte)))
        log(f"   {m:12s} {len(A):4d} samples; reachable from a training row: {from_train}; equal to a "
            f"test row: {in_test} ({dropped} were dropped); rebuilt defended model agrees with the "
            f"saved one on {100 * same:.2f}% of test rows")


# --------------------------------------------------------------------------- D
def check_near_copies(d, names):
    tag = "" if len(names) == 3 else "_" + "_".join(names)
    head("D", "NEAR-COPIES: SAME PACKET, DIFFERENT TIMING")
    X, y = np.vstack([d["Xtr"], d["Xte"]]), np.concatenate([d["ytr"], d["yte"]])
    shape = pd.factorize(pd.Series([r.tobytes() for r in np.delete(X, T, axis=1)]))[0]
    n = len(d["ytr"])
    near = np.isin(shape[n:], shape[:n])
    log(f"   distinct packet shapes ignoring timing: {shape.max() + 1:,} in {len(X):,} rows")
    log(f"   Variant B test rows whose shape (all but timing) is also in training: "
        f"{near.sum():,} of {len(near):,} = {100 * near.mean():.2f}%")
    rows = []
    for i, c in enumerate(d["classes"]):
        m = d["yte"] == i
        rows.append({"class": c, "test_rows": int(m.sum()), "near_copy_pct": round(100 * near[m].mean(), 2)})
    log(pd.DataFrame(rows).to_string(index=False))

    log("\n   Stricter split: a packet shape is only ever on one side (5 different splits)")
    out = []
    for s in range(42, 47):
        fold = np.empty(len(X), int)
        for k, (_, idx) in enumerate(StratifiedGroupKFold(10, shuffle=True, random_state=s)
                                     .split(X, y, shape)):
            fold[idx] = k
        te = fold < 3
        for m in names:
            p = fit_model(m, X[~te], y[~te]).predict(X[te])
            r = {"split": s, "model": m, "test_rows": int(te.sum()), "macro_f1": round(macro(y[te], p), 4)}
            for i, c in enumerate(d["classes"]):
                mm = y[te] == i
                r[c] = f"{100 * np.mean(p[mm] == i):.1f}% of {mm.sum()}" if mm.any() else "none"
            out.append(r)
    out = pd.DataFrame(out)
    save_table(out, "strict_split" + tag, log, subdir="audit")
    log(out.to_string(index=False))

    log("\n   Ordinary Variant B, 5 different splits (how much does the split itself matter?)")
    out = []
    Xf, yf = d["full"]
    old = config.SEED
    for s in range(42, 47):
        config.SEED = s                       # variant_b reads the split seed from here
        v = variant_b(Xf, yf)
        config.SEED = old
        a, b = v["X_train"].to_numpy(float), v["X_test"].to_numpy(float)
        ya, yb = (v[k].map(d["to_int"]).to_numpy() for k in ("y_train", "y_test"))
        out.append({"split": s, **{m: round(macro(yb, fit_model(m, a, ya, 42).predict(b)), 4)
                                   for m in names}})
    out = pd.DataFrame(out)
    save_table(out, "split_variation" + tag, log, subdir="audit")
    log(out.to_string(index=False))


# ------------------------------------------------------------------ own attack
CAPS = (0.0, 0.001, 0.01, 0.1, 0.5, 1.0, 60.0)      # longest extra wait allowed, seconds
RAISE_TO = (0.001, 0.01, 0.1, 1.0, 10.0, 60.0)


def variants_of(x, cls):
    """Every allowed version of packet x on a dense grid (written independently)."""
    connect = x[MT] == 1
    # RAISE_TO: waits that bring the gap to exactly these values, as the main attack does. Without
    # them (before 2 Jan 2027, 13:30) the longest gap tried was about 45 s and not 60 s, so this
    # attack could do worse than the main one. test_dense_attack.py checks that it now covers it.
    extra = np.unique(np.r_[0.0, [c for c in CAPS if c], np.geomspace(1e-5, 60, 18 if connect else 54),
                            [t - x[T] for t in RAISE_TO if t > x[T]]])
    extra = extra[x[T] + extra <= 60.0 + 1e-9] if x[T] < 60 else np.array([0.0])
    pads = [0]
    if connect:
        pads += [1, 2, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 256, 512]
    elif x[MT] in VARIABLE_LENGTH:
        pads += [*range(1, 17), 20, 24, 28, 32, 40, 48, 56, 64, 80, 96, 112, 120, 128, 160, 192,
                 224, 256, 320, 384, 448, 512, 576, 640]
    if len(pads) > 1:
        pads.append(K.MQTT_LEN_CAP - x[ML])      # up to the limit exactly, as the main attack does
    pads = sorted({p for p in pads if p == 0 or (p > 0 and x[ML] + p <= K.MQTT_LEN_CAP)})
    kas = [x[KA]] + ([0, 1, 10, 60, 300, 3600, 65535] if connect and cls != "slowite" else [])
    D, P, A = (g.ravel() for g in np.meshgrid(extra, pads, kas, indexing="ij"))
    V = np.repeat(x[None], len(D), axis=0)
    V[:, T] += D
    V[:, KA] = A
    V[:, ML] += P
    V[:, TL] += P
    V[:, TL] += (V[:, ML] > 127) & (x[ML] <= 127)   # lengths above 127 take a second length byte
    return V[1:], D[1:]                        # the first one is the unchanged packet


def shortest_wait(model, d, cls):
    """For each attacked packet: the shortest extra wait that gets it through (inf = never)."""
    Xte, yte, legit = d["Xte"], d["yte"], d["legit"]
    i = np.where((yte == d["to_int"][cls]) & np.isin(Xte[:, MT], CLIENT_TYPES))[0]
    i = i[model.predict(Xte[i]) != legit]
    if len(i) > 1200:
        i = np.random.default_rng(7).choice(i, 1200, replace=False)
    best = []
    for s in range(0, len(i), 100):
        pairs = [variants_of(Xte[j], cls) for j in i[s:s + 100]]
        ok = model.predict(np.vstack([v for v, _ in pairs])) == legit
        at = 0
        for _, extra in pairs:
            hit = ok[at:at + len(extra)]; at += len(extra)
            best.append(extra[hit].min() if hit.any() else np.inf)
    return np.array(best)


def models_for(d, name, seed):
    """Undefended and defended model: seed 42 from O3's files, others rebuilt the same way."""
    if seed == 42:
        return [joblib.load(P3.MODELS_OUT / f"{name}_{f}.joblib") for f in ("base", "def_report")]
    Xtr, ytr = d["Xtr"], d["ytr"]
    parts = P3.training_parts(ytr, d["groups"], seed)
    A, ay, _ = P3.make_training_samples(P3.part_models(name, Xtr, ytr, parts, seed), Xtr, ytr, parts,
                                        P3.row_keys(d["Xte"]), d["classes"], "report", 120, 1200, seed)
    return [fit_model(name, Xtr, ytr, seed),
            fit_model(name, np.vstack([Xtr, A]), np.concatenate([ytr, ay]), seed)]


def check_strong(d, name, seed=42):
    head("E", f"A STRONGER ATTACKER: {name} (dense grid, seed {seed}, report set)")
    x = d["Xte"][(d["yte"] == d["to_int"]["dos"]) & (d["Xte"][:, MT] == 3)][0]
    log(f"   tries per PUBLISH packet: {len(variants_of(x, 'dos')[0]):,} (the project used 120)")
    rows = []
    for kind, model in zip(("undefended", "defended"), models_for(d, name, seed)):
        w = {c: shortest_wait(model, d, c) for c in ATTACKS}
        log(f"   {kind}: packets attacked " + ", ".join(f"{c} {len(w[c])}" for c in ATTACKS))
        for cap in CAPS:
            r = {"model": name, "seed": seed, "state": kind, "max_extra_wait_s": cap}
            r.update({c: 100 * float(np.mean(w[c] <= cap + 1e-12)) for c in ATTACKS})
            r["mean"] = np.mean([r[c] for c in ATTACKS])
            r["mean_no_malformed"] = np.mean([r[c] for c in ATTACKS if c != "malformed"])
            rows.append(r)
    out = pd.DataFrame(rows)
    out[out.columns[4:]] = out[out.columns[4:]].round(2)
    save_table(out, f"strong_attack_{name}_seed{seed}", log, subdir="audit")
    log(out.to_string(index=False))


# --------------------------------------------------------------------------- H
def check_o4():
    head("H", "O4: RECOMPUTE THE TRADE-OFF TABLE FROM THE O3 TABLES")
    o3 = pd.read_csv(RES / "phase3" / "tables" / "o3_defence_per_seed.csv")
    o4 = pd.read_csv(RES / "phase4" / "tables" / "o4_tradeoff.csv")
    for cset in ("extended", "report"):
        g = o3[(o3.constraint_set == cset) & (o3.defence == "adversarial_training")]
        for m in MODEL_NAMES:
            r = g[g.model == m]
            rob = 100 - r[["known_after", "unseen_after"]].max(axis=1)
            line = (f"   {cset:8s} {m:12s} clean F1 {r.f1_after.mean():.4f}  robustness {rob.mean():.2f} "
                    f"({rob.min():.2f}-{rob.max():.2f})")
            if cset == "extended":
                s = o4[(o4.model == m) & (o4.variant == "defended")].iloc[0]
                ok = abs(s.clean_macro_f1 - r.f1_after.mean()) < 1e-4 and abs(s.robustness_pct - rob.mean()) < .01
                line += f"  | saved {s.clean_macro_f1:.4f}, {s.robustness_pct:.2f}  same: {ok}"
            log(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="A,B,C,D,E,H")
    ap.add_argument("--models", default=",".join(MODEL_NAMES))
    ap.add_argument("--seeds", default="42", help="part E only, e.g. 42,43,44")
    args = ap.parse_args()
    want, names = set(args.only.upper().split(",")), args.models.split(",")
    log.name += "_" + "".join(sorted(want)) + ("" if len(names) == 3 else "_" + "_".join(names))
    t0 = time.time()
    if "A" in want:
        check_files()
    X, y, _ = encode(load_raw(config.FULL_CSV))
    assert list(X.columns) == K.FEATURES
    v = variant_b(X, y)
    classes = sorted(y.unique()); to_int = {c: i for i, c in enumerate(classes)}
    d = {"Xtr": v["X_train"].to_numpy(float) + 0.0, "ytr": v["y_train"].map(to_int).to_numpy(),
         "Xte": v["X_test"].to_numpy(float) + 0.0, "yte": v["y_test"].map(to_int).to_numpy(),
         "groups": v["groups_train"], "classes": classes, "to_int": to_int,
         "legit": to_int[config.NORMAL_CLASS], "full": (X, y)}
    for letter, f in (("B", check_o1), ("C", check_o3_samples), ("D", check_near_copies),
                      ("E", check_strong)):
        if letter in want:
            f(d, names) if letter in "BCD" else [f(d, m, int(s)) for m in names for s in args.seeds.split(",")]
            log(f"   [{(time.time() - t0) / 60:.1f} min]")
    if "H" in want:
        check_o4()
    log.save()


if __name__ == "__main__":
    main()
