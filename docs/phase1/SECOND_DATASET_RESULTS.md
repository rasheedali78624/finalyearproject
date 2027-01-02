# O1 on a second dataset: MQTT-IoT-IDS2020 (2 January 2027)

Approved by the student on 2 January 2027; **Dr. Bryan still has to be told.** It keeps the promise of
the P1 report and the plural "datasets" in O1. Detection only: no attack and no defence, because brute
force is the only attack type both datasets share. The files were already on the Mac; nothing was
downloaded, and their SHA-256 values are the same before and after.

Code: `src/ids2020_baseline.py` (11 min) and `src/ids2020_false_alarms.py` (half a minute).
Tables: `second_dataset_20270102/`. Seed 42, one split, no range over seeds.

## Results

Macro F1 on the test rows. UDP scan has 23 distinct rows (7 in the test set), so no claim is made on it.

| Split | Test rows also in training | RF | XGBoost | MLP |
|---|---|---|---|---|
| Random | 90.57% | 0.8712 | 0.8745 | 0.7571 |
| By connection | 89.35% | 0.8748 | 0.8780 | 0.7804 |
| **De-duplicated (main)** | 0% | **0.8202** | **0.8299** | **0.6508** |
| De-duplicated, without UDP scan | 0% | 0.9002 | 0.9010 | 0.8113 |

Trained on one dataset, tested on the other (legitimate against brute force, 12 shared fields):

| Trained on | Tested on | RF macro F1 / false alarms | XGBoost | MLP |
|---|---|---|---|---|
| MQTTset | MQTTset | 0.995 / 0.7% | 0.995 / 0.7% | 0.985 / 2.6% |
| MQTTset | IDS2020 | 0.393 / 87.2% | 0.393 / 87.2% | 0.366 / 90.1% |
| IDS2020 | IDS2020 | 0.823 / 21.2% | 0.831 / 25.0% | 0.825 / 26.8% |
| IDS2020 | MQTTset | 0.437 / 78.3% | 0.850 / 20.1% | 0.485 / 80.0% |

## What it means

- The models compare as on MQTTset: the two tree models are close, the MLP is weaker.
- The same data problems appear: many repeated rows, and 48.94% of the randomly drawn rows have values
  that occur under more than one label (best possible accuracy on them 85.80%).
- Detectors do not transfer. MQTTset's normal traffic never opens or closes a connection; the other
  dataset's normal clients open one for every message. So the model calls every normal SYN and CONNECT
  packet an attack (`false_alarms_by_packet.csv`; that table uses `normal.csv` only, 89.1% overall).

## Withdrawn

The very first run (11:27 that day, de-duplicated macro F1 0.9268, 0.9131, 0.7432) joined connections
that used the same port again. That gave false time gaps of about 11 seconds, which the models
learned. Now each opening packet starts a new connection: 1,000,430 brute force connections, which
fits the 1,000,000 CONNECT packets in the file (it was 14,544). Two corrected runs gave identical tables.
