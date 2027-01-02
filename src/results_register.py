"""
results_register.py — one list of every number the report may use, read from the saved result files.

    python3 src/results_register.py

Nothing is typed in by hand: each value is read, or averaged, from the file named
in its row. Run it again after any experiment is repeated.

Writes docs/final/MASTER_RESULTS_REGISTER.csv and .md, and joins the per-seed files of
the dense attack into results/audit/tables/strong_attack_all_seeds.csv.
"""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES, OUT = ROOT / "results", ROOT / "docs" / "final"
NAMES = {"RandomForest": "Random Forest", "XGBoost": "XGBoost", "MLP": "MLP"}
B = "MQTTset, de-duplicated split"
rows = []


def read(p):
    return pd.read_csv(RES / p, encoding="utf-8-sig")


def add(group, exp, data, model, cond, seeds, metric, value, source):
    n = 1 + sum(r["Result ID"].startswith(group + "-") for r in rows)
    rows.append({"Result ID": f"{group}-{n:03d}", "Experiment": exp, "Dataset": data,
                 "Model": NAMES.get(model, model), "Attack / defence condition": cond, "Seed(s)": seeds,
                 "Metric": metric, "Verified value": value, "Source file": "results/" + source})


def mr(v, d=2):
    """mean (lowest to highest), rounding halves up as a reader would"""
    v = np.asarray(v, float)
    f = lambda x: f"{np.floor(x * 10 ** d + 0.5 + 1e-9) / 10 ** d:.{d}f}"
    return f"{f(v.mean())} ({f(v.min())}-{f(v.max())})"


# ---------- data and duplicates ----------
s = "phase1/tables/variant_b_summary.csv"
for r in read(s).to_dict("records"):
    add("DATA", "De-duplicated split", B, "-", f"class {r['class']}", "42", "training rows / test rows", f"{int(r['train_rows']):,} / {int(r['test_rows']):,}", s)
s = "audit/tables/near_copies_summary.csv"
for r in read(s).to_dict("records"):
    add("DATA", "Copies shared by training and test rows", "MQTTset", "-", r["check"], "42", "test rows affected (%)", f"{r['pct']:.2f} ({int(r['rows']):,} of {int(r['of']):,})", s)
s = "audit/tables/near_copies_by_class.csv"
for r in read(s).to_dict("records"):
    add("DATA", "Near copies by class", B, "-", f"class {r['class']}", "42", "differ in time only / one field / one or two fields (%)",
        f"{r['time_only_pct']:.2f} / {r['one_field_pct']:.2f} / {r['one_or_two_fields_pct']:.2f}", s)
s = "audit/tables/template_counts.csv"
for r in read(s).to_dict("records"):
    add("DATA", "Distinct packets apart from time gap and message ID", "MQTTset, de-duplicated", "-", f"class {r['class']}", "-", "records / templates", f"{int(r['records']):,} / {int(r['templates']):,}", s)
s = "phase1/tables/no_mqtt_rows.csv"
for r in read(s).to_dict("records"):
    add("DATA", "Rows without an MQTT message", "MQTTset, all rows", "-", f"class {r['class']}", "-", "rows without MQTT (%)", f"{r['no_mqtt_pct']:.2f}", s)

# ---------- O1 ----------
s = "phase1/tables/baseline_results.csv"
for r in read(s).to_dict("records"):
    ds = "MQTTset, published split" if r["variant"] == "A" else B
    for c, m in (("cv_macro_f1", "macro F1, cross-validation (mean ± SD, 15 folds)"), ("test_macro_f1", "macro F1, test"),
                 ("test_accuracy", "accuracy, test"), ("test_fpr", "false positive rate, test")):
        add("O1", "Baseline detection", ds, r["model"], "no attack", "42", m, r[c] if c.startswith("cv") else f"{r[c]:.4f}", s)
s = "phase1/tables/per_class_results.csv"
for r in read(s).query("variant == 'B'").to_dict("records"):
    add("O1", "Detection by class", B, r["model"], f"class {r['class']}", "42", "precision / recall / F1", f"{r['precision']:.4f} / {r['recall']:.4f} / {r['f1']:.4f}", s)
s = "phase1/tables/overfitting_train_vs_test.csv"
for r in read(s).query("variant == 'B'").to_dict("records"):
    add("O1", "Overfitting check", B, r["model"], "no attack", "42", "macro F1, training rows / test rows / gap", f"{r['train_macro_f1']:.4f} / {r['test_macro_f1']:.4f} / {r['macro_f1_gap']:.4f}", s)
s = "phase1/tables/variantA_memorisation_vs_ambiguity.csv"
for r in read(s).query("class_weights == 'balanced'").to_dict("records"):
    add("O1", "Memorised and ambiguous rows", "MQTTset, published split", r["model"], r["test_group"], "42", "share of test rows (%) / accuracy", f"{r['share_of_test_pct']:.2f} / {r['accuracy']:.4f}", s)
