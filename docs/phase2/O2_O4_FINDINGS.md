# O2–O4 Findings — Attacks, Defence, Trade-off

**Source:** O2: `src/phase2_attacks.py`, Rasheed's Mac, 16 Nov 2026, seed 42
(`mac_run_20261116/`). O3, O4 and the look-alike check: `src/phase3_defence.py`,
`src/phase4_tradeoff.py`, `src/o3_overlap_check.py`, same Mac, 2 Jan 2027, seeds
42, 43 and 44 (`mac_run_20270102/`). Figures written as `mean (lowest-highest)`
are over those three seeds.

All attacks target the models trained on **Variant B** (the de-duplicated,
leak-free split from Phase 1). Read `O2_O4_DESIGN.md` for how each number is
produced.

> **Two sets of earlier numbers are withdrawn. Do not quote them.**
> - 15 Nov attack figures (RF 4.9%, XGBoost 29.3%, MLP 75.2%): unrealistic packets.
> - 16 Nov after-defence figures (XGBoost 0.39%, MLP 6.64%, RF 6.79%; robustness
>   99.58%; defended F1 0.8688): the defence was trained on packets made from
>   the test set. See "What was corrected (1 Jan 2027)".

---

## What was corrected (1 Jan 2027): the defence experiment

The defence's training samples were made from **test** rows, and the defended
models were then scored on that same test set with the same list of changes.
Now the samples are made from **training** rows only, by attacking models that
had not seen those rows; the defended models face a second attack with values
they were not trained on; and everything is repeated for three seeds. The
undefended figures for seed 42 came out identical to the 16 Nov run, so only the
defence changed. Effect of the fix on XGBoost: after-defence attack success is
6.60%, not 0.39%.

## What was corrected (16 Nov 2026)

`src/o2_validity_audit.py` sorted every successful evasion of the 15 Nov run by
the kind of packet it was. Of XGBoost's 1,443 evasions (report set), only 387
were MQTT packets an attacker sends; 820 had an impossible length (for example
"padding" a row with no MQTT packet in it), 223 were broker replies and 13 were
bare TCP rows. For the MLP, 1,098 of 3,929 were attacker-sent MQTT packets.

Three rules in `src/constraints.py` were then fixed:

1. **Scope.** Only MQTT packet types a client sends are attacked (CONNECT,
   PUBLISH, PUBREL, SUBSCRIBE, UNSUBSCRIBE, PINGREQ, DISCONNECT). Bare TCP rows
   and broker replies are never changed. Bare TCP rows are excluded because the
   dataset has no address fields, so the sender cannot be identified; this can
   understate the attacker but not overstate it.
2. **Padding** is allowed only on variable-length packet types.
3. **`tcp.len`** must move by exactly the padding added. The earlier absolute
   rule (`tcp.len ≥ mqtt.len + 2`) is broken by 11.95% of real MQTT rows and
   had silently blocked every change to them, including all 125 SlowITe
   CONNECT packets.

Also: SlowITe's keep-alive is now fixed (constraint table row 11), and the
attack table records `no_allowed_change` (0 for every class in this run, so
every evaluated packet was genuinely attacked).

**Audit of this run (16 Nov, Mac):** all 5,841 saved evasions across the three
models and two constraint sets are attacker-sent MQTT packets; 0 impossible
lengths, 0 broker replies, 0 bare TCP rows. The per-class counts equal the
`evasions` column of the attack table.

---

## Headline

1. **Outside `malformed`, the tree models are almost never evaded**, even
   undefended: XGBoost on 1 of 1,673 attacked packets, Random Forest on 2.
2. **After adversarial training, no attack in these tests got through outside
   `malformed`.** With the
   report constraint set, the average over dos, flood, bruteforce and slowite is
   0.00% for all three models, in all three seeds, under both attacks.
3. **About a third of `malformed` cannot be fixed with these features.** 186 of
   574 attacker packets (32.40%) equal a real legitimate packet on every field
   except timing. The attacker only has to wait about a second. For dos, flood,
   bruteforce and slowite this is true of 0 packets.
4. **That is the whole remaining gap.** Defended XGBoost still loses 33.02% of
   `malformed` and Random Forest 31.77%, almost exactly that third.
