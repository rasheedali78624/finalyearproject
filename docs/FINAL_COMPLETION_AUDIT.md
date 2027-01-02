# Final completion audit

> **Replaced on 2 January 2027 by `docs/final/TECHNICAL_AUDIT.md`.** Kept as history. These figures here are out of date:
> MLP 52.02% and 14.04% (now 60.73% and 15.88%), "4 of 10 starts" (now 5), and the five stricter splits.

**Started 2 January 2027 (Malaysia time).** Stage reached: initial assessment (stages 1-7).
Implementation work (stage 8) has started only where it was safe and reversible.

**Status words.** *Fully satisfied* / *Partially satisfied* / *Not satisfied* /
*Cannot yet be verified* / *Not applicable*.

## 1. Short answer

The experiments are sound and reproduce exactly. The project is **not** ready to
submit, mainly because the report is still the P1 proposal: it has no
implementation, results, discussion or conclusion chapters, and 40 of the 60 P2
marks are given for the report.

Four findings need different wording from what has been said so far:

1. Most of the neural network's large O2 figure depends on the attacker waiting more than
   a second, often a minute, before each packet. That is not a working flood. Capped at
   one second it drops from 52.02% to 13.98% (ten starts).
2. **The neural network's defence is unreliable.** With ten random starts, password
   guessing (`bruteforce`) still gets through in four. The earlier "0.00% outside
   `malformed` for all three models" holds only for the two tree models.
3. The Random Forest defence does almost nothing for `malformed` once the attacker
   tries harder.
4. "Leak-free" is true only for exact copies. Most non-DoS test packets have a
   near-twin in training that differs only in timing.

## 2. Official requirements

Source: *Briefing for Research Project*, August 2025 (rubrics on slides 9-11), held
by the student, not in this repository. **No 2026/27 version has been seen**, so a
newer rubric or timeline may exist.

| Requirement | Source document | Current implementation | Evidence | Status | Required action |
|---|---|---|---|---|---|
| Report: elaborate clearly on the implementation, consistently throughout (15) | P2 supervisor rubric 1 | Code complete; chapter 4 drafted 2 January 2027 | `src/`; `report_p2/` on the Mac | **Partially satisfied** | Student to read it; merge into the report |
| Report: present and justify the project, discuss and interpret the results, objectives achieved (20) | P2 supervisor rubric 2 | Results exist in notes, not in the report | `docs/phase2/O2_O4_FINDINGS.md`, section 4 below | **Not satisfied** | Write chapters 5 and 6 |
| Report: structured, in the required format (5) | P2 supervisor rubric 3; UM thesis guidelines 2021 | P1 format corrected after the supervisor's ten comments | P1 final report | **Partially satisfied** | Keep the format, extend to all chapters, Malay abstract, new declaration |
| Presentation: present and justify the project (8) | P2 panel rubric 1 | P1 slides only | P1 slide deck | **Not satisfied** | New 20-minute deck |
| Presentation: present and discuss the project output (8) | P2 panel rubric 2 | Result tables and figures exist | `results/` on the student's Mac | **Partially satisfied** | Put corrected results in the deck |
| Presentation: objectives met, clearly presented and analysed (4) | P2 panel rubric 3 | See section 3 | Section 3 | **Partially satisfied** | Close the O1 and O2 gaps |
| 10,000-30,000 words, main text | Briefing | About 8,000 words | P1 report | **Not satisfied** | Follows from the new chapters |
| Turnitin report | Briefing | None for P2 | - | **Cannot yet be verified** | Student runs it on the final report |
| Supervisor signature, upload, e-mail | Briefing | - | - | **Cannot yet be verified** | Student, after the presentation |
| P1 rubric (proposal) | Briefing | Completed September 2026 | P1 submission | **Not applicable** | None |

## 3. Objectives and promises made in the P1 report