s = "phase1/tables/sensitivity_class_weighting.csv"
for r in read(s).to_dict("records"):
    add("O1", "Effect of class weights", "MQTTset, published split" if r["variant"] == "A" else B, r["model"], f"weights: {r['class_weights']}", "42", "macro F1, test", f"{r['test_macro_f1']:.4f}", s)
s = "audit/tables/split_variation.csv"
v = read(s)
for m in NAMES:
    add("O1", "Five ordinary splits", "MQTTset, de-duplicated", m, "identical records together", "splits 42-46", "macro F1, mean (range)", mr(v[m], 3), s)
s = "audit/tables/strict_split.csv"
v = read(s)
for m, g in v.groupby("model"):
    add("O1", "Five stricter splits (nearly the same split each time)", "MQTTset, de-duplicated", m, "records that differ only in time together", "splits 42-46", "macro F1, mean (range)", mr(g.macro_f1, 3), s)
for k, text in (("record", "identical records together"), ("shape", "records that differ only in time together"),
                ("template", "records that differ only in time or message ID together")):
    s = f"audit/tables/random_splits_{k}.csv"
    v = read(s)
    for m, g in v.groupby("model"):
        add("O1", "Twenty random group splits", "MQTTset, de-duplicated", m, text, "splits 0-19", "macro F1, mean (range)", mr(g.macro_f1, 3), s)
        add("O1", "Twenty random group splits", "MQTTset, de-duplicated", m, text, "splits 0-19", "macro F1, standard deviation", f"{g.macro_f1.std():.3f}", s)
        for c in [c for c in g if c.endswith("_recall")]:
            add("O1", "Twenty random group splits", "MQTTset, de-duplicated", m, text + f", class {c[:-7]}", "splits 0-19", "recall (%), mean (range)", mr(g[c], 1), s)
    w = v.pivot(index="split", columns="model", values="macro_f1").idxmax(axis=1).value_counts()
    add("O1", "Twenty random group splits", "MQTTset, de-duplicated", "all three", text, "splits 0-19", "splits won", ", ".join(f"{NAMES[m]} {int(w.get(m, 0))}" for m in NAMES), s)
s = "audit/tables/near_copies_scores.csv"
for r in read(s).to_dict("records"):
    add("O1", "Scores by similarity to training rows", B, r["model"], r["group"], "42", "test rows / accuracy", f"{int(r['test_rows']):,} / {r['accuracy']:.4f}", s)
s = "ids2020/tables/ids2020_results.csv"
for r in read(s).to_dict("records"):
    add("IDS", "Second dataset baseline", f"MQTT-IoT-IDS2020, {r['split']}", r["model"], "no attack", "42", "overlap (%) / macro F1 CV / test / test without UDP scan",
        f"{r['test_rows_also_in_train_pct']:.2f} / {r['cv_macro_f1']} / {r['macro_f1']:.4f} / {r['macro_f1_without_scan_sU']:.4f}", s)
s = "ids2020/tables/cross_dataset.csv"
for r in read(s).to_dict("records"):
    add("IDS", "Within and across datasets", f"{r['trained_on']} to {r['tested_on']}", r["model"], "legitimate against brute force", "42", "macro F1 / brute force recall / false positive rate",
        f"{r['macro_f1']:.4f} / {r['bruteforce_recall']:.4f} / {r['false_positive_rate']:.4f}", s)

# ---------- O2 ----------
s = "phase2/tables/o2_attack_results.csv"
v = read(s)
for (m, c), g in v.groupby(["model", "constraint_set"], sort=False):
    cond = "main set" if c == "report" else "extended set"
    g = g[~g["class"].str.startswith("MEAN")]
    for r in g.to_dict("records"):
        add("O2", "Evasion, 120 attempts per packet", B, m, f"{cond}, waits up to 60 s, class {r['class']}", "42", "attack success (%) / packets attacked", f"{r['attack_success_rate']:.2f} / {int(r['evaluated']):,}", s)
    add("O2", "Evasion, 120 attempts per packet", B, m, f"{cond}, waits up to 60 s, mean of five classes", "42", "attack success (%)", f"{g.attack_success_rate.mean():.2f}", s)
    add("O2", "Evasion, 120 attempts per packet", B, m, f"{cond}, waits up to 60 s, mean without malformed", "42", "attack success (%)", f"{g[g['class'] != 'malformed'].attack_success_rate.mean():.2f}", s)
