# Mosquitto testbed: does a real broker accept the disguised packets?

The O2 attack changes *feature rows* and checks them against the MQTT 3.1.1 rules
in `src/constraints.py`. That is a check on paper, using our own rules. This
testbed asks an independent judge: a real Eclipse Mosquitto broker.

## Run it

```bash
brew install mosquitto
```

```bash
python3 mosquitto_testbed/extract_inputs.py
```

```bash
python3 mosquitto_testbed/replay_check.py
```

Run them from the repository folder with the project's virtual environment active.
No extra Python packages are needed. The second script starts its own broker on
127.0.0.1:18883 (this computer only), runs about six minutes, and stops it.

`extract_inputs.py` writes to `mosquitto_testbed/inputs/`, which git ignores: it
holds real payloads from the MQTTset captures, and this repository is public.

## What counts as "accepted"

Only an answer from the broker. Sending a packet proves nothing.

| Verdict | Evidence needed |
|---|---|
| accepted | the reply MQTT 3.1.1 prescribes (CONNACK 0, PUBACK, PUBREC, SUBACK ...); for QoS 0 PUBLISH, which has no reply, a second client received that exact message; for DISCONNECT, the broker's own log |
| refused | CONNACK with an error code, or SUBACK 0x80 |
| closed_by_broker | the broker cut the connection, which is how MQTT 3.1.1 rejects an invalid packet |
| timeout | no answer and no cut within 2 seconds |
| unexpected_reply | a reply of the wrong kind |
| indeterminate | the session stayed healthy but nothing shows what the broker did (for example a PUBLISH to a `$SYS` topic, which Mosquitto silently ignores) |
| connection_failure | the test session itself could not be opened |
| not_buildable | no MQTT packet with those field values can exist |

## The five parts

1. **Controls.** Ten valid and ten deliberately invalid packets. If the invalid
   ones were accepted, the rest of the test would mean nothing.
2. **Disguised packets.** Every successful O2 disguise and the real packet it came
   from, rebuilt from the feature values.
3. **Captured attack payloads.** Real bytes from MQTTset's own captures, before
   and after the same kind of disguise. This is the fair test for `malformed`:
   the question is not "is it accepted?" but "does the broker react the same way?".
4. **Real waiting.** A random 150 disguises, sent after really waiting the delay
   the attack chose.
5. **Silent before login.** How long the broker lets a client sit before CONNECT
   (`--only-idle` runs just this part, about a minute).

Results of 2 January 2027: `docs/phase2/BROKER_TEST_RESULTS.md`.

Output: `results/broker/` (`summary.txt`, `every_packet.csv`, `mosquitto_log.txt`,
`tables/`).

## Limits

- The dataset stores lengths, not contents, so part 2 uses filler topics and
  payloads of the right length.
- It shows that packets are valid MQTT. It does **not** show that a slowed-down
  attack still does damage; that needs a load test.
- One broker and version, default limits, any login accepted.