| Requirement | Source document | Current implementation | Evidence | Status | Required action |
|---|---|---|---|---|---|
| O1: implement models on public MQTT dataset**s**, baseline performance | P1 report 1.4 | Three models on MQTTset and on MQTT-IoT-IDS2020 | Retrained in this audit, identical to 4 decimals; `docs/phase1/SECOND_DATASET_RESULTS.md` | **Fully satisfied** | Tell the supervisor (decision 3) |
| O2: attacks that keep protocol validity **and attack functionality**; measure impact | P1 report 1.4 | Attack done. Validity confirmed by a real broker. Functionality not protected against long waits | Sections 4.2, 4.5 | **Partially satisfied** | Report by waiting time |
| O3: constraint-aware defence under adaptive re-attack | P1 report 1.4 | Adversarial training, known and unseen re-attack, three seeds | Section 4.3 | **Fully satisfied** as an evaluation; the defence itself works for the trees only | Report the stronger attack and the ten starts |
| O4: robustness, accuracy, efficiency trade-off | P1 report 1.4 | Table and figure | Recomputed from O3, identical | **Fully satisfied** | State that latency was measured on a laptop |
| Cross-dataset validation, "a deliverable of phase one" | P1 report ch. 3 and abstract | Field mapping and one cross test (legitimate against brute force) | `docs/phase1/SECOND_DATASET_RESULTS.md` | **Fully satisfied** for the one shared attack type | State that detectors did not transfer |
| Every adversarial sample replayed on Mosquitto; protocol validity rate | P1 report 3.6, Table 3.6 | Every seed-42 disguise, both sets, sent to Mosquitto 2.1.4 | `docs/phase2/BROKER_TEST_RESULTS.md` | **Fully satisfied** for seed 42 | Report the rate with and without the wait |
| Hyperparameters chosen on a validation partition | P1 report ch. 3 | Library defaults used | `src/models.py` | **Not satisfied** | State plainly that defaults were used, and why |
| An established adversarial ML library | P1 report ch. 3 | Own constrained search | `src/phase2_attacks.py` | **Not satisfied** | Explain: those libraries do not enforce MQTT rules |
| Testbed in virtual machines | P1 report ch. 3 | Local broker, raw sockets | `mosquitto_testbed/` | **Partially satisfied** | Amend the text |
| Session-level leakage check | P1 report ch. 3 | Not possible: the file has no session, address or port fields. Exact copies grouped; near copies measured here | Section 4.1 | **Partially satisfied** | Explain, and report the stricter split |
| Repeated cross-validation, per-class recall, small-class caution | P1 report ch. 3 | Done | `docs/phase1/` | **Fully satisfied** | Carry into the report |
| Panel: reduce scope; is the data labelled; balance and overfitting | Panel, 26 Aug 2026 | One defence chosen; labels, balance and overfitting checked | `docs/phase1/OVERFITTING_CHECK.md` | **Fully satisfied** | Mention in the presentation |

## 4. Independent technical checks

Made with `src/independent_checks.py`, whose attack was written separately from the
project's own. Real data, student's Mac, Python 3.14.2, numpy 2.5.4, pandas 3.0.6,
scikit-learn 1.9.1, xgboost 3.4.1 (all as pinned in `requirements.txt`). It reads the
saved results and never changes them.

### 4.1 Data and O1

| Check | Result |
|---|---|
| `mqttdataset_reduced.csv` | 330,926 rows, 34 columns, no blank cells, 209,499 exact duplicates, sha256 `7846fd98...829d3` |
| Published split | 231,646 and 99,290 rows |
| Class counts, 12 constant columns | As documented |
| Retrain on Variant B | RF 0.8559, XGBoost 0.8673, MLP 0.8030: identical to the saved table |

**Near copies.** 27.85% of Variant B test rows have the same values as a training row
in everything but `tcp.time_delta`. By class: legitimate 100%, slowite 100%,
bruteforce 99.47%, malformed 98.81%, flood 77.50%, dos 13.73%.

Macro F1 over five different splits, mean (range):

| Model | Variant B (exact copies kept apart) | Stricter (near copies kept apart too) |
|---|---|---|
| Random Forest | 0.865 (0.855-0.875) | 0.846 (0.842-0.848) |
| XGBoost | 0.870 (0.859-0.877) | 0.829 (0.795-0.847) |
| MLP | 0.810 (0.798-0.832) | 0.735 (0.720-0.760) |

So the baselines are somewhat optimistic, and XGBoost is **not** clearly better than
Random Forest: it leads in all five ordinary splits by at most 0.012 and trails in
four of the five stricter ones. In the stricter split, `slowite` has so few distinct
shapes that its recall rests on a handful of packets.

### 4.2 O2: the attack depends on waiting

Attack success (%), dense search of about 2,240 versions per PUBLISH packet instead of
120, seed 42, mean of five attack classes; in brackets, without `malformed`.

