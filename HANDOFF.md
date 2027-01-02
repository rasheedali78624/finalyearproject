# Project Handoff — read this first

**For:** a fresh assistant session with no prior context.
**Updated:** 2 January 2027 (last experiment run: 2 January 2027, on the Mac).
**Branches:** the default branch is `claude/amazing-hopper-glemny`; work up to
16 Nov was merged into it (PR 1). This update is on `claude/friendly-dijkstra-0h6cpk`.

This repository is a Master of Cyber Security research project. Objectives O1–O4
are all implemented and have run on the real data, and the O3/O4 defence
was corrected and re-run on 2 Jan 2027 (section 0).

---

## 0. Start here: status, the corrected flaw, and the next step

**2 Jan 2027, final review done. This entry replaces the older ones below where they differ.**
Current report: `P2_Research_Report_FINAL_v2.docx` (private; 99 pages in LibreOffice, 20,235 words, 36 tables, 13 figures,
30 references). Slides: `P2_Presentation_20min_FINAL_v2.pptx`. Read `docs/final/` first: results register, technical audit,
citation audit, decisions, questions, checklist, change log.
New: the stronger attack was corrected (MLP at 60 s: 60.73 -> 15.88%, fails in 5 of 10 runs); twenty random splits (macro F1
0.62-0.64 when near copies stay together); a random-sample control (the defence beats random changes for XGBoost only);
a false alarm check (most changed normal packets are called attacks). Chapter 3 now says what was done.
Open: seven supervisor decisions, the 2026/27 rubric and dates, a load test for O2, the student's own reading.

**2 Jan 2027, full report joined.** `P2_Research_Report_FULL_DRAFT.docx` in `/Users/rasheedali/Downloads/P1/report_p2/`:
88 pages in LibreOffice, 16,919 words in six chapters, 12 figures, 32 tables, 29 references, new English (385 words)
and Malay (362 words) abstracts. Made by `report_tools/build_report.py`; rebuild it after any chapter change, and do
not edit the joined file first, or those edits are lost. Following the UM template: outer cover, year 2027, title above each abstract,
Roman page numbers, front pages and references in the contents list. Tables of chapters 1-3 now look like those of 4-6.
The old signatures and dates were removed on purpose: both declarations must be signed again. **Not yet done:**
opening it in Word (page numbers come from LibreOffice; Select All, Fn+F9), a Malay speaker's check, supervisor review.

**2 Jan 2027, second dataset and chapters 1-3.** O1 was repeated on MQTT-IoT-IDS2020 (already on the Mac):
de-duplicated macro F1 RF 0.8202, XGBoost 0.8299, MLP 0.6508. Detectors trained on MQTTset raise false alarms
on 87-90% of its normal traffic (`docs/phase1/SECOND_DATASET_RESULTS.md`; a first run with a connection error
is withdrawn there). Chapters 4-6 now include this, so **table numbers moved**: from 4.5 on by one, from 5.5
on by two; O1 is now rated achieved. Corrected chapters 1-3 are a new Word file made by `build_ch123.py` from
the untouched P1 report, with a separate list of changes for Dr. Bryan. Chapter 3 stays the plan and points
to section 4.11 for the changes. Next: the presentation.

**2 Jan 2027, full system check: passed.** A clean clone with a fresh environment was run from start to
finish on the Mac (O1-O4, audits, live broker, stronger attack, split checks). All 53 tables, 9,005
values, equal the saved ones; timings were not compared. Commands: `HOW_TO_RUN.md`.

**2 Jan 2027, chapter 6 (conclusion) drafted** (`build_ch6.py`, same folder). It rated O1 (one dataset, since
corrected, see above) and O2 (attack effect not tested) as achieved in part. Chapter 5 was corrected: only the seed 42 evasions were
sent to the broker, not those of every seed.

