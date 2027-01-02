"""
ids2020_baseline.py - O1 on a second dataset, MQTT-IoT-IDS2020 (Hindy et al., 2021).

    python3 src/ids2020_baseline.py            # everything
    python3 src/ids2020_baseline.py --counts   # only describe the data, no models

Detection only: no attacks and no defence. The design was fixed on 2 January 2027
before any score was seen. The raw files are only read.

DATA   packet_features/*.csv. Five classes: normal (is_attack = 0 in any file) and the
       attack rows (is_attack = 1) of each of the four attack files.
FIELDS Kept, because MQTTset has the same kind of field: TCP flags, packet length, the
       MQTT type, length and login flags, and the time since the previous packet of the
       same connection (worked out here from the timestamps, like tcp.time_delta; a
       new opening packet starts a new connection, also when the port is used again).
       Left out, because they identify a machine or a place in the test network and
       not behaviour: timestamp, IP addresses, ports, time-to-live, protocol name.
       A field that is not in the packet becomes -1. Constant fields are dropped.
ROWS   At most PER_CLASS rows per class are drawn at random (seed 42), because two
       classes have 10 and 20 million rows.
SPLITS 70/30, same three models and settings as on MQTTset:
       random        rows drawn from the raw data, split at random (what is often done)
       connection    the same rows, but one connection is only ever on one side
       deduplicated  one row per (feature values, label) and identical values only on
                     one side: the rule used for MQTTset, so this is the main result
CROSS  Train on one dataset and test on the other, legitimate against brute force (the
       only attack type they share), using only fields that both have.

SMALL CLASS  scan_sU has only 23 distinct rows, below the project's minimum of 100
       (config.MIN_UNIQUE_WARN), so macro F1 is also given without it.

ADDED AFTER THE FIRST RUN, to explain the scores and not to choose between settings:
       the best accuracy any model could reach on the same rows, and the random forest
       without the time gap. The first run (2 January 2027, 11:27) had joined connections
       that used the same port again, which gave false time gaps; its scores are withdrawn.

Writes results/ids2020/.
"""
import argparse
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

import config
import evaluate as ev
from data_loader import encode, load_raw, variant_b
from models import MODEL_NAMES, fit_model
from utils import Logger, save_table

log = Logger("ids2020_baseline")
SUB = "ids2020"
DIR = Path(os.environ.get("IDS2020_DIR", Path.home() / "Downloads" / "P1" / "Datasets"
                          / "MQTT-IoT-IDS2020" / "packet_features"))
FILES = ["normal", "scan_A", "scan_sU", "mqtt_bruteforce", "sparta"]
CLASSES = ["normal", "mqtt_bruteforce", "scan_A", "scan_sU", "sparta"]
PER_CLASS = 50_000
TCP = ["res", "ns", "cwr", "ecn", "urg", "ack", "push", "reset", "syn", "fin"]
MQTT = ["messagetype", "messagelength", "flag_uname", "flag_passwd", "flag_retain",
        "flag_qos", "flag_willflag", "flag_clean", "flag_reserved"]
NUM = ["ip_len"] + [f"tcp_flag_{f}" for f in TCP] + [f"mqtt_{f}" for f in MQTT]
CONN = ["src_ip", "dst_ip", "src_port", "dst_port", "protocol"]