parts = [pd.read_csv(p, encoding="utf-8-sig") for p in sorted((RES / "audit/tables").glob("strong_attack_*_seed[0-9][0-9].csv"))]
allseeds = pd.concat(parts, ignore_index=True)
assert len(parts) == 16 and not allseeds.duplicated(["model", "seed", "state", "max_extra_wait_s"]).any(), "a run is missing or counted twice"
allseeds.to_csv(RES / "audit/tables/strong_attack_all_seeds.csv", index=False)
s = "audit/tables/strong_attack_all_seeds.csv"
for (m, st, w), g in allseeds.groupby(["model", "state", "max_extra_wait_s"]):
    sd = f"{int(g.seed.min())}-{int(g.seed.max())}"
    k = "O2" if st == "undefended" else "O3"
    add(k, "Dense attack", B, m, f"{st}, waits up to {w:g} s", sd, "attack success (%), mean (range)", mr(g["mean"]), s)
    add(k, "Dense attack", B, m, f"{st}, waits up to {w:g} s, without malformed", sd, "attack success (%), mean (range)", mr(g.mean_no_malformed), s)
    for c in ("dos", "flood", "bruteforce", "malformed", "slowite"):
        add(k, "Dense attack", B, m, f"{st}, waits up to {w:g} s, class {c}", sd, "attack success (%), mean (range)", mr(g[c]), s)
s = "broker/tables/validity_rate_by_model.csv"
for r in read(s).to_dict("records"):
    add("BRK", "Packets sent to Mosquitto 2.1.4", B, r["model"], f"{'main' if r['set'] == 'report' else r['set']} set, added wait left out", "42", "accepted / sent (%)", f"{int(r['accepted']):,} / {int(r['sent']):,} ({r['accepted_pct']:.2f})", s)
s = "broker/tables/after_real_wait.csv"
for r in read(s).to_dict("records"):
    add("BRK", "Packets sent after the real wait", B, "-", f"{r['packet']}, {r['wait']}", "42", "accepted / sent", f"{int(r['accepted'])} / {int(r['sent'])}", s)

# ---------- O3 ----------
s = "phase3/tables/o3_defence_per_seed.csv"
v = read(s)
for (m, c, d), g in v.groupby(["model", "constraint_set", "defence"], sort=False):
    cond = ("main set" if c == "report" else "extended set") + ", " + d.replace("adv_training", "adversarial training").replace("adversarial_training", "adversarial training").replace("+feature_hardening", " with feature hardening")
    for col, t in (("samples", "samples added"), ("f1_before", "macro F1 before"), ("f1_after", "macro F1 after"),
                   ("known_before", "known attack before (%)"), ("known_after", "known attack after (%)"),
                   ("unseen_before", "unseen attack before (%)"), ("unseen_after", "unseen attack after (%)"),
                   ("unseen_after_no_malformed", "unseen attack after, without malformed (%)")):
        add("O3", "Adversarial training and re-attack", B, m, cond, "42-44", t + ", mean (range)", mr(g[col], 4 if "f1" in col else 0 if col == "samples" else 2), s)
for m in NAMES:
    s = f"audit/tables/noise_control_{m}.csv"
    for k, g in read(s).groupby("added", sort=False):
        for col, t in (("macro_f1", "macro F1"), ("known", "known attack (%)"), ("unseen", "unseen attack (%)"),
                       ("dense_1s", "dense attack, up to 1 s (%)"), ("dense_60s", "dense attack, up to 60 s (%)"),
                       ("malformed_1s", "dense attack, up to 1 s, malformed class (%)")):
            add("CTL", "Random-sample control", B, m, f"samples added: {k}", "42-44", t + ", mean (range)", mr(g[col], 4 if col == "macro_f1" else 2), s)

    s = f"audit/tables/false_alarms_{m}.csv"
    for k, g in read(s).groupby("added", sort=False):
        for col, t in (("alarm_unchanged_pct", "false alarms on unchanged normal packets (%)"), ("alarm_changed_pct", "false alarms on randomly changed normal packets (%)")):
            add("CTL", "False alarm check", B, m, f"samples added: {k}", "42-44", t + ", mean (range)", mr(g[col]), s)

# ---------- O4 ----------
s = "phase4/tables/o4_tradeoff.csv"
for r in read(s).to_dict("records"):
    add("O4", "Trade-off", B, r["model"], f"{r['variant']}, extended set", "42-44 (latency: 42)", "macro F1 / robustness (range) (%) / latency (ms) / size (MB)",
        f"{r['clean_macro_f1']:.4f} / {r['robustness_pct']:.2f} ({r['robustness_lowest']:.2f}-{r['robustness_highest']:.2f}) / {r['latency_ms_per_packet']:.3f} / {r['model_size_kb'] / 1024:.2f}", s)

OUT.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(OUT / "MASTER_RESULTS_REGISTER.csv", index=False, quoting=csv.QUOTE_MINIMAL)
cols = list(rows[0])
with open(OUT / "MASTER_RESULTS_REGISTER.md", "w", encoding="utf-8") as f:
    f.write("# Master results register\n\nMade by `src/results_register.py` from the saved result files. Do not edit by hand.\n"
            "Ranges are the lowest and highest run. They are not confidence intervals.\n"
            "`main set` = waiting, padding and keep-alive changes. `extended set` = the same plus QoS and retain.\n\n")
    f.write("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n")
    for r in rows:
        f.write("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols) + " |\n")
print(len(rows), "results;", len(parts), "dense attack files joined")