5. **The undefended MLP is fragile and erratic:** 55.51% mean attack success,
   but 30.36% to 80.72% depending on the seed.
6. **For deployment: XGBoost, adversarially trained.** Best clean F1 (0.8678),
   robustness level with the others (93.26%), 1.1 MB, 0.105 ms per packet.

---

## O2 — Attack success rate

Share of detected, attacker-sent packets of each class that the attack
disguised as legitimate. "Report" constraint set (timing, padding, keep-alive).

| Class | Packets attacked | Random Forest | XGBoost | MLP |
|---|---|---|---|---|
| dos | 1,200 (sampled from 16,243) | 0.00% | 0.00% | 97.50% |
| flood ⚠️ | 68 | 2.94% | 0.00% | 7.35% |
| bruteforce | 280 | 0.00% | 0.36% | 100.00% |
| malformed | 566–574 | 51.22% | 82.04% | 98.76% |
| slowite | 125 | 0.00% | 0.00% | 100.00% |
| **mean of 5 classes** | | **10.83%** | **16.48%** | **80.72%** |
| mean without malformed | | 0.73% | 0.09% | 76.21% |

"Extended" set (also QoS/retain): means RF 10.94%, XGBoost 16.48%, MLP 82.40%.
**Over three seeds** (report set, same changes): RF 10.73% (10.54-10.83), XGBoost
16.48% in every seed, **MLP 55.51% (30.36-80.72)**. The MLP column above is its
worst seed: dos is 97.50% there but 0.00% in another. Quote the MLP with its range.

XGBoost's results are identical in both sets; the QoS/retain lever gave the
attacker nothing extra against it.

⚠️ `flood` has 68 attacker packets in the test set; its rate is noisy and is
reported but not relied upon.

**Reading it**

- **The two means tell different stories, so always give both.** The 5-class
  mean for the tree models is almost entirely the `malformed` class.
- **`malformed` needs separate treatment.** These packets break the protocol on
  purpose, so "keep the packet protocol-valid" does not strictly apply to them;
  the rules here only guarantee the attacker changed timing or padding and
  nothing else. The direction review (change 3) already recommended handling
  this class separately. One changed field is enough (mean fields changed 1.0).
- **dos, bruteforce and slowite are almost never evadable on the tree models**
  within this attacker's limits: one success (XGBoost, 1 of 280 bruteforce
  packets) across all three classes and both tree models.
- **The MLP's weakness is general**, not tied to one class.
- **Attack success is measured on packets the model detects.** Packets missed
  with no attack at all are counted in `missed_without_attack` (at most 8 per
  class here) and included in `end_to_end_miss_pct`.

**Scope of the claim.** In the test set, attacker-sent MQTT packets are 59.50%
of dos rows, 85.00% of flood, 21.33% of bruteforce, 40.34% of malformed and
16.13% of slowite. The rest are broker replies and bare TCP rows, which this
attack does not touch.

## O3 — Defence: adversarial training, then attacked again

Training samples come from training rows only. Two attacks on the test set:
**known** = the O2 list of changes; **unseen** = new delays, paddings and
keep-alives the defence was not trained on. Report constraint set:

| Model | Known: before → after | Unseen: before → after | After, without `malformed` | Clean macro F1: before → after |
|---|---|---|---|---|
| Random Forest | 10.73% → 6.35% (6.34-6.38) | 7.30% → 4.36% (0.07-6.52) | 0.00% | 0.8560 → 0.8562 |
| XGBoost | 16.48% → 6.60% (6.57-6.62) | 10.52% → 6.64% (6.57-6.69) | 0.00% | 0.8673 → 0.8666 |
| MLP | 55.51% → 1.84% (0.11-4.91) | 52.49% → 1.91% (0.11-5.12) | 0.00% | 0.7988 → 0.7953 |

Extended set (also QoS/retain), known: RF 10.85% → 6.35%, XGBoost 16.48% → 6.64%,
MLP 66.75% → 5.48%. Outside `malformed` the worst four-class average is 1.61% (MLP,
seed 42, unseen).

