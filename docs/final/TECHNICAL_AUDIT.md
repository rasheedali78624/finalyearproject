# Technical audit and issue register

Date: 2 January 2027. Verified values: `MASTER_RESULTS_REGISTER.csv` (724 results, each with its source file).
Earlier audit, kept as history: `../FINAL_COMPLETION_AUDIT.md`. Where the two differ, this file is right.

## 1. Which files count

| Item | Authoritative file | Older versions (kept, not to be quoted) |
|---|---|---|
| Report | `P2_Research_Report_FINAL_v2.docx` (private, not in this public repository) | `P2_Research_Report_FULL_DRAFT.docx`, all P1 reports |
| Results | `MASTER_RESULTS_REGISTER.csv`, built by `src/results_register.py` from `results/` on the Mac | every folder named `old_...`; `docs/phase2/mac_run_20261115` and `mac_run_20261116` |
| Code | `src/`, `mosquitto_testbed/` | - |
| Data | `mqttdataset_reduced.csv`, sha256 `7846fd98…29d3`; MQTT-IoT-IDS2020 packet files | - |
| Objectives | P1 report, section 1.4 (wording unchanged) | - |

Missing: a 2026/27 rubric or timeline (only the August 2025 briefing was seen), a record of any supervisor decision since November 2026, and a Turnitin report.

## 2. What was checked

| Area | Method | Result |
|---|---|---|
| Data | Counted again from the raw file | 330,926 rows; 209,499 repeat another row; 69.59% of published test rows also in training; 0 after de-duplication |
| Near copies | Every test row compared with all training rows | 27.85% differ only in timing; 99.58% in at most two of 20 fields |
| Preprocessing | Code read; scaling fitted on training rows only | No leak found. Session leakage cannot be tested: no session, address or port field |
| Baseline | Retrained; five-fold cross-validation, three repeats; twenty random splits | 0.8559 / 0.8673 / 0.8030 reproduced |
| Attack rules | Ten tests; comparison with MQTT 3.1.1 | Pass. Two limits stated in the report (keep-alive timeout, long client IDs) |
| Stronger attack | Written separately; new test compares it with the first | A gap was found, corrected and run again (issue 1) |
| Defence | No training sample equals a test row; parts checked | No leak found |
| Random control and false alarms | New experiments, three seeds | Change what may be claimed (issues 3 and 4) |
| Broker | Controls, all seed 42 disguises, real waits | 2,896 and 2,939 accepted; controls 10 of 10 and 0 of 10 |
| Report numbers | Script compared 414 different numbers in chapters 5-6 and both abstracts with the register and the saved evidence | All accounted for. Nine needed a hand check: four table numbers, one total and its percentage, one packet count, one cited value, and 0.7218, which is only in a saved log |

Not repeated: the full clean-copy run. On 2 January 2027 it gave 53 of 53 tables and 9,005 values identical, on the same Mac. The checks added later the same day were not part of it. They rebuilt the undefended and defended models and matched the saved values.

## 3. Issue register

Risk is the effect on the conclusions if it had been missed.

| # | Issue | Risk | Evidence | Status |
|---|---|---|---|---|
| 1 | The stronger attack left out a gap of exactly 60 s and padding to the exact limit | High | MLP at 60 s: 52.02 → **60.73%** before, 14.04 → **15.88%** after the defence. Trees and all 1 s results unchanged | Corrected; `src/test_dense_attack.py` |
| 2 | The "five stricter splits" were nearly one split | High | Twenty random splits: macro F1 0.644 / 0.620 / 0.616, single splits 0.41-0.77 (earlier claim: 0.846 / 0.829 / 0.735) | Replaced |
| 3 | No control for the defence | High | Random samples do as well for Random Forest at 60 s (9.34 against 9.27%) and for the MLP; worse for XGBoost (11.67 against 6.66%) | New experiment; claim narrowed to XGBoost |
| 4 | Low attack success might mean distrust of everything unusual | High | 58-73% of changed normal packets are called attacks before the defence, 70-76% after | New experiment; stated in abstract, chapters 5-6 and slides |
| 5 | Attack functionality not tested | High | Broker test shows acceptance only | **Open.** O2 stays "achieved in part" |
| 6 | Chapter 3 described a plan | Medium | Compared with the code | Rewritten; changes from the proposal in section 4.11 |
| 7 | Several papers were described with figures they do not contain | High | `CITATION_AUDIT.md` | Corrected |
| 8 | Macro F1 after the defence appeared as 0.8569 and 0.8565 | Low | Two defended models: main and extended change set | Explained in 5.4.1 |
| 9 | Attack tables seemed to disagree | Medium | Different seeds and attacks | Explained in 5.4.2 |
| 10 | MLP defence unstable | Medium | At least 90% of brute force still evades in 5 of 10 runs at 60 s | Reported, not fixable within scope |
| 11 | Attack and defence on one simulated dataset, one split | Medium | Second dataset shares only brute force | **Open**, stated as a limit |
| 12 | Speed measured on a laptop | Low | - | **Open**, stated as a limit |
| 13 | Results register mixed old and new files for a short time | Medium | File pattern too wide | Corrected before use; the program now checks the number of files |

## 4. Values that must not be used

- Random Forest 4.9%, XGBoost 29.3%, MLP 75.2% (15 November)
- After-defence 0.39%, 6.64%, 6.79%, robustness 99.58%, F1 0.8688 (16 November)
- Defended MLP 1.84%, 0.00%, robustness 92.87% (first run of 2 January)
- Second dataset 0.9268, 0.9131, 0.7432 (first run)
- MLP at 60 s 52.02% and 14.04%; "four of ten runs"
- Stricter splits 0.846, 0.829, 0.735
