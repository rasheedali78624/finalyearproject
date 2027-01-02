# How to run this project

Everything runs on an ordinary laptop, without a graphics card. Times are from a MacBook Pro
(10 cores, 16 GB). Run each command from the repository folder, one at a time.

## 1. What you need

- Python 3.14.2 and the exact packages in `requirements.txt`.
- MQTTset (Vaccari et al., 2020). The code only reads it and expects this layout:
  - `.../Data/FINAL_CSV/` with `mqttdataset_reduced.csv`, `train70_reduced.csv`, `test30_reduced.csv`
  - `.../Data/PCAP/` with the captures (broker test only)
- MQTT-IoT-IDS2020, the `packet_features` folder (second dataset only), in
  `~/Downloads/P1/Datasets/MQTT-IoT-IDS2020/`. For another place, set `IDS2020_DIR`.
- Mosquitto 2.1.4 (broker test only).

The default data folder is `~/Downloads/P1/Datasets/MQTTset/Data/FINAL_CSV`. For another place:

```bash
export MQTT_DATA_DIR=/path/to/Data/FINAL_CSV
```

To confirm you have the same main file, this should print
`7846fd9842621235462c1aa924f96bfb43a4a8bb05d5d9b920949ec99cf829d3`:

```bash
shasum -a 256 ~/Downloads/P1/Datasets/MQTTset/Data/FINAL_CSV/mqttdataset_reduced.csv
```

## 2. Set up once

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

## 3. Run, in this order

These write to `results/` and **replace what is there**. To keep earlier results, run in a
fresh clone instead.

| Step | Command | Time |
|---|---|---|
| Packet rules, 10 checks | `python3 src/test_constraints.py` | seconds |
| O1 detection | `python3 src/run_phase1.py` | 11 min |
| O2 attack, O3 defence, O4 trade-off | `python3 src/run_phase2to4.py` | 9 min |
| O2 validity audit | `python3 src/o2_validity_audit.py` | under 1 min |
| Why some packets still pass | `python3 src/o3_overlap_check.py` | 2 min |
| O1 on the second dataset | `python3 src/ids2020_baseline.py` | 11 min |
| Why detectors do not transfer | `python3 src/ids2020_false_alarms.py` | under 1 min |
| Overfitting check | `python3 src/overfitting_check.py` | 1 min |
| Class weighting check | `python3 src/sensitivity_checks.py` | under 1 min |
| Broker test, inputs | `python3 mosquitto_testbed/extract_inputs.py` | under 1 min |
| Broker test | `python3 mosquitto_testbed/replay_check.py` | 7 min |
| Independent checks (its five stricter splits are replaced by the random splits below) | `python3 src/independent_checks.py --only A,B,C,D,H` | 7 min |
| Stronger attack, trees | `python3 src/independent_checks.py --only E --models RandomForest,XGBoost --seeds 42,43,44` | 2 min |
| Stronger attack, MLP | `python3 src/independent_checks.py --only E --models MLP --seeds 42,43,44,45,46,47,48,49,50,51` | 6 min |
| The stronger attack covers the first one | `python3 src/test_dense_attack.py` | seconds |
| Near copies | `python3 src/near_duplicate_check.py` | about 1 min |
| Near copies, by message shape | `python3 src/near_duplicate_check.py --templates` | about 1 min |
| Twenty random splits | `python3 src/random_group_splits.py --group record` | a few min |
| The same, near copies together | `python3 src/random_group_splits.py --group shape` | a few min |
| The same, message shapes together | `python3 src/random_group_splits.py --group template` | a few min |
| Random samples as a control | `python3 src/random_noise_control.py` | a few min |
| False alarms on changed normal packets | `python3 src/false_alarm_check.py` | about 2 min |
| Results register | `python3 src/results_register.py` | seconds |

Seed 42 is the main seed; O3 uses 42, 43 and 44. The random splits use seeds that the program sets itself.

## 4. What you should get

Macro F1 on de-duplicated data: Random Forest 0.8559, XGBoost 0.8673, MLP 0.8030. Attack success,
known changes, three seeds: Random Forest 10.52 to 6.34%, XGBoost 16.48 to 6.62%, MLP 55.51 to 7.78%.
Second dataset, de-duplicated: 0.8202, 0.8299, 0.6508.
Stronger attack on the MLP, ten seeds, waits up to 60 s: 60.73% before and 15.88% after the defence.
The reference tables are in `docs/phase1/`, `docs/phase2/mac_run_20270102_rulefix/` and
`docs/phase2/mac_run_20270102_final_checks/`. Every reported value, with its source file, is in
`docs/final/MASTER_RESULTS_REGISTER.csv`.

| Folder | What the programs write there |
|---|---|
| `results/phase1/tables/` | Detection, cross-validation, second dataset |
| `results/phase2/tables/` | Attack, defence, trade-off |
| `results/audit/tables/` | Stronger attack, splits, near copies, control, false alarms |

To compare a new run with a saved one, number by number:

```bash
python3 src/compare_runs.py <saved results folder> <new results folder>
```

The two second-dataset programs and the last nine rows of the table above were added after the check
below. They have not been run from a clean clone. The control rebuilt the saved models and gave the same values.

**Checked on 2 January 2027:** a clean clone with a fresh environment gave 53 of 53 tables identical
(9,005 values; speed is not compared). That was on the same Mac. On a different type of computer the
trees and the MLP on de-duplicated data matched in O1, but the MLP on the published split did not.