**2 Jan 2027, chapter 4 (implementation) drafted.** Same folder as chapter 5 on the Mac
(`build_ch4.py`, which needs `report_word.py`; reuse that module for chapter 6). Table 4.11 (was 4.10) lists every
departure from the P1 plan. New fact in both chapters: the 120 tries hold at most 34 different versions
of a PUBLISH packet (audit 4.2).

**2 Jan 2027, chapter 5.** It reports the 1-second wait as the main O2 result, 60 seconds as the upper
bound, and claims a working defence for XGBoost only. These follow audit section 7 and still need
Dr. Bryan's approval. With waits of at most 1 s, adversarial training made the MLP *worse* on
`bruteforce` in 3 of 10 starts (42, 45, 50) and repaired 3 (44, 47, 51).

| Part | Status |
|---|---|
| O1 baseline + overfitting check | Final. Reproduced on the Mac. Second dataset added 2 Jan 2027. |
| O2 attack | Rules corrected, audit clean, run on the Mac. Table is seed 42; three-seed range in O3's `known_before`. |
| O3 defence, O4 trade-off | **Corrected and re-run on the Mac, 2 Jan 2027, three seeds** (twice: the second time after two packet-rule fixes; use the second, `docs/phase2/mac_run_20270102_rulefix/`). |
| Mosquitto live-broker check | **Done, 2 Jan 2027** (`docs/phase2/BROKER_TEST_RESULTS.md`): all 5,835 disguises accepted; 440 report-set MLP ones fail if the real wait is included. |
| Completion audit | `docs/FINAL_COMPLETION_AUDIT.md`. **Read it: it narrows four claims** (MLP attack mostly needs long waits; MLP defence unreliable; RF defence weak on `malformed`; near copies). |
| Report | **Chapters 4 (implementation), 5 (results and discussion) and 6 (conclusion) drafted, 2 Jan 2027**, as separate Word files on the Mac: `/Users/rasheedali/Downloads/P1/report_p2/` (built by `build_ch4.py`, `build_ch5.py` and `build_ch6.py` there). Not in Git on purpose: this repository is public. Corrected chapters 1–3 and the joined report with both abstracts are there too. |

If you cannot open the repository, section 13 explains the experiments in full.

### The defence flaw: found 1 Jan 2027, fixed, re-run 2 Jan 2027

**What was wrong.** The adversarial training samples were made from Variant B
**test** rows, and the defended models were then scored on that same test set,
with the same list of candidate changes. A form of the leakage this project
criticises in others.

**What the code does now** (`phase3_defence.py`, details in
`docs/phase2/O2_O4_DESIGN.md` section 4):
- samples come from training rows only, made with models that did not see them;
- exact matches with a test row are dropped, and the run stops if any remain;
- two re-attacks: `known` changes (O2 list) and `unseen` changes (new values);
- three seeds (42, 43, 44), reported as mean (lowest-highest);
- per-class results are saved; O4 reads O3's table and models, it trains nothing.

**Withdrawn, never quote:** the 16 Nov after-defence figures (XGBoost 0.39%, MLP
6.64%, RF 6.79%, robustness 99.58%, defended F1 0.8688). O1 and O2 were not affected.

Also withdrawn: the first 2 Jan 2027 figures for the **defended MLP** (1.84%, 0.00%
outside `malformed`, robustness 92.87%), a lucky set of starts.

**What the corrected run showed** (`docs/phase2/O2_O4_FINDINGS.md`): outside
`malformed` the defence is complete for the **tree models** (0.00%, report set). For the MLP
it fails on `bruteforce` in 4 of 10 random starts. 186 of 574 `malformed`
attacker packets equal a legitimate packet except for timing, and that third is
what still gets through the trees. Also: the undefended MLP varies a lot by seed
(30.36% to 80.72%), so never quote 80.72% alone.

### Do this next, in order

1. Get Dr. Bryan's decisions (audit section 7).
2. Correct the submitted report (section 10) and write up the new results.
3. Optional, only if Dr. Bryan asks: different train/test splits, MQTT-only run.

### Ask Rasheed first

