"""
extract_inputs.py — collect what the broker test needs (run once, where the data is).

    python3 mosquitto_testbed/extract_inputs.py

Reads only. Writes mosquitto_testbed/inputs/broker_test_inputs.json.gz with
  evasions : the disguised packets saved by O2 (feature rows), each with the
             closest real test packet it could have come from
  captured : real attack payloads (bytes) sent to the broker in MQTTset's own
             packet captures, distinct payloads only, with how often each occurred
"""
import gzip
import json
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
import config                                                   # noqa: E402
import constraints as K                                         # noqa: E402
from data_loader import encode, load_raw, variant_b             # noqa: E402

PCAPS = {"bruteforce": "bruteforce.pcapng", "flood": "capture_flood.pcap",
         "dos": "capture_malariaDoS.pcap", "malformed": "malformed.pcap", "slowite": "slowite.pcap"}
PCAP_DIR = Path(config.FULL_CSV).parent.parent / "PCAP"
KEEP = 300                 # distinct payloads per class (random, fixed seed)
BROKER_PORT = 1883


def frames(path):
    """Yield (link type, frame bytes) from a pcap or pcapng file."""
    b = path.read_bytes()
    if b[:4] == b"\x0a\x0d\x0d\x0a":                            # pcapng
        at, e, links = 0, "<", []
        while at + 12 <= len(b):
            if b[at:at + 4] == b"\x0a\x0d\x0d\x0a":
                e = "<" if b[at + 8:at + 12] == b"\x4d\x3c\x2b\x1a" else ">"
                links = []
            kind, size = struct.unpack(e + "II", b[at:at + 8])
            if kind == 1:
                links.append(struct.unpack(e + "H", b[at + 8:at + 10])[0])
            elif kind == 6:
                iface, _, _, cap = struct.unpack(e + "IIII", b[at + 8:at + 24])
                yield links[iface], b[at + 28:at + 28 + cap]
            at += size
        return
    e = "<" if b[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
    link, at = struct.unpack(e + "I", b[20:24])[0] & 0xFFFF, 24
    while at + 16 <= len(b):
        cap = struct.unpack(e + "I", b[at + 8:at + 12])[0]
        yield link, b[at + 16:at + 16 + cap]
        at += 16 + cap


def tcp_payload_to_broker(link, f):
    """TCP payload if this IPv4 frame goes to the broker port, else None."""
    off = {1: 14, 113: 16, 0: 4, 101: 0, 276: 20}[link]
    if link == 1 and f[12:14] == b"\x81\x00":
        off += 4
    if len(f) < off + 20 or f[off] >> 4 != 4 or f[off + 9] != 6:
        return None
    total = struct.unpack(">H", f[off + 2:off + 4])[0]
    t = off + (f[off] & 15) * 4
    if struct.unpack(">H", f[t + 2:t + 4])[0] != BROKER_PORT:
        return None
    return f[t + (f[t + 12] >> 4) * 4: off + total] or None


def captured():
    out, rng = {}, np.random.default_rng(config.SEED)
    for cls, name in PCAPS.items():
        seen = Counter(p for link, f in frames(PCAP_DIR / name)
                       if (p := tcp_payload_to_broker(link, f)))
        types = Counter()
        for p, n in seen.items():
            types[p[0] >> 4] += n
        keys = sorted(seen)
        pick = keys if len(keys) <= KEEP else [keys[i] for i in rng.choice(len(keys), KEEP, replace=False)]
        out[cls] = [{"hex": p.hex(), "count": seen[p]} for p in pick]
        print(f"{cls:10s} {name}: {sum(seen.values()):,} payloads to the broker, {len(seen):,} distinct, "
              f"kept {len(pick)}; packet types (first 4 bits) {dict(sorted(types.items()))}")
    return out


def evasions():
    X, y, _ = encode(load_raw(config.FULL_CSV))
    v = variant_b(X, y)
    Xte, yte = v["X_test"].to_numpy(float), v["y_test"].to_numpy()
    T, TL, ML, KA = (K.IDX[f] for f in ("tcp.time_delta", "tcp.len", "mqtt.len", "mqtt.kalive"))
    fixed = [i for i in range(len(K.FEATURES)) if i not in (T, TL, ML, KA)]
    # apply_perturbation() also rewrites these three in PUBLISH packets so they agree
    # with each other; a real packet that broke those rules is then "repaired"
    repaired = [K.IDX[f] for f in ("mqtt.dupflag", "mqtt.msgid", "mqtt.hdrflags")]
    loose = [i for i in fixed if i not in repaired]
    names = sorted(np.unique(yte))
    out = []
    for m in ("RandomForest", "XGBoost", "MLP"):
        z = np.load(config.PROJECT_ROOT / "results" / "phase2" / "attacks" / f"{m}_report.npz")
        classes = [names[int(i)] for i in z["y"]]
        none, fixed_up = 0, Counter()
        for a, c in zip(z["X"], classes):
            base = (yte == c) & (Xte[:, T] <= a[T] + 1e-12) & (Xte[:, ML] <= a[ML]) \
                & np.isclose(a[TL] - Xte[:, TL], a[ML] - Xte[:, ML])
            src = Xte[base & (Xte[:, fixed] == a[fixed]).all(1)]
            if not len(src):
                src = Xte[base & (Xte[:, loose] == a[loose]).all(1)]
                fixed_up[c] += bool(len(src))
            if not len(src):
                none += 1
                continue
            o = src[np.lexsort((-src[:, T], src[:, KA] != a[KA], -src[:, ML]))[0]]
            out.append({"model": m, "class": c, "new": a.tolist(), "orig": o.tolist()})
        print(f"{m}: {len(classes)} disguised packets, no source row found for {none}; "
              f"broken header fields repaired on the way: {dict(fixed_up)}")
    return out


if __name__ == "__main__":
    data = {"features": K.FEATURES, "captured": captured(), "evasions": evasions()}
    p = HERE / "inputs" / "broker_test_inputs.json.gz"
    p.parent.mkdir(exist_ok=True)
    with open(p, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as g:
        g.write(json.dumps(data).encode())
    print(f"saved {p} ({p.stat().st_size:,} bytes)")