**Why the trees stop at about 6.5%** (`o3_overlap_check.py`). One message shape
(PUBLISH, `mqtt.len` 12, `tcp.len` 14) is sent both by legitimate clients and by
the malformed attack. In the de-duplicated data, its 1,213 legitimate packets have a median gap of 0.9999 s;
its 606 malformed packets, 0.0025 s. Timing is the only thing that separates them, and the
attacker controls timing. With a gap of 0.9 s or more there are 952 legitimate
packets and 30 malformed ones, so a detector that flagged them would mostly flag
legitimate traffic. 186 of 574 packets, averaged over five classes, is 6.48%.

**Do not read the MLP as the most robust.** Attack success counts only packets a
model detects. The defended MLP detects 379-388 of the 574 `malformed` packets;
it misses the rest with no attack at all. Counting those, end-to-end misses
(unseen) are MLP 7.95%, XGBoost 6.72%, RF 4.36%.

**Dropped samples.** 352-364 tree-model samples per run were dropped because they
equal a test row. For seed 42 these are one packet shape repeated, and it is
that legitimate message. Keeping it instead (seed 42) changes the known-attack
result for Random Forest (6.34% → 0.03%) but not the unseen one (6.52% → 6.48%),
and does not help XGBoost. It memorises one exact delay; a slightly different
delay still gets through. This is why the unseen attack is needed.

**Feature hardening: no consistent benefit.** Trees barely change on attack
success and lose about 0.003 F1; the MLP gets worse on the report set (known
1.84% → 9.24%).

## O4 — Robustness vs accuracy vs cost

Robustness = 100 − attack success, using the more successful of the two attacks
in each seed (extended set). Speed and size measured on Rasheed's Mac.

| Model | Clean F1 (base → def) | Robustness (base → def) | Latency/packet (def) | Size (def) |
|---|---|---|---|---|
| Random Forest | 0.8560 → 0.8566 | 89.15% → 93.52% (93.28-93.66) | 3.066 ms | 42.3 MB |
| XGBoost | 0.8673 → **0.8678** | 83.52% → 93.26% (93.05-93.43) | **0.105 ms** | 1.1 MB |
| MLP | 0.7987 → 0.7929 | 33.25% → 92.87% (88.39-95.11) | 0.169 ms | **0.12 MB** |

Figure: `mac_run_20270102/o4_tradeoff.png`.

**Recommendation: XGBoost, adversarially trained.** After defence the three are
about equally robust, so accuracy and cost decide: XGBoost has the best clean F1,
and is about 39 times smaller and 29 times faster than Random Forest.

## Answers to the research questions

- **RQ1 (does detection survive an aware adversary?):** For the tree models,
  yes for dos, flood, bruteforce and slowite, and no for `malformed`. For the
  neural network, no: 55.51% mean evasion, 30.36% to 80.72% by seed.
- **RQ2 (what perturbations preserve validity and function?):** added delay and
  payload padding on client-sent, variable-length packets; keep-alive on
  CONNECT (except SlowITe); QoS/retain with dependent fields. Encoded in
  `constraints.py`. Confirmed on a live broker, 2 Jan 2027
  (`BROKER_TEST_RESULTS.md`).
- **RQ3 (which defence works?):** adversarial training, fully outside
  `malformed` and partly within it. The remainder is a limit of per-packet
  features, not of the training: those packets look like real traffic. Seeing
  it would need information across packets (rates, sessions). That is untested
  future work. Feature hardening adds no consistent value.
- **RQ4 (trade-off?):** adversarial training costs the trees almost nothing in
  accuracy, latency or size; XGBoost is the best operating point.

## Limits (state these plainly)

- **Three seeds, one split.** The ranges cover model, sampling and attack-list
  variation, not a different train/test split, and are not confidence intervals.
- **The attack list is fixed in advance.** It does not learn from the model's
  answers, so a smarter attacker could do better.
- **Validity ≠ effect.** The rules keep the perturbed packets legal MQTT; they
  do not show that a delayed or padded attack still harms the broker.
- **Checked on one broker only** (Mosquitto 2.1.4): all accepted when sent promptly, but
  440 MLP disguises wait longer than the broker allows before login.
- **Per-packet view.** Bare TCP rows and broker replies of an attack are not
  perturbed, and the detector may still flag the attack through them.
- The attacker may only *increase* delay and padding.
- MQTTset only; simulated traffic from eight sensors.
- `flood` rates rest on 68 packets.
