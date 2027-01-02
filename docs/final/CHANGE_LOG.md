# Change log: from FULL_DRAFT to FINAL_v2

Date: 2 January 2027. No earlier file was changed or deleted. The full list of 160 text changes, with the wording before and after, is in the private file `P2_Change_Log_Detailed.xlsx`.

| What | Why | Evidence |
|---|---|---|
| MLP at 60 s: 52.02 → 60.73% before and 14.04 → 15.88% after the defence; "four" → "five of ten runs" | The stronger attack had left out a few values | `strong_attack_all_seeds.csv`, `src/test_dense_attack.py` |
| Five stricter splits replaced by twenty random ones; scores on unseen shapes 0.62-0.64 | The five were almost the same split | `random_splits_*.csv` |
| New section 5.4.6 and Table 5.12: random samples against adversarial samples | A named limitation that could be closed | `noise_control_*.csv` |
| New section 5.4.7 and Table 5.13: false alarms on changed normal packets | To test whether resistance is only distrust | `false_alarms_*.csv` |
| New Table 5.4 and Figure 5.1: near copies | Exact duplicates are not the whole problem | `near_copies_*.csv` |
| Chapter 3 rewritten as what was done; section 4.11 lists changes from the proposal | It described plans that were not followed | Code in `src/` |
| Literature review corrected; Table 2.1 compares evaluation practice; one reference added | Some figures were not in the cited papers | `CITATION_AUDIT.md` |
| Gap reworded; four abstract-only sources named | The earlier claim was too strong | Chapter 2 |
| Tables 5.5-5.12 renumbered to 5.6-5.15, Figures 5.1-5.3 to 5.2-5.4 | New tables and one new figure | - |
| Why attack tables and macro F1 values differ is explained | They looked inconsistent | Sections 5.4.1, 5.4.2, 5.5 |
| Claims about order of the models softened | The order changes with the split | `random_splits_shape.csv` |
| Conclusion, future work and both abstracts updated | To match the above | Chapters 5-6 |
| Figures 2.1, 3.1 and 3.2 redrawn | Small text; old plan shown | - |
| Unused symbols and abbreviations no longer listed | Checked by program | - |

Research objectives, title, scope and datasets were not changed.
