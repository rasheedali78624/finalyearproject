| model | variant | clean_macro_f1 | robustness_pct | robustness_lowest | robustness_highest | latency_ms_per_packet | model_size_kb |
|---|---|---|---|---|---|---|---|
| RandomForest | baseline | 0.856 | 89.22 | 89.06 | 89.53 | 3.217 | 42049.2 |
| RandomForest | defended | 0.8565 | 93.52 | 93.28 | 93.66 | 3.126 | 42260.4 |
| XGBoost | baseline | 0.8673 | 83.52 | 83.52 | 83.52 | 0.105 | 1080.1 |
| XGBoost | defended | 0.8679 | 93.25 | 93.05 | 93.38 | 0.105 | 1088.7 |
| MLP | baseline | 0.7987 | 33.25 | 17.6 | 51.86 | 0.165 | 123.4 |
| MLP | defended | 0.794 | 84.95 | 76.58 | 90.14 | 0.164 | 123.4 |