def read_file(name):
    """One CSV as numbers, with the time since the previous packet of each connection."""
    ids, parts = {}, []
    for c in pd.read_csv(DIR / f"{name}.csv", dtype=str, keep_default_na=False, chunksize=1_000_000,
                         usecols=["timestamp", "src_ip", "dst_ip", "protocol", "src_port",
                                  "dst_port", "is_attack"] + NUM):
        c = c[c["is_attack"] != "is_attack"]                    # header lines repeated in the file
        t = c["timestamp"].str
        out = pd.DataFrame({k: pd.to_numeric(c[k].replace("", "-1")).astype("int32") for k in NUM})
        out["us"] = ((t[12:14].astype("int64") * 3600 + t[15:17].astype("int64") * 60
                      + t[18:20].astype("int64")) * 1_000_000 + t[21:27].astype("int64")
                     + t[3:5].astype("int64") * 86_400_000_000)
        # one number per connection: the two ends in a fixed order, so both directions match.
        # TCP (and what runs on it) and the rest are kept apart.
        a, b = c["src_ip"] + ":" + c["src_port"], c["dst_ip"] + ":" + c["dst_port"]
        key = (a.where(a < b, b) + "|" + b.where(a < b, a)
               + np.where(out["tcp_flag_ack"] >= 0, "|tcp", "|other"))
        codes, names = pd.factorize(key)
        out["conn"] = np.array([ids.setdefault(n, len(ids)) for n in names], dtype="int32")[codes]
        out["attack"] = c["is_attack"].astype("int8")
        parts.append(out)
    d = pd.concat(parts, ignore_index=True)
    d = d.sort_values(["conn", "us"], kind="stable")
    # The brute-force tool uses the same port numbers again and again. As in Wireshark, an opening
    # packet (SYN without ACK) starts a new connection; a SYN right after a SYN is a repeat of it.
    opening = (d["tcp_flag_syn"] == 1) & (d["tcp_flag_ack"] == 0)
    first = d["conn"].ne(d["conn"].shift())
    d["conn"] = (first | (opening & ~opening.shift(fill_value=False))).cumsum().to_numpy() - 1
    gap = d["us"].diff().where(d["conn"].eq(d["conn"].shift()), 0)
    d["time_gap"] = gap / 1e6
    d["label"] = np.where(d["attack"] == 1, CLASSES.index(name), 0).astype("int8")
    return d.drop(columns=["us", "attack"]), int(d["conn"].max()) + 1


def load(rng):
    """Random rows per class from the raw data, and the same from the distinct rows."""
    feats = ["time_gap"] + NUM
    raw, uniq, base, desc = [], [], 0, []
    for name in FILES:
        t0 = time.time()
        d, n_conn = read_file(name)
        d["conn"] += base
        base += n_conn
        for lab, g in d.groupby("label"):
            u = g.drop_duplicates(feats)
            raw.append(g.iloc[np.sort(rng.choice(len(g), min(len(g), 4 * PER_CLASS), replace=False))]
                       .assign(weight=len(g)))
            uniq.append(u)
            desc.append({"file": name, "class": CLASSES[lab], "rows": len(g),
                         "connections": g["conn"].nunique(), "distinct_rows": len(u),
                         "distinct_rows_without_time_gap": len(g.drop_duplicates(NUM))})
        log(f"  {name}: {len(d):,} rows, {n_conn:,} connections  ({time.time() - t0:.0f} s)")
    desc = pd.DataFrame(desc)
    save_table(desc, "ids2020_counts", log, subdir=SUB)
    log(desc.to_string(index=False))

    uniq = pd.concat(uniq, ignore_index=True).drop_duplicates(feats + ["label"])
    counts = uniq.groupby(feats, sort=False)["label"].transform("size")
    log(f"  distinct (values, label) rows: {len(uniq):,}; with values that carry several labels: "
        f"{int((counts > 1).sum()):,}")
    # shapes: everything except timing
    sh = uniq.drop_duplicates(NUM + ["label"])
    log(f"  distinct packet shapes without timing: {len(sh.drop_duplicates(NUM)):,}; "
        f"used by more than one class: {int((sh.groupby(NUM).size() > 1).sum()):,}")

    # raw sample: 'normal' comes from all files in proportion to its rows there
    take = []
    for lab in range(len(CLASSES)):
        gs = [g for g in raw if g["label"].iloc[0] == lab]
        total = sum(g["weight"].iloc[0] for g in gs)
        n = min(PER_CLASS, total)
        for g in gs:
            k = min(len(g), int(round(n * g["weight"].iloc[0] / total)))
            take.append(g.iloc[np.sort(rng.choice(len(g), k, replace=False))])
    raw = pd.concat(take, ignore_index=True)
    ded = []
    for lab, g in uniq.groupby("label"):
        ded.append(g.iloc[np.sort(rng.choice(len(g), min(len(g), PER_CLASS), replace=False))])
    ded = pd.concat(ded, ignore_index=True)
    const = [f for f in feats if raw[f].nunique() == 1 and ded[f].nunique() == 1]
    log(f"  constant fields dropped: {const}")
    return raw, ded, [f for f in feats if f not in const]


def grouped(y, groups, seed):
    fold = np.empty(len(y), int)
    for k, (_, i) in enumerate(StratifiedGroupKFold(10, shuffle=True, random_state=seed).split(y, y, groups)):
        fold[i] = k
    return fold < 3