- Did the meeting with Dr. Bryan planned for 23 Nov 2026 happen, and what was
  decided? Nothing has been recorded since 18 Nov.
- What is the final submission date?

### Rasheed's own documents (claude.ai, private; another AI may not open them)

- Study notes: https://claude.ai/artifact/3hHV9tkuZ2SneeYvbfxhTF
- One-page meeting sheet: https://claude.ai/artifact/BWQjrdW4kKiYXnpC95pSmb
- Longer update: https://claude.ai/artifact/H4eWNhSJ92Uwxu3nc4AbcE

Updated 2 Jan 2027 with the results of the rule-fix re-run.

### Handing back

Before you finish, add a dated entry to section 12: what changed, which numbers
are new and from which run, what is still open. Commit and push.

---

## 1. The person and how to work with them

- **Rasheed Ali Saadik Ali**, matric 23089292, MSc Cyber Security, Universiti
  Malaya. Supervisor **Dr. Bryan Raj** (meets Mondays). Panel examiner **Prof.
  Dr. Mohd Yamani Idna Idris** (IoT, pattern recognition, adversarial ML).
- **Not a strong programmer.** Explain what code does in plain words. Walk
  through one step at a time; a menu of open choices stalls them, so recommend one
  clear path. They learn by doing, then running it themselves.
- **Rasheed must be able to defend every number.** They were previously penalised
  for presenting figures and citations they had not verified. So: **never fabricate,
  estimate or placeholder a number.** Every figure must come from code that ran.
  Label anything uncertain as uncertain. Teaching examples must be marked as
  invented ("pretend numbers").
- They want reasoning shown, push back, and that is welcome.
- They get anxious before meetings. Short, simple, one-page material helps most.

## 2. Hard constraints (do not break)

- **CPU only**, no GPU. Deep learning stays small (shallow MLP at most).
- **Never report plain accuracy as the headline** — the data is ~270:1
  imbalanced. Use **macro F1** and per-class recall.
- **Do not modify the raw dataset files.** All transforms happen in code.
- **Fix all seeds (42) and record library versions.**
- **No SMOTE / synthetic oversampling** without discussion — synthetic MQTT
  packets may not be protocol-valid, which contradicts the project's argument.

## 3. The research in one paragraph

Published ML intrusion detectors for MQTT report 97–99% accuracy, but against a
passive attacker unaware a detector exists. This project tests whether that
survives an **adaptive, constraint-limited** attacker (one who may only change
MQTT fields while keeping the packet valid and the attack working), then builds
a defence. Four objectives:

