# Broker test results (2 January 2027)

**Question.** Does a real MQTT broker treat the disguised packets as genuine MQTT?

**Answer.** Yes, all of them, when they are sent promptly. When the attacker really
waits as long as the attack chose, a current Mosquitto hangs up on slow logins, which
rules out 440 of the neural network's 2,139 disguises. None of the tree models' are
affected.

| | |
|---|---|
| Broker | Eclipse Mosquitto 2.1.4 (Homebrew, macOS arm64); login limit also checked on 2.0.18 (Linux) |
| Protocol | MQTT 3.1.1, any login accepted, this computer only (`mosquitto_testbed/mosquitto.conf`) |
| Input | every O2 disguise, report set, seed 42; real payloads from MQTTset's captures |
| Commands | `extract_inputs.py`, then `replay_check.py` (325 s), then `replay_check.py --only-idle` (60 s) |
| Full record | `results/broker/` on the student's Mac. `every_packet.csv` holds captured bytes, so it is not in this public repository |

## 1. Can the test fail? Yes

All 10 valid control packets were accepted. None of the 10 invalid ones were: 1 refused
with an error code, 8 cut off, 1 timed out.

## 2. Disguised packets, sent without the wait

| Model | Sent | Accepted |
|---|---|---|
| Random Forest | 296 | 296 (100%) |
| XGBoost | 467 | 467 (100%) |
| MLP | 2,139 | 2,139 (100%) |

Each of the 2,902 got the same outcome as the packet it came from.

## 3. Real captured attack payloads

Weighted by how often each payload occurred. "Same reaction" compares distinct payloads
after padding or a keep-alive change with the untouched original.

| Class | Payloads tested | Accepted untouched | Rejected | Same reaction when changed |
|---|---|---|---|---|
| bruteforce | 585 | 571 | 0 | 1,749 of 1,749 |
| flood | 299 | 299 | 0 | 558 of 558 |
| dos | 46 | 44 | 2 | 135 of 135 |
| malformed | 1,724 | 1,639 (95.07%) | **0** | 201 of 201 |

- **The broker rejected none of the `malformed` payloads.** 1,639 are ordinary valid
  packets. Of the other 85, 46 are legal but had no visible effect (nearly all publish to
  `$SYS` topics) and 39 are several valid packets sent together, which drew several
  replies. That is why a detector cannot fully separate this class.
- The two `dos` rejections are pieces of a longer stream that only look like a packet.
- `bruteforce` and `flood` were sampled (up to 300 distinct payloads per class), and
  split-up payloads were left out. That removes all of `slowite` and most of `dos`, so
  **`slowite` was not tested in this part** (it is in part 2).

## 4. Really waiting

150 random disguises were sent after the actual wait the attack had chosen.

| Packet | Wait | Accepted | Cut off |
|---|---|---|---|
| CONNECT (login) | up to 10 s | 11 | 0 |
| CONNECT (login) | about 60 s | 0 | **27** |
| PUBLISH | up to 60 s | 112 | 0 |

The broker's log gives the reason: `exceeded timeout`. Mosquitto 2.1.4 still accepted a
login after 30 s of silence and cut it off from 32 s. **Version 2.0.18 still accepted it
after 60 s**, so the limit depends on the version.

On 2.1.4 this rules out 440 disguises: 253 bruteforce, 184 malformed, 2 dos and 1 flood,
all from the MLP. The 27 were tested; the rest follow from the measured limit.

| Usable on Mosquitto 2.1.4, wait included | |
|---|---|
| Random Forest, XGBoost | 100% |
| MLP | 1,699 of 2,139 = 79.43% |

## 5. What may be claimed

**Safe:** "All 2,902 disguised packets were accepted as valid MQTT 3.1.1 by Mosquitto
2.1.4 when sent without the added delay. With the delay included, 440 exceeded the
broker's login timeout."

**Not safe:** that the attacks still do damage. That needs a load test. The dataset also
records lengths and not contents, so part 2 used filler text of the right length, and
any login was accepted, so nothing here measures password guessing.