def evaluate(name, X, y, groups, feats):
    """5-fold check on the training rows, then the test rows once."""
    if groups is None:
        fold = np.empty(len(y), int)
        for k, (_, i) in enumerate(StratifiedKFold(10, shuffle=True, random_state=config.SEED).split(y, y)):
            fold[i] = k
        te = fold < 3
    else:
        te = grouped(y, groups, config.SEED)
        assert not set(groups[te]) & set(groups[~te]), "a group is on both sides"
    Xtr, ytr, Xte, yte = X[~te], y[~te], X[te], y[te]
    seen = {r.tobytes() for r in Xtr}
    overlap = 100 * np.mean([r.tobytes() in seen for r in Xte])
    d = pd.DataFrame({"v": [r.tobytes() for r in X], "y": y})
    pairs = d.groupby(["v", "y"]).size().groupby("v")
    mixed = pairs.sum()[pairs.size() > 1].sum()
    log(f"\n  {name}: {100 * mixed / len(y):.2f}% of rows have values that carry more than one label; "
        f"best possible accuracy {100 * pairs.max().sum() / len(y):.2f}%")
    log(f"--- {name}: train {len(ytr):,}  test {len(yte):,}  test rows also in training {overlap:.2f}% ---")
    res, per = [], []
    for m in MODEL_NAMES:
        t0 = time.time()
        if groups is None:
            cv = StratifiedKFold(5, shuffle=True, random_state=config.SEED).split(Xtr, ytr)
        else:
            cv = StratifiedGroupKFold(5, shuffle=True, random_state=config.SEED).split(Xtr, ytr, groups[~te])
        f = [ev.scores(ytr[b], fit_model(m, Xtr[a], ytr[a]).predict(Xtr[b]), CLASSES_EV)["macro_f1"] for a, b in cv]
        s = ev.scores(yte, fit_model(m, Xtr, ytr).predict(Xte), CLASSES_EV)
        res.append({"split": name, "model": m, "train_rows": len(ytr), "test_rows": len(yte),
                    "test_rows_also_in_train_pct": round(overlap, 2),
                    "cv_macro_f1": f"{np.mean(f):.4f} ± {np.std(f, ddof=1):.4f}",
                    "macro_f1": round(s["macro_f1"], 4),
                    "macro_f1_without_scan_sU": round(np.mean([s[f"f1_{c}"] for c in CLASSES_EV if c != "scan_sU"]), 4),
                    "accuracy": round(s["accuracy"], 4),
                    "false_positive_rate": round(s["fpr"], 4)})
        for c, show in zip(CLASSES_EV, CLASSES):
            per.append({"split": name, "model": m, "class": show, "test_rows": s[f"support_{c}"],
                        "precision": round(s[f"precision_{c}"], 4), "recall": round(s[f"recall_{c}"], 4),
                        "f1": round(s[f"f1_{c}"], 4)})
        log(f"  {m:12s} macro F1 {s['macro_f1']:.4f}  cv {res[-1]['cv_macro_f1']}  ({time.time() - t0:.0f} s)")
    # explanation only: the same rows without the time gap
    Z = X.copy()
    Z[:, feats.index("time_gap")] = 0
    s = ev.scores(yte, fit_model("RandomForest", Z[~te], ytr).predict(Z[te]), CLASSES_EV)
    log(f"  RandomForest without the time gap: macro F1 {s['macro_f1']:.4f}, recall "
        + ", ".join(f"{b} {s[f'recall_{a}']:.3f}" for a, b in zip(CLASSES_EV, CLASSES)))
    return res, per


# evaluate.py measures false alarms on the class called config.NORMAL_CLASS
CLASSES_EV = [config.NORMAL_CLASS] + CLASSES[1:]


# ---------------------------------------------------------------- cross-dataset
SHARED = ["time_gap", "fin", "syn", "reset", "push", "ack", "urg", "mqtt_type", "mqtt_length",
          "user_name_flag", "password_flag", "clean_session_flag"]


