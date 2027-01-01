# Broker test results (2 January 2027)

*Repeated on 2 January 2027 after two rule fixes, on the new disguises and with the
extended set (QoS, retain) added. Conclusions are the same as in the first run.*

**Question.** Does a real MQTT broker treat the disguised packets as genuine MQTT?

**Answer.** Yes, all of them, when they are sent promptly. When the attacker really
waits as long as the attack chose, a current Mosquitto hangs up on slow logins, which
rules out 440 of the neural network's 2,139 disguises. None of the tree models' are
affected.

| | |
|---|---|
| Broker | Eclipse Mosquitto 2.1.4 (Homebrew, macOS arm64); login limit also checked on 2.0.18 (Linux) |
| Protocol | MQTT 3.1.1, any login accepted, this computer only (`mosquitto_testbed/mosquitto.conf`) |
| Input | every O2 disguise, report and extended sets, seed 42, each with the real row it came from; real payloads from MQTTset's captures |
| Commands | `extract_inputs.py`, then `replay_check.py` (391 s) |
| Full record | `results/broker/` on the student's Mac. `every_packet.csv` holds captured bytes, so it is not in this public repository |

## 1. Can the test fail? Yes

All 10 valid control packets were accepted. None of the 10 invalid ones were: 1 refused
with an error code, 8 cut off, 1 timed out.

## 2. Disguised packets, sent without the wait

| Model | Report set: accepted of sent | Extended set: accepted of sent |
|---|---|---|
| Random Forest | 290 of 290 | 299 of 299 |
| XGBoost | 467 of 467 | 467 of 467 |
| MLP | 2,139 of 2,139 | 2,173 of 2,173 |
| **Total** | **2,896 of 2,896 (100%)** | **2,939 of 2,939 (100%)** |

Each of the 5,835 got the same outcome as the packet it came from. Where the row was a
single packet (3,227 cases), the bytes really sent equalled the row's `tcp.len` every time.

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

150 random disguises (both sets) were sent after the actual wait the attack had chosen.

| Packet | Wait | Accepted | Cut off |
|---|---|---|---|
| CONNECT (login) | up to 10 s | 11 | 0 |
| CONNECT (login) | over 31 s | 0 | **19** |
| PUBLISH | up to 60 s | 119 | 0 |
| SUBSCRIBE | over 31 s | 1 | 0 |

The broker's log gives the reason: `exceeded timeout`. Mosquitto 2.1.4 still accepted a
login after 30 s of silence and cut it off from 32 s. **Version 2.0.18 still accepted it
after 60 s**, so the limit depends on the version.

On 2.1.4 this rules out 440 report-set disguises (438 in the extended set), all from the
MLP. In the first run they were 253 bruteforce, 184 malformed, 2 dos and 1 flood. The 19
were tested; the rest follow from the measured limit.

| Usable on Mosquitto 2.1.4, wait included (report set) | |
|---|---|
| Random Forest, XGBoost | 100% |
| MLP | 1,699 of 2,139 = 79.43% |

## 5. What may be claimed

**Safe:** "All 2,896 report-set disguised packets were accepted as valid MQTT 3.1.1 by Mosquitto
2.1.4 when sent without the added delay. With the delay included, 440 exceeded the
broker's login timeout." (Or, for both sets together: 5,835 disguised packets.)

**Not safe:** that the attacks still do damage. That needs a load test. The dataset also
records lengths and not contents, so part 2 used filler text of the right length, and
any login was accepted, so nothing here measures password guessing.
