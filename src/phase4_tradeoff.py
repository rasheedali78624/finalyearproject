"""
phase4_tradeoff.py — Objective O4: the robustness / accuracy / cost trade-off.

    python3 src/phase4_tradeoff.py       # after phase3_defence.py has run

This trains nothing and attacks nothing. It joins what O3 already produced, so
the two objectives cannot disagree:
  - clean macro F1 before/after the defence     O3 per-seed table, mean over seeds
  - robustness = 100 - attack success rate      same table. Of the two re-attacks
    ("known" and "unseen" changes) the MORE SUCCESSFUL one is used, per seed
  - inference latency and model size on disk    measured here on the models O3
    saved (first seed), CPU-only
and writes one table and one figure showing, per model, what adversarial
training costs and what it buys. Robustness is averaged over attack classes for
the given constraint set.
"""
import argparse
import os
import sys
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config
import evaluate as ev
from data_loader import encode, load_raw, variant_b
from phase3_defence import MODELS_OUT
from utils import Logger, save_table

log = Logger("phase4_tradeoff")
O3_TABLE = config.PROJECT_ROOT / "results" / "phase3" / "tables" / "o3_defence_per_seed.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="extended", help="constraint set for the robustness axis")
    args = ap.parse_args()
    t0 = time.time()
    cset = args.set
    if not O3_TABLE.exists():
        sys.exit("Run src/phase3_defence.py first: its results are needed here.")
    o3 = pd.read_csv(O3_TABLE)
    o3 = o3[(o3.constraint_set == cset) & (o3.defence == "adversarial_training")]

    X, y, _ = encode(load_raw(config.FULL_CSV))
    Xte = variant_b(X, y)["X_test"].to_numpy(dtype=float)

    log("=" * 72)
    log(f"PHASE 4 (O4) — ROBUSTNESS / ACCURACY / COST  (constraint set: {cset})")
    log(f"accuracy and robustness: mean over seeds {sorted(o3.seed.unique().tolist())}")
    log("=" * 72)

    rows = []
    for mname in o3.model.unique():
        g = o3[o3.model == mname]
        for variant, when, fname in (("baseline", "before", f"{mname}_base.joblib"),
                                     ("defended", "after", f"{mname}_def_{cset}.joblib")):
            path = MODELS_OUT / fname
            model = joblib.load(path)
            _, lat_1 = ev.latency_ms(model, Xte)
            rob = 100 - g[[f"known_{when}", f"unseen_{when}"]].max(axis=1)
            rows.append({"model": mname, "variant": variant,
                         "clean_macro_f1": round(g[f"f1_{when}"].mean(), 4),
                         "robustness_pct": round(rob.mean(), 2),
                         "robustness_lowest": round(rob.min(), 2),
                         "robustness_highest": round(rob.max(), 2),
                         "latency_ms_per_packet": round(lat_1, 3),
                         "model_size_kb": round(os.path.getsize(path) / 1024, 1)})

    df = pd.DataFrame(rows)
    save_table(df, "o4_tradeoff", log, subdir="phase4")

    # scatter: robustness (x) vs clean F1 (y); marker size ~ model size; arrow base->defended
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    col = {"RandomForest": "#1f5f7a", "XGBoost": "#c0392b", "MLP": "#2e7d4f"}
    for m in df.model.unique():
        sub = df[df.model == m]
        for _, r in sub.iterrows():
            ax.scatter(r.robustness_pct, r.clean_macro_f1, s=60 + r.model_size_kb / 200,
                       c=col[m], marker="o" if r.variant == "baseline" else "D",
                       edgecolor="black", linewidth=0.5, zorder=3,
                       label=f"{m}" if r.variant == "baseline" else None)
        if len(sub) == 2:
            b = sub[sub.variant == "baseline"].iloc[0]; d = sub[sub.variant == "defended"].iloc[0]
            ax.annotate("", xy=(d.robustness_pct, d.clean_macro_f1),
                        xytext=(b.robustness_pct, b.clean_macro_f1),
                        arrowprops=dict(arrowstyle="->", color=col[m], alpha=0.6))
    ax.set_xlabel(f"Robustness: 100 − attack success rate (%)  [{cset} constraint set]")
    ax.set_ylabel("Clean macro F1")
    ax.set_title("O4: robustness vs clean accuracy\n○ baseline  ◇ adversarially trained  (marker size ~ model size)",
                 fontsize=11)
    ax.legend(frameon=False); ax.grid(alpha=0.25); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES_DIR / "o4_tradeoff.png", dpi=config.FIG_DPI); plt.close(fig)
    log("  figure -> results/phase1/figures/o4_tradeoff.png")
    log("\n" + df.to_string(index=False))
    log(f"\nTotal {(time.time()-t0)/60:.1f} min")
    log.save()


if __name__ == "__main__":
    main()