def shared_mqttset(X):
    f = X["tcp.flags"].to_numpy().astype(int)
    bits = [(f >> b) & 1 for b in range(6)]                     # FIN SYN RST PSH ACK URG
    return np.column_stack([X["tcp.time_delta"], *bits, X["mqtt.msgtype"], X["mqtt.len"],
                            X["mqtt.conflag.uname"], X["mqtt.conflag.passwd"], X["mqtt.conflag.cleansess"]]).astype(float)


def shared_ids(d):
    """MQTTset writes 0 for 'not in this packet', so the same is done here."""
    cols = ["time_gap"] + [f"tcp_flag_{k}" for k in ("fin", "syn", "reset", "push", "ack", "urg")] \
        + ["mqtt_messagetype", "mqtt_messagelength", "mqtt_flag_uname", "mqtt_flag_passwd", "mqtt_flag_clean"]
    return np.maximum(d[cols].to_numpy(float), 0)


def distinct(X, y):
    d = pd.DataFrame(X).assign(y=y).drop_duplicates()
    X, y = d.drop(columns="y").to_numpy(float), d["y"].to_numpy()
    g = pd.factorize(pd.Series([r.tobytes() for r in X]))[0]
    te = grouped(y, g, config.SEED)
    return X[~te], y[~te], X[te], y[te]


def cross(ded):
    log("\n" + "=" * 72 + "\nCROSS-DATASET CHECK: legitimate (0) against brute force (1)\n" + "=" * 72)
    X, y, _ = encode(load_raw(config.FULL_CSV))
    keep = y.isin(["legitimate", "bruteforce"]).to_numpy()
    sets = {"MQTTset": distinct(shared_mqttset(X[keep]), (y[keep] == "bruteforce").astype(int).to_numpy())}
    d = ded[ded["label"].isin([0, 1]) & (ded["tcp_flag_ack"] >= 0)]     # MQTTset holds TCP packets only
    sets["MQTT-IoT-IDS2020"] = distinct(shared_ids(d), d["label"].to_numpy().astype(int))
    rows = []
    for a, (Xtr, ytr, _, _) in sets.items():
        log(f"  {a}: train {np.bincount(ytr)}, test {np.bincount(sets[a][3])} (legitimate, brute force)")
    for m in MODEL_NAMES:
        for a, (Xtr, ytr, _, _) in sets.items():
            model = fit_model(m, Xtr, ytr)
            for b, (_, _, Xte, yte) in sets.items():
                s = ev.scores(yte, model.predict(Xte), [config.NORMAL_CLASS, "bruteforce"])
                rows.append({"model": m, "trained_on": a, "tested_on": b, "macro_f1": round(s["macro_f1"], 4),
                             "bruteforce_recall": round(s["recall_bruteforce"], 4),
                             "false_positive_rate": round(s["fpr"], 4)})
    out = pd.DataFrame(rows)
    save_table(out, "cross_dataset", log, subdir=SUB)
    log(out.to_string(index=False))
    log("  fields used: " + ", ".join(SHARED))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--counts", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    log("=" * 72 + "\nO1 ON A SECOND DATASET: MQTT-IoT-IDS2020\n" + "=" * 72)
    raw, ded, feats = load(np.random.default_rng(config.SEED))
    log(f"  fields used ({len(feats)}): " + ", ".join(feats))
    for n, d in (("raw sample", raw), ("distinct sample", ded)):
        log(f"  {n}: " + ", ".join(f"{c} {int((d['label'] == i).sum()):,}" for i, c in enumerate(CLASSES)))
    if not args.counts:
        res, per = [], []
        key = pd.factorize(pd.Series([r.tobytes() for r in ded[feats].to_numpy(float)]))[0]
        for name, d, g in (("random", raw, None), ("connection", raw, raw["conn"].to_numpy()),
                           ("deduplicated", ded, key)):
            r, p = evaluate(name, d[feats].to_numpy(float), d["label"].to_numpy().astype(int), g, feats)
            res += r
            per += p
        res, per = pd.DataFrame(res), pd.DataFrame(per)
        save_table(res, "ids2020_results", log, subdir=SUB)
        save_table(per, "ids2020_per_class", log, subdir=SUB)
        log("\n" + res.to_string(index=False))
        log("\n" + per.pivot_table(index=["split", "model"], columns="class", values="recall").to_string())
        cross(ded)
    log(f"\nTotal {(time.time() - t0) / 60:.1f} min")
    log.save()


if __name__ == "__main__":
    main()
