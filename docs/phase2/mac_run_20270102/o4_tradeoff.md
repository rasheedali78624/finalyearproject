| model | variant | clean_macro_f1 | robustness_pct | robustness_lowest | robustness_highest | latency_ms_per_packet | model_size_kb |
|---|---|---|---|---|---|---|---|
| RandomForest | baseline | 0.856 | 89.15 | 89.06 | 89.32 | 3.186 | 42049.2 |
| RandomForest | defended | 0.8566 | 93.52 | 93.28 | 93.66 | 3.066 | 42257.3 |
| XGBoost | baseline | 0.8673 | 83.52 | 83.52 | 83.52 | 0.105 | 1080.1 |
| XGBoost | defended | 0.8678 | 93.26 | 93.05 | 93.43 | 0.105 | 1076.0 |
| MLP | baseline | 0.7987 | 33.25 | 17.6 | 51.86 | 0.169 | 123.4 |
| MLP | defended | 0.7929 | 92.87 | 88.39 | 95.11 | 0.169 | 123.8 |
