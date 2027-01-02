# Citation and reference audit

Date: 2 January 2027. The report has 30 references. Every citation has an entry and every entry is cited (checked by program).
Authors, year, venue and DOI were checked against Crossref. Claims were checked against the paper itself where the full text was available.

**This check was made by an AI assistant. It does not replace your own reading: read each paper before the defence, starting with the rows marked ★.**

| Reference | Read as | Finding | Action in the report |
|---|---|---|---|
| ★ Vaccari et al. (2020) | Full text | "97% / 95% precision" is not in the paper. Accuracy is 0.947-0.994 for five of six models, 87-91% on balanced data made by copying records | Corrected |
| ★ Hindy et al. (2021) | Full text | "98%, FPR below 2%" is not in the paper. Packet features 65.39-88.55%, two-way flows 96.61-99.97%; Random Forest recall on brute force 15.15% with packet features | Corrected; compared in chapter 5 |
| ★ Mohamed & Taherdoost (2026) | Full text | Random noise does as well as adversarial training for Random Forest; both defended models flag most changed normal flows; 103,575 duplicates kept | Used for two new experiments |
| ★ Vitorino et al. (2023) | Full text | Random Forest least affected (binary); XGBoost best in multi-class | Supports the text |
| ★ Aljuhani et al. (2026) | **Abstract only** | Evasion on MQTTset | Marked as abstract only |
| ★ Han & Lee (2025) | **Abstract only** | LightGBM, two query-based attacks | Marked as abstract only |
| Flood et al. (2024) | **Abstract only** | Design problems in seven datasets | Marked as abstract only |
| Prajisha & Vasudevan (2022) | **Abstract only** | 98.35% on MQTTset | Added; marked as abstract only |
| Díaz-Longueira et al. (2026) | Full text | 0.992-0.993 accuracy, F1 0.804; duplicates removed; traffic from their own testbed, three files merged | "Merged set of MQTT datasets" corrected |
| Chowdary et al. (2026) | Full text | Data is MQTTEEB-D; best accuracy 0.919 | Corrected. The number of techniques was not confirmed, so the report says "several" |
| Elsi et al. (2025) | Full text | No claim about imbalance; binary did better | Corrected |
| Bankó et al. (2025) | Full text | Review of DDoS detection in IoT; names imbalance and overfitting | Reworded |
| Shibi & Ramachandran (2025) | Full text | Gives 96.5%, 95.0% and 94.64% in different places | Difference stated |
| Yadav et al. (2025) | Full text | 99.77% is for UDP scan only; brute force 98.47% | Corrected |
| Jiang et al. (2026) | Full text | 99.7% accuracy, loss at most 1.8% | Corrected |
| Tarish et al. (2025) | Full text | 15-22% gain, in simulation | "In simulation" added |
| Ikhsanudin et al. (2023) | Full text | 99.6%, 0.8% false alarms; only part is MQTT | Corrected |
| Muñoz Castañeda et al. (2023) | Full text | 0.994 (DoS), 0.961 (man in the middle) | Corrected |
| Al-Begain et al. (2022) | Full text | Home router, packet threshold | Corrected |
| Alabdulatif et al. (2024) | Full text | 99.93%, CICIoT2023 | Corrected |
| Benaddi et al. (2022) | Full text | Synthetic records help one weak class | Corrected |
| Sharma & Chen (2024) | Full text | Success above 86%; feature masking left for later | Supports the text |
| Yan et al. (2024) | Full text | Average above 75%; very long gaps cause timeouts | Supports the text |
| Swain et al. (2024) | Full text | Changes timing only | Supports the text |
| Debicha et al. (2023) | Full text | Attacker does not know the defence | Supports the text |
| Ennaji et al. (2025) | Full text | Most studies assume full knowledge | Supports the text |
| Khazane et al. (2024) | Full text | Claim was too strong | Softened |
| Laghari et al. (2024) | Full text | The five groups of weaknesses are this report's grouping | Said so |
| Alharbi et al. (2025), Ma et al. (2025) | Full text | - | Support the text |

## Still open

1. Four papers were seen only as abstracts. Ask the UM library for the full texts of Aljuhani et al. and Han & Lee first: they are the closest to this work.
2. The MQTT 3.1.1 standard is named but not cited, because Dr. Bryan asked for academic sources from 2020 on. He needs to decide.
3. Nwachukwu-Nwokeafor (evasion on MQTTset) is not in Crossref and its date is unclear, so it is left out. Know that it exists.
4. The gap is worded as "not found among the thirty sources reviewed". It is not a claim to be first.