| Longest extra wait per packet | Random Forest | XGBoost | MLP |
|---|---|---|---|
| none | 6.90 (0.00) | 0.00 (0.00) | 0.21 (0.27) |
| 0.1 s | 7.26 (0.37) | 0.04 (0.00) | 6.79 (0.27) |
| 1 s | 10.62 (0.74) | 16.48 (0.09) | 10.58 (0.64) |
| 60 s (project's limit) | 10.62 (0.74) | 16.48 (0.09) | 73.58 (67.28) |

**Found 2 January 2027 while writing chapter 4:** the project's 120 tries repeat each other. In the
report set a PUBLISH packet gets at most 34 different versions and a CONNECT packet at most 39, because
the random combinations use the same few values. No result is wrong, but the known-list attack is weaker
than "120 tries" suggests, so the stronger attack is the one to rely on. The unseen list hardly repeats
(at most 16 of 120 in 1,073 packets checked). Chapters 4 and 5 say this.

In the project's saved MLP evasions the median added wait is 60 s for `dos` and
`bruteforce`. Packets sent a minute apart are valid MQTT but no longer a flood.
**O2's 80.72% (seed 42) and 55.51% (three seeds) are protocol-valid rates, not rates
for a working attack.**

Over ten random starts (seeds 42-51) the undefended MLP averages 52.02% (31.20-82.14) with
waits up to 60 s and 13.98% (5.24-28.85) with waits of at most 1 s. With short waits,
attacks other than `malformed` almost never get through the tree models. *Correction:* an
earlier version said "any model", from seed 42 alone. In 3 of 10 starts about 91% of
`bruteforce` evades the undefended MLP even with waits of at most 1 s.

### 4.3 O3: does the defence survive a stronger attacker?

After the rule fixes, attack success (%), waits up to 60 s:

| Model | Project's attack, seeds 42-44 | Stronger attack | Stronger, without `malformed` |
|---|---|---|---|
| Random Forest | 10.52 -> 6.34 | 10.63 -> 9.27 (7.80-10.03), 3 seeds | 0.74 -> 0.00 |
| XGBoost | 16.48 -> 6.62 | 16.48 -> 6.66 (6.65-6.69), 3 seeds | 0.09 -> 0.00 |
| MLP | 55.51 -> 7.78 (0.11-18.32) | 52.02 -> 14.04 (0.11-28.09), **10 seeds** | 44.40 -> 9.08 (0.00-22.77) |

- Outside `malformed` the **tree models** reach 0.00% in every seed.
- **The neural network does not.** In 4 of 10 starts (seeds 42, 45, 47, 50) at least 90% of
  `bruteforce` still evades it. The first run showed 0.00% because its three starts
  happened to be good ones; a tiny change in the training samples flipped seed 42.
- **Random Forest on `malformed` goes only from 50.23% to 46.34% (39.02-50.17).** The
  improvement reported earlier came mostly from the small search budget.
- No defence sample equals a test row, no identical packet is on both sides of any
  training part, and rebuilt defended models agree with the saved ones on 100.00% of
  test rows.

### 4.4 Two small defects (both fixed and re-run on 2 January 2027)

The fixed rules are tested by `src/test_constraints.py`. O2 changed in one cell of 30
(Random Forest, `malformed`, 51.22 -> 50.17%), which now equals the separately written
attack. The re-run is also what exposed the neural network's instability in 4.3. Old
results are kept on the Mac in `results/old_before_rule_fix_20270102/`.

| Defect | Size | Effect | Action |
|---|---|---|---|
| Padding that takes a packet from 127 bytes or less to more than 127 needs a second length byte (MQTT 3.1.1, 2.2.3); `constraints.py` does not count it | **No saved evasion crosses that line** | None | Fixed. Turning QoS 0 into 1 now also adds the 2-byte message ID |
| For PUBLISH, `apply_perturbation` also rewrites `dupflag`, `msgid` and `hdrflags` so they agree; a `malformed` packet can be repaired this way | 6 RF and 6 MLP evasions, `malformed` only | Negligible | Fixed: header fields change only when QoS or retain does |

*Correction:* the first version of this audit said 1,168 MLP evasions were one byte
short. That was wrong: it counted packets that were already longer than 127 bytes.

### 4.5 Broker test

Run on 2 January 2027 on Mosquitto 2.1.4; details in `docs/phase2/BROKER_TEST_RESULTS.md`.

- All controls behaved: 10 valid accepted, 10 invalid not.
- **Protocol validity rate: 2,896 of 2,896 report-set and 2,939 of 2,939 extended-set
  disguises (100%)**, sent without the added wait. Repeated after the rule fixes.
- With the real wait, 440 MLP disguises (20.57%) exceed the broker's limit of about 30 s
  of silence before login. This supports decision 1: the 60 s result is an upper bound.
  Mosquitto 2.0.18 still accepted a login after 60 s, so the limit is version-dependent.
- The broker rejected none of the 1,724 captured `malformed` payloads; 95.07% were
  accepted as ordinary packets. That is why the class cannot be fully separated.

## 5. Results: previous and corrected

| Figure | Previous wording | Corrected wording |
|---|---|---|
| O1 ranking | XGBoost is best | XGBoost and Random Forest are close; the order depends on the split |
| Variant B | leak-free | free of exact copies; 27.85% of test rows have a near copy |
| O2, MLP | 80.72% evade | 55.51% over three seeds (30.36-80.72) if the attacker may wait up to 60 s; 13.98% (5.24-28.85, ten seeds, stronger attack) if at most 1 s |
| O2, Random Forest on `malformed` | 51.22% | 50.17% |
| O3, Random Forest | 10.73 -> 6.35% | 10.52 -> 6.34% for 120 tries; 10.63 -> 9.27% for the stronger attack |
| O3, XGBoost | 16.48 -> 6.60% | 16.48 -> 6.62%, the same under the stronger attack |
| O3, MLP | 55.51 -> 1.84% | 55.51 -> 7.78% (three seeds); 52.02 -> 14.04% (ten seeds, stronger attack) |
| O3, outside `malformed` | 0.00% for all three models | 0.00% for the tree models only; the MLP fails on `bruteforce` in 4 of 10 starts |
| O4, robustness after defence | 93.52 / 93.26 / 92.87% | RF 93.52, XGBoost 93.25, **MLP 84.95%** (76.58-90.14) |
| November post-defence figures | - | withdrawn, do not use |

## 6. Related work

- **"First such evidence" must be removed.** At least two studies already test evasion
  and adversarial training on MQTTset: Aljuhani et al. (2026, *Computers & Security*)
  and Nwachukwu-Nwokeafor (*Spanish Journal of Innovation and Integrity*; listed as
  2023, date to be confirmed). The abstracts describe perturbed representations,
  low-rate floods and Gaussian noise; full texts have not been read.
- What still looks distinctive, stated carefully: changes limited to fields an MQTT
  client controls, duplicates handled, several seeds, re-attack after defence, and a
  broker check.
- Prajisha and Vasudevan (2022) report 98.35% accuracy on MQTTset and Shibi and
  Ramachandran (2025) 95.0%; both seen in the abstracts only.
- Also on MQTTset: Han and Lee (2025, *IEEE Access, 13*, 199227-199246, 10.1109/access.2025.3635667),
  LightGBM under two query-based attacks with privacy-preserving adversarial training (abstract only).
- Mohamed and Taherdoost found that random-noise training did as well as adversarial training for
  Random Forest. This project has no such control; chapter 5 states it as a limit.
- Worth adding: Mohamed and Taherdoost (2026, ROBUSTIDS, 10.3389/fdata.2026.2018905), which also finds tree models
  hard to evade under realistic limits; Flood et al. (2024) on flaws in benchmark data.

### Reference list of the P1 report, checked against Crossref (2 January 2027)

All 25 entries exist. **Ten need correcting:**

| Entry as submitted | Problem | Correct |
|---|---|---|
| Vieira, L., et al. (2023) | Wrong authors | **Vitorino, J., Praça, I., & Maia, E.** (2023). *Annals of Telecommunications, 78*(7-8), 401-412. 10.1007/s12243-023-00953-y |
| Elsi, Z. R. S., & Darmawan, D. (2025) | Wrong co-author, four missing | Elsi, Z. R. S., Stiawan, D., Suprapto, B. Y., Arifin, M. A. S., Idris, M. Y., & Budiarto, R. *21*(5), 63-86. 10.3991/ijoe.v21i05.53485 |
| Tarish et al. (2026) | Wrong year, no venue, two authors missing | Tarish, H. A., Hassan, R., Zainol Ariffin, K. A., Jaber, M. M., & Ali Kazmi, S. H. (2025). ICEEI 2025, 1-6. 10.1109/iceei68459.2025.11330250 |
| Yadav et al. (2025) | Three authors missing | Add Reddy, G. V., Karthi, S., & Sugumaran, D. Pages 1184-1189. 10.1109/ic363308.2025.10956964 |
| Alabdulatif et al. (2024) | Wrong volume, no pages | *80*(3), 3655-3683. 10.32604/cmc.2024.054610 |
| Alharbi et al. (2024) | No venue | 2024 International Conference on IT Innovation and Knowledge Discovery (ITIKD), 1-14; register gives 2025. 10.1109/itikd63574.2025.11005154 |
| Hindy et al. (2020), arXiv | Published version exists | (2021). *Lecture Notes in Networks and Systems*, 73-84. 10.1007/978-3-030-64758-2_6 |
| Bankó, Z., ... Limpek, M. | Wrong initials | Bankó, M. B.; Limpek, M. B. |
| Sharma, N. | Wrong initial | Sharma, S. |
| Laghari, S. A. | Wrong initials | Laghari, S. U. A. Pages 139273-139289 |

Also add the article number to Ma et al. (21158) and page numbers and DOIs to the
conference papers. The other entries match on authors, year and source. Whether each
paper *says* what the report cites it for has **not** been checked yet.
Nwachukwu-Nwokeafor is not in Crossref, so treat it as a weak source.

## 7. Decisions for the supervisor

| # | Decision | Evidence | For | Against | Recommendation |
|---|---|---|---|---|---|
| 1 | How to state the O2 result | 4.2 | Showing both limits is honest and meets "attack functionality" | The headline number shrinks | Report 1 s as the main result, 60 s as the upper bound |
| 2 | O2-O4 on all rows or MQTT rows only | 99.89% of label conflicts are bare TCP rows | MQTT-only is cleaner | Everything would be re-run and re-explained | Keep all rows; attacks already touch MQTT packets only. Show MQTT-only O1 as a side table |
| 3 | MQTT-IoT-IDS2020 | O1 says "datasets"; the P1 report promised it; files already on the Mac | Closes a written promise | Only brute force overlaps, so cross-testing says little | **Done 2 January 2027 with the student's approval**: one small O1 baseline, no attacks. Inform the supervisor |
| 4 | Random Forest and MLP claims | 4.3 | - | - | Report both attacks; claim a working defence for XGBoost only, and report the MLP as unstable |
| 5 | The four Phase 1 choices (headline framing, class weighting, dropping `mqtt.msg`, the small `flood` class) | `docs/phase1/PHASE1_FINDINGS.md` | Already applied | - | Confirm as they are |
| 6 | Framing | 4.2, 4.3 | "How much of the reported risk is real for MQTT?" fits the evidence | Less dramatic | Adopt |

Approval is needed because each changes what the approved proposal promised or how its
main result is stated.

## 8. What needs running again

| Item | Needed? | Time on the Mac |
|---|---|---|
| O2-O4 after fixing 4.4 | **Done** | 8 min |
| Stronger attack for more seeds | **Done**: trees 42-44, MLP 42-51 | 4 min |
| Broker test on the new disguises | **Done** | 7 min |
| O1 | No: reproduced exactly | - |
| MQTT-IoT-IDS2020 baseline | **Done** | 11 min |

## 9. Order of work

1. ~~Broker test, the two small fixes, one confirming re-run~~ (done).
2. Supervisor decisions 1-6.
3. Report: ~~new chapters 4-6, corrected chapters 1-3~~ (drafted); ~~abstracts and one joined
   file~~ (drafted 2 January 2027).
4. Reproducibility guide, references, presentation.
5. Final check, Turnitin, signature, submission.

## 10. Submission checklist

| Item | Status |
|---|---|
| Code runs and results reproduce | Done: clean-copy run on 2 January 2027, 53 of 53 tables identical (same Mac) |
| Broker evidence | Done |
| Results and discussion (chapter 5) | Drafted 2 January 2027; needs the student's reading and supervisor decisions 1 and 4 |
| Implementation (chapter 4) | Drafted 2 January 2027; needs the student's reading |
| Conclusion (chapter 6) | Drafted 2 January 2027; needs the student's reading. It rates O2 "achieved in part" (attack effect not tested) and the others "achieved" |
| Corrected chapters 1-3 | Drafted 2 January 2027 as a new file, with a list of changes; needs the student's reading |
| English and Malay abstracts, 500 words or fewer each | Written 2 January 2027 (385 and 362 words); the Malay one needs a Malay speaker's check |
| One joined report | Done 2 January 2027 as a new file (`report_tools/`); needs opening in Word, reading and the supervisor's review |
| Declaration | Old signatures removed; student and witness must sign again |
| Every reference exists and is written correctly | Done for chapters 1-3: 29 entries, ten corrected, four added; one list in the joined report, every citation matched to an entry |
| Every citation supports its sentence | Not done |
| Presentation, 20 minutes | Not done |
| Turnitin, supervisor signature, upload | Student |
| Final dates for 2026/27 | **Unknown: student to confirm** |