- **O1** baseline detection on MQTTset (done).
- **O2** constraint-aware adversarial evasion attacks (done).
- **O3** a robust detection framework, evaluated under re-attack (done; corrected 2 Jan 2027).
- **O4** robustness vs accuracy vs computational-cost trade-off (done; reads O3's outputs).

## 4. Environment and data

- Mac: project root `~/Downloads/P1`, virtualenv `~/Downloads/P1/.venv`
  (activate with `source ~/Downloads/P1/.venv/bin/activate` in every terminal).
  Repo clone at `~/Downloads/P1/finalyearproject`.
- Data (MQTTset) lives on the Mac at
  `~/Downloads/P1/Datasets/MQTTset/Data/FINAL_CSV/` — `mqttdataset_reduced.csv`
  (full), `train70_reduced.csv`, `test30_reduced.csv`. **Not committed** (public
  benchmark, large). A cloud session can point to a copy with
  `export MQTT_DATA_DIR=/path/to/FINAL_CSV`.
- If `xgboost` fails to import on Mac with a `libomp` error: `brew install libomp`.
- Libraries pinned in `requirements.txt` (numpy 2.5.4, pandas 3.0.6,
  scikit-learn 1.9.1, xgboost 3.4.1, matplotlib 3.11.2, joblib 1.6.0).

## 5. Key dataset facts (measured)

- 330,926 rows, label column `target`, 6 classes: legitimate 50%, dos 39.35%,
  bruteforce 4.38%, malformed 3.30%, slowite 2.78%, flood 0.19% (613 rows).
- 12 columns are constant → dropped. `mqtt.msg` dropped (payload, 50k values,
  memorisable, attacker-controlled, and a `slowite` giveaway). **20 features
  remain.**
- Two dataset variants: **A** = published split (has 69.59% train/test leakage);
  **B** = de-duplicated + grouped/stratified split (leak-free, the honest one).
  O2–O4 target models trained on **Variant B**.

## 6. What is done, with the key numbers

O1 numbers are from cloud runs on verified-identical data, reproduced
on the Mac (one exception: MLP on Variant A, 0.541 cloud vs 0.5837 Mac). **O2-O4 numbers
are from the Mac re-run of 2 Jan 2027** (`docs/phase2/mac_run_20270102_rulefix/`). The 15 Nov numbers (RF 4.9%,
XGBoost 29.3%, MLP 75.2%) are **withdrawn**: `src/o2_validity_audit.py` showed
most of those evasions changed rows an attacker cannot reshape (bare TCP rows,
broker replies, fixed-length packets). Never quote them.

**O1 (Phase 1):** XGBoost is best. Macro F1 on Variant B: XGBoost 0.8673, RF
0.8559, MLP 0.8030. On MQTT-only packets, XGBoost reaches 0.979 (cloud run only). Full detail in
`docs/phase1/PHASE1_FINDINGS.md`. Train-vs-test gaps (overfitting check):
XGBoost 0.0050, MLP 0.0056, RF 0.0482 (`docs/phase1/OVERFITTING_CHECK.md`).

**O2 (attacks):** only client-sent MQTT packets are attacked. Mean attack
success over five classes, report set: **RF 10.62%, XGBoost 16.48%, MLP
80.72%**. For the tree models this is almost all the `malformed` class (RF
50.17%, XGBoost 82.04%); without `malformed` the means are RF 0.74%, XGBoost
0.09%, MLP 76.21%. Always give both. These are seed 42. Over three seeds the MLP
is **55.51% (30.36-80.72)**; quote it with that range. `docs/phase2/O2_O4_FINDINGS.md`.

**O3 (defence), 2 Jan 2027, three seeds, report set, known changes:** RF 10.52%
→ 6.34%, XGBoost 16.48% → 6.62%, MLP 55.51% → 7.78% (0.11-18.32); without `malformed`
0.00% for RF and XGBoost, 7.59% (0.00-22.77) for the MLP. New changes the defence never
saw: 4.50%, 6.65%, 7.85%. Stronger attack, MLP, ten seeds: 52.02% → 14.04% (0.11-28.09).
Feature hardening gives no consistent benefit.

**O4 (trade-off):** XGBoost adversarially trained is the best operating point:
clean F1 0.8679, robustness 93.25% (RF 93.52%, MLP 84.95%), 1.1 MB, 0.105
ms/packet. Figure `docs/phase2/mac_run_20270102_rulefix/o4_tradeoff.png`.

## 7. File map (`src/`)

| File | Role |
|---|---|
| `config.py` | paths, seed, constants, encoding + model/eval settings |
| `utils.py` | logging, table saving (`subdir=` picks results/phaseN/tables) |
| `data_loader.py` | encoding rules; builds Variant A and Variant B |
| `dedup_analysis.py` | O1 Task 1: duplication, leakage, label conflicts (raw) |
| `feature_space_analysis.py` | O1 Step 2: same, on the 20 model features |
| `mqtt_only_analysis.py` | MQTT-packets-only population analysis |
| `models.py` | Random Forest, XGBoost, MLP with report settings |
| `evaluate.py` | metrics, latency, model size, plots |
| `run_phase1.py` | runs all of O1 end to end |
| `sensitivity_checks.py` | class-weighting + memorisation/ambiguity checks |
| `overfitting_check.py` | train vs test score per model (panel's overfitting comment); findings in `docs/phase1/OVERFITTING_CHECK.md` |
| `constraints.py` | **O2/O3 shared**: constraint set + protocol-validity checker |
| `test_constraints.py` | quick checks of those rules (1 s); run after any change to them |
| `independent_checks.py` | separately written checks of data, O1, O3, O4 and a stronger attack (`--only E --seeds 42,43,44`) |
| `o2_validity_audit.py` | sorts saved evasions by packet type (attacker-sent / broker reply / bare TCP / impossible length); run after every O2 run |
| `phase2_attacks.py` | **O2** attack + evaluation |
| `phase3_defence.py` | **O3** adversarial training (samples from training rows only) + re-attack, 3 seeds |
| `o3_overlap_check.py` | why part of `malformed` cannot be separated from legitimate traffic |
| `phase4_tradeoff.py` | **O4** robustness/accuracy/cost table + figure, from O3's outputs |
| `run_phase2to4.py` | runs O2→O3→O4 end to end |
| `../mosquitto_testbed/` (repo root, not in `src/`) | live-broker protocol-validity check (Mac only) |

## 8. How to run (on the Mac)

```bash
cd ~/Downloads/P1/finalyearproject
source ~/Downloads/P1/.venv/bin/activate
git pull
python3 src/run_phase1.py        # O1 (~10 min)
python3 src/run_phase2to4.py     # O2, O3, O4 (~10 min; estimate)
python3 src/o2_validity_audit.py # after every O2 run (<1 min)

# only the defence and the trade-off:
python3 src/phase3_defence.py --harden   # 7 min
python3 src/phase4_tradeoff.py
python3 src/o3_overlap_check.py        # ~2 min
```
Then `mosquitto_testbed/README.md` for the broker validity check.
Outputs go to `results/phaseN/tables`, `results/phase1/figures`, `results/phase1/logs`.

## 9. Documents to read (in order)

1. `docs/phase1/study_guide.html` — plain-language guide to the whole project
   (written for Phase 1; it predates the final O2-O4 results).
2. `docs/phase1/PHASE1_FINDINGS.md`, `STEP2_FINDINGS.md`, `TASK1_FINDINGS.md`.
3. `docs/PROJECT_DIRECTION_REVIEW.md` — what to change after Phase 1.
4. `docs/phase2/CONSTRAINT_TABLE.md` — the 20-feature constraint table.
5. `docs/phase2/O2_O4_DESIGN.md` then `O2_O4_FINDINGS.md` — the attack/defence work.
6. `papers/PAPER_SCAN.md` — review of the 26 reference papers (which datasets).
7. `docs/P1_Research_Report_*.pdf` and `docs/Panel_QnA_Prof_Yamani.pdf` — the
   submitted report and the anticipated viva questions.

## 10. Open decisions / next steps

- **Panel comments (26 Aug) were: too ambitious/prioritise; study the data
  (balance, overfitting).** No further datasets are planned; ask Dr. Bryan to
  move MQTT-IoT-IDS2020 (named in the report as secondary dataset) to future work. (Superseded 2 Jan 2027: O1 was done on it.)
- **Decide with Dr. Bryan:** whether to run all of O2–O4 on the **MQTT-only**
  population as well as all-rows Variant B (direction review recommends it;
  not yet done). This is the main open modelling choice.
- Four Phase-1 decisions still to confirm with Dr. Bryan: headline framing,
  class weighting, dropping `mqtt.msg`, the small `flood` class (see
  `PHASE1_FINDINGS.md` §6).
- Broker test done on Mosquitto 2.1.4 (installed on the Mac with Homebrew, not running as a
  service). A load test of whether slowed attacks still do damage has not been done.
- Decisions for Dr. Bryan, with recommendations: `docs/FINAL_COMPLETION_AUDIT.md` section 7.
- The O2 per-class table is a single-seed run; O3/O4 now repeat over three seeds (range, not a
  confidence interval).
- Bare TCP rows are excluded from the attack (sender unknown); tell Dr. Bryan.
- Report corrections needed (see `CONSTRAINT_TABLE.md` and direction review):
  33→20 features, 7→6 text columns, 22.6%→69.59% leakage, `mqtt.conflags` and
  `tcp.len` are *dependent* not immutable/mutable.
- Read-in-full reading list for the literature comparison: papers 15 and 23, the
  original MQTTset paper (Vaccari 2020), Zeghida 2023, Prajisha & Vasudevan 2022.

## 11. Git / attribution

- Develop on the branch the current session is assigned (latest: `claude/friendly-dijkstra-0h6cpk`), commit and push there.
- The cloud session's `.git/info/exclude` hides `results/` and the dataset; the
  Mac run regenerates results locally.
- End commit messages with the Co-Authored-By / Claude-Session lines the harness
  provides in each session (they change per session; use the current ones).

## 12. Session log (newest first; add an entry before handing back)

- **2 Jan 2027 (rule fixes and re-run).** Fixed the two defects from the audit (second
  length byte; header fields rewritten when not asked) plus the 2-byte message ID for
  QoS 0 to 1. Re-ran O2-O4, the audit, look-alike check, independent checks and broker test
  on the Mac. O2 moved in one cell (RF `malformed` 51.22 → 50.17%); trees in O3/O4 barely
  moved. **The defended MLP moved a lot (1.84 → 7.78%)**, so it was repeated with ten
  seeds: `bruteforce` still evades in 4 of 10. Old results:
  `results/old_before_rule_fix_20270102/` on the Mac. Next: Dr. Bryan's decisions, then the
  report.
- **2 Jan 2027 (completion audit).** Found the official rubric on the Mac (August 2025
  briefing). Added `src/independent_checks.py`; ran it on the real data. O1 reproduces to
  4 decimals; defended models rebuild identically; outside `malformed` the defence still
  gives 0.00% against about 2,240 tries per packet. New: MLP attack success falls from 73.58% to
  10.58% if the extra wait is at most 1 s; defended RF on `malformed` is 49.83% under the
  stronger attack (50.17% undefended); 27.85% of test rows are near copies. Two small code
  defects found, neither changes a score (fixed later the same day). Broker test rewritten. Ten
  references need correcting. The broker test was then run (see section 0);
  it also showed that the length-byte defect touches no saved evasion. Next: fix the two
  defects and re-run
  O2-O4 once, supervisor decisions, write the report.
- **2 Jan 2027.** Corrected O3/O4 run on Rasheed's Mac (through a connection they
  approved). Added `o3_overlap_check.py`. Findings and the three documents updated.
- **1 Jan 2027.** Handoff refreshed. Found the O3/O4 test-row flaw (section 0)
  by code reading. Then fixed the code.
- **18 Nov 2026.** Study notes written. Rasheed had not met Dr. Bryan on 16 Nov;
  planned to on 23 Nov.
- **16 Nov 2026.** Overfitting check added. O2 audit found unrealistic evasions;
  attack rules fixed; O2-O4 re-run on the Mac; 15 Nov numbers withdrawn.

## 13. The whole project explained without the repository

**The setting.** MQTT is the lightweight messaging protocol many IoT devices use.
Clients send messages to a central broker. MQTTset is a public, simulated dataset
of such traffic (eight sensors) with one label per packet.

**Words used here**
- **Macro F1:** the F1 score averaged over classes, each class counting equally.
- **Evasion:** changing an attack packet so a trained detector calls it
  legitimate. (Poisoning, corrupting the training data, is out of scope.)
- **Grey-box:** the attacker knows the features and can see the detector's
  answers, but does not have the model.
- **Attack success:** of the attack packets the detector catches, the share that
  can be disguised as legitimate. Packets it misses anyway are not counted; the
  *end-to-end miss rate* counts those too.

**O1.** The published split repeats 69.59% of its test rows in training. Variant
B removes duplicates and keeps identical packets on one side (76,276 train,
32,697 test). Models: Random Forest (100 trees), XGBoost, MLP (64, 32), balanced
class weights. 37.46% of rows are bare TCP with no MQTT content, and many carry
conflicting labels, which limits any model's score.

**O2, the attacker's rules** (`constraints.py`)
- Only packets a client sends: CONNECT, PUBLISH, PUBREL, SUBSCRIBE, UNSUBSCRIBE,
  PINGREQ, DISCONNECT. Never broker replies or bare TCP rows.
- *Report* set: add delay (up to 60 s), add padding where length can vary
  (`tcp.len` moves by the same amount), change keep-alive on CONNECT, except for
  slowite, which depends on it. *Extended* set: also QoS and retain on PUBLISH.
- Up to 120 tries per packet, up to 1,200 packets per class.

Attack success before defence, report set, seed 42:

| Class (packets) | RF | XGBoost | MLP |
|---|---|---|---|
| dos (1,200) | 0% | 0% | 97.50% |
| flood (68) | 2.94% | 0% | 7.35% |
| bruteforce (280) | 0% | 0.36% | 100% |
| malformed (566-574) | 50.17% | 82.04% | 98.76% |
| slowite (125) | 0% | 0% | 100% |
| mean of 5 | 10.62% | 16.48% | 80.72% |

The MLP column is its worst seed: over three seeds its dos figure runs from 0% to
97.50% and slowite from 0% to 100%.

**O3, the defence.** Split the training data in three; train on two parts, attack
the third; repeat for each part. Add the successful disguises to the training
data with their true label and retrain. Attack the new model on the test set with
the same changes (*known*) and with new values (*unseen*). Three seeds.

| Model | Known, before → after | Unseen, before → after | End-to-end miss (unseen) | Clean macro F1 |
|---|---|---|---|---|
| RF | 10.52% → 6.34% | 7.23% → 4.50% | 4.50% | 0.8560 → 0.8569 |
| XGBoost | 16.48% → 6.62% | 10.52% → 6.65% | 6.72% | 0.8673 → 0.8673 |
| MLP | 55.51% → 7.78% | 52.49% → 7.85% | 14.02% | 0.7988 → 0.7955 |

The MLP's defence is unstable: in 4 of 10 random starts `bruteforce` still gets through.
For the trees, everything left is `malformed`. One message shape (PUBLISH, `mqtt.len` 12,
`tcp.len` 14) is sent by real clients about once a second and by the attack about
every 0.0025 s. 186 of 574 attacker packets have it. If the attacker waits about
a second, the packet looks like a real one on all 20 features. This is a limit of
judging one packet at a time. Using information across packets might help; that
is untested, so call it future work.

**O4, defended models, extended set**

| Model | Clean F1 | Robustness | Size | Time per packet |
|---|---|---|---|---|
| XGBoost | 0.8679 | 93.25% | 1.1 MB | 0.105 ms |
| RF | 0.8565 | 93.52% | 42.3 MB | 3.126 ms |
| MLP | 0.7940 | 84.95% | 0.12 MB | 0.164 ms |

**What Prof. Yamani said at the P1 viva (26 Aug 2026)**
- The scope is "a bit ambitious for master coursework": prioritise, "choose 3
  firsts" of the five models; three defences is "a lot". Done: three models, one
  main defence, one secondary.
- Study the data again: is it labelled, is it balanced, does it cover evasion?
  Done: one label column; about 270:1 imbalance, so macro F1; the dataset has no
  evasion, so the code creates it.
- Others' very good results may be overfitting; explain how to reduce it. Done:
  leak-free split and the train-test gap check.
- He also asked about evasion versus poisoning, and why grey-box.

**Limits to state openly:** one simulated dataset; three seeds but one
train/test split; a fixed list of attack changes that does not learn from the
model's answers; valid packets are not proven to still harm a broker; no
load test; `flood` rests on 68 packets.
