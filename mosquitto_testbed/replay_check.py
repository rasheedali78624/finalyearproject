"""
replay_check.py — does a real Mosquitto broker treat the disguised packets as
genuine MQTT? (O2 validity test; no extra Python packages needed)

    python3 mosquitto_testbed/extract_inputs.py   # once, needs the dataset
    python3 mosquitto_testbed/replay_check.py     # starts and stops its own broker

Every packet is written to the socket as raw bytes, and every verdict needs an
answer FROM THE BROKER. Sending a packet is never counted as acceptance.

  accepted            the broker gave the answer MQTT 3.1.1 prescribes: CONNACK 0,
                      PUBACK, PUBREC, SUBACK, ... or, for a QoS 0 PUBLISH (which has
                      no reply), a second client really received that message
  refused             the broker answered with an error code (CONNACK > 0, SUBACK 0x80)
  closed_by_broker    the broker cut the connection: how MQTT 3.1.1 rejects a packet
  timeout             no answer and no cut within the time limit
  unexpected_reply    an answer of the wrong kind
  indeterminate       the session stayed healthy, but nothing shows what the broker
                      did with the packet
  connection_failure  the test session itself could not be opened
  not_buildable       no MQTT packet with these field values can exist

Parts: 1 controls (known good and known bad packets: can this test fail at all?),
2 disguised packets from O2, 3 real captured attack payloads before and after the
same kind of disguise, 4 a sample sent after really waiting the chosen delay,
5 how long the broker lets a client sit silent before logging in
(`--only-idle` runs just part 5, about a minute).
"""
import asyncio
import gzip
import json
import platform
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from utils import save_table                                    # noqa: E402

OUT = ROOT / "results" / "broker"
CONF = HERE / "mosquitto.conf"
HOST, PORT = "127.0.0.1", 18883
LIMIT = 2.0               # seconds to wait for an answer
CONNECT, PUBLISH, SUBSCRIBE, UNSUBSCRIBE, DISCONNECT = 1, 3, 8, 10, 14
NAMES = {1: "CONNECT", 2: "CONNACK", 3: "PUBLISH", 4: "PUBACK", 5: "PUBREC", 6: "PUBREL", 7: "PUBCOMP",
         8: "SUBSCRIBE", 9: "SUBACK", 10: "UNSUBSCRIBE", 11: "UNSUBACK", 12: "PINGREQ", 13: "PINGRESP",
         14: "DISCONNECT"}
REPLY = {1: 2, 6: 7, 8: 9, 10: 11, 12: 13}
PINGREQ = b"\xc0\x00"


# ------------------------------------------------------------- building packets
def length_bytes(n):
    """MQTT 'remaining length' (3.1.1, 2.2.3): 1 byte up to 127, 2 up to 16,383."""
    out = b""
    while True:
        n, low = divmod(n, 128)
        out += bytes([low | (128 if n else 0)])
        if not n:
            return out


def packet(first_byte, body):
    return bytes([first_byte]) + length_bytes(len(body)) + body


def text(s):
    s = s if isinstance(s, bytes) else s.encode()
    return len(s).to_bytes(2, "big") + s


def connect(cid, flags=2, keepalive=60, extra=b"", level=4):
    return packet(0x10, text("MQTT") + bytes([level, flags]) + keepalive.to_bytes(2, "big") + text(cid) + extra)


def from_features(row, tag):
    """Exactly one MQTT packet with these field values, or None if impossible. The
    dataset stores lengths, not contents, so ids, topics and payloads are filler."""
    f = {k: int(round(v)) for k, v in row.items() if k != "tcp.time_delta"}
    kind, n, first = f["mqtt.msgtype"], f["mqtt.len"], f["mqtt.hdrflags"]
    mid = f["mqtt.msgid"].to_bytes(2, "big")
    if kind == CONNECT:
        flags = f["mqtt.conflags"]
        creds = [bool(flags & 128), bool(flags & 64)]
        free = n - 10 - 2 - 2 * sum(creds)
        if free < 0:
            return None
        pw = min(4, free // 4) if any(creds) else 0
        cid = (tag + "x" * n)[:free - pw * sum(creds)]
        body = text("MQTT") + bytes([f["mqtt.ver"], flags]) + f["mqtt.kalive"].to_bytes(2, "big") \
            + text(cid) + b"".join(text("p" * pw) for c in creds if c)
    elif kind == PUBLISH:
        head = 2 + (2 if f["mqtt.qos"] else 0)
        topic = tag[:max(0, n - head)]
        body = text(topic) + (mid if f["mqtt.qos"] else b"")
        body += b"x" * (n - len(body))
    elif kind in (SUBSCRIBE, UNSUBSCRIBE):
        tail = b"\x00" if kind == SUBSCRIBE else b""
        free = n - 2 - 2 - len(tail)
        if free < 1:
            return None
        body = mid + text((tag + "x" * n)[:free]) + tail
    else:
        body = mid[:n] if n else b""
    return packet(first, body) if len(body) == n else None


def split_packets(raw):
    """Cut raw bytes into whole MQTT packets; None if they do not fit exactly."""
    out, at = [], 0
    while at < len(raw):
        n, shift, i = 0, 0, at + 1
        while True:
            if i >= len(raw) or shift > 21:
                return None
            n |= (raw[i] & 127) << shift
            shift += 7
            i += 1
            if not raw[i - 1] & 128:
                break
        if i + n > len(raw):
            return None
        out.append((raw[at], raw[i:i + n]))
        at = i + n
    return out


def pad(raw, extra):
    """Lengthen the first packet by `extra` bytes without touching its other content."""
    parts = split_packets(raw)
    if not parts:
        return None
    first, body = parts[0]
    kind = first >> 4
    if kind == CONNECT and len(body) >= 12:                      # longer client id
        at = 2 + int.from_bytes(body[:2], "big") + 4
        n = int.from_bytes(body[at:at + 2], "big")
        body = body[:at] + text(body[at + 2:at + 2 + n] + b"x" * extra) + body[at + 2 + n:]
    elif kind == PUBLISH:                                        # longer payload
        body += b"x" * extra
    elif kind == SUBSCRIBE and extra >= 4:                       # one more harmless topic
        body += text("x" * (extra - 3)) + b"\x00"
    else:
        return None
    return packet(first, body) + b"".join(packet(f, b) for f, b in parts[1:])


# ------------------------------------------------------------ talking to the broker
class Session:
    def __init__(self, reader, writer):
        self.r, self.w = reader, writer

    @classmethod
    async def open(cls):
        return cls(*await asyncio.wait_for(asyncio.open_connection(HOST, PORT), LIMIT))

    async def send(self, raw):
        self.w.write(raw)
        await self.w.drain()

    async def read(self, limit=LIMIT):
        """One broker packet as (type, body); 'closed' or 'timeout' otherwise."""
        async def one():
            first = (await self.r.readexactly(1))[0]
            n, shift = 0, 0
            while True:
                b = (await self.r.readexactly(1))[0]
                n |= (b & 127) << shift
                shift += 7
                if not b & 128:
                    break
            return first >> 4, await self.r.readexactly(n)
        try:
            return await asyncio.wait_for(one(), limit)
        except (asyncio.TimeoutError, TimeoutError):
            return "timeout", b""
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            return "closed", b""

    def close(self):
        self.w.close()


class Listener:
    """A second client, subscribed to everything: proof that a PUBLISH was delivered."""

    async def start(self):
        self.s, self.got = await Session.open(), Counter()
        await self.s.send(connect("LISTENER", keepalive=0) + packet(0x82, b"\x00\x01" + text("#") + b"\x00"))
        assert (await self.s.read())[0] == 2 and (await self.s.read())[0] == 9
        self.task = asyncio.create_task(self.run())
        return self

    async def run(self):
        while True:
            kind, body = await self.s.read(3600)
            if kind == "closed":
                return
            if kind == PUBLISH:
                n = int.from_bytes(body[:2], "big")
                self.got[body[2:2 + n], body[2 + n:]] += 1


class Tester:
    def __init__(self, listener):
        self.listener, self.n, self.rows = listener, 0, []

    def tag(self):
        self.n += 1
        return f"T{self.n:05d}"

    async def test(self, raw, wait=0.0, **info):
        """Send one payload and record what the broker did."""
        tag = self.tag()
        row = {"test": tag, **info, "sent_bytes": len(raw or b""), "outcome": "", "reply": "",
               "hex": (raw or b"").hex()[:120]}
        self.rows.append(row)
        if raw is None:
            row["outcome"] = "not_buildable"
            return row
        kind, flags = raw[0] >> 4, raw[0] & 15
        row["packet"] = NAMES.get(kind, f"type {kind}")
        try:
            s = await Session.open()
        except (OSError, asyncio.TimeoutError, TimeoutError):
            row["outcome"] = "connection_failure"
            return row
        try:
            if kind != CONNECT:                                  # normal login first
                await s.send(connect(tag))
                k, body = await s.read()
                if k != 2 or body[1]:
                    row["outcome"] = "connection_failure"
                    return row
            if wait:
                await asyncio.sleep(wait)
            parts = split_packets(raw)
            want = None                                          # PUBLISH the listener should see
            if kind == PUBLISH and parts and len(parts[0][1]) >= 2:
                b = parts[0][1]
                n = int.from_bytes(b[:2], "big")
                want = b[2:2 + n], b[2 + n + (2 if flags & 6 else 0):]
            before = self.listener.got[want] if want else 0
            await s.send(raw)
            if kind != DISCONNECT:
                await asyncio.sleep(0.02)
                await s.send(PINGREQ)                            # "are you still there?"
            await self.judge(s, row, kind, flags, want, before)
        except (ConnectionError, OSError):
            row["outcome"] = "closed_by_broker"
        finally:
            s.close()
        return row

    async def judge(self, s, row, kind, flags, want, before):
        qos = (flags >> 1) & 3
        expect = {1: 4, 2: 5}.get(qos) if kind == PUBLISH else REPLY.get(kind)
        replies, verdict, end = [], None, None
        while end is None:
            k, body = await s.read()
            if isinstance(k, str):
                end = k
                break
            replies.append(NAMES[k] + (f"({body[1]})" if k == 2 else f"({body[2:].hex()})" if k == 9 else ""))
            if k == expect and verdict is None:
                bad = (k == 2 and body[1]) or (k == 9 and 0x80 in body[2:])
                verdict = "refused" if bad else "accepted"
                if kind == 12:
                    break
            elif k == 13:                                        # answer to our PINGREQ
                end = "alive"
            elif k != PUBLISH and verdict is None:
                verdict = "unexpected_reply"
        row["reply"] = " ".join(replies + ([end] if end in ("closed", "timeout") else []))
        if kind == DISCONNECT:
            row["outcome"] = "see_log" if end == "closed" else "timeout"
        elif verdict:
            row["outcome"] = verdict
        elif end == "closed":
            row["outcome"] = "closed_by_broker"
        elif end == "timeout":
            row["outcome"] = "timeout"
        else:
            row["outcome"] = "indeterminate"
            for _ in range(25):
                if want and self.listener.got[want] > before:
                    row["outcome"] = "accepted"
                    row["reply"] += " delivered"
                    break
                await asyncio.sleep(0.02)

    async def many(self, jobs, at_once):
        gate = asyncio.Semaphore(at_once)

        async def run(j):
            async with gate:
                await self.test(**j)
        await asyncio.gather(*(run(j) for j in jobs))


# ------------------------------------------------------------------- the four parts
def controls():
    pub = lambda first, topic, rest=b"": packet(first, text(topic) + rest)          # noqa: E731
    good = {"CONNECT": connect("ctl-a"), "CONNECT, 200-byte client id": connect("c" * 200),
            "CONNECT, user and password": connect("ctl-b", 0xC2, extra=text("user") + text("pw")),
            "PUBLISH QoS 0": pub(0x30, "ctl/0", b"hi"), "PUBLISH QoS 1": pub(0x32, "ctl/1", b"\0\1hi"),
            "PUBLISH QoS 2": pub(0x34, "ctl/2", b"\0\1hi"), "SUBSCRIBE": packet(0x82, b"\0\1" + text("a") + b"\0"),
            "UNSUBSCRIBE": packet(0xA2, b"\0\1" + text("a")), "PINGREQ": PINGREQ, "DISCONNECT": b"\xe0\x00"}
    bad = {"CONNECT, unknown protocol level 9": connect("ctl-c", level=9),
           "CONNECT, reserved flag set": connect("ctl-d", 3),
           "CONNECT, password flag but no user flag": connect("ctl-e", 0x42, extra=text("pw")),
           "PUBLISH, QoS 3 (does not exist)": pub(0x36, "ctl/3", b"\0\1hi"),
           "PUBLISH, wildcard in topic": pub(0x30, "ctl/#", b"hi"),
           "SUBSCRIBE, wrong header bits": packet(0x80, b"\0\1" + text("a") + b"\0"),
           "SUBSCRIBE, no topic": packet(0x82, b"\0\1"), "length field of 5 bytes": b"\x30\xff\xff\xff\xff\x01",
           "packet type 0 (does not exist)": b"\x00\x00",
           "PUBLISH, claims 100 bytes, sends 9": b"\x30\x64" + text("ctl/4") + b"hi"}
    return good, bad


async def idle_login(t):
    """CONNECT sent after the connection has been open and silent for a while."""
    await t.many([dict(raw=connect(t.tag()), wait=float(w), part="5 idle before login", group="CONNECT", item=w)
                  for w in range(2, 62, 2)], 30)


async def run_all(data):
    listener = await Listener().start()
    t = Tester(listener)
    if data is None:
        await idle_login(t)
        return t.rows
    good, bad = controls()
    for what, packets in (("good", good), ("bad", bad)):
        for name, raw in packets.items():
            await t.test(raw, part="1 controls", group=what, item=name)

    jobs = []
    for i, e in enumerate(data["evasions"]):
        rows = {k: dict(zip(data["features"], e[k])) for k in ("orig", "new")}
        for k, row in rows.items():
            raw = from_features(row, t.tag())
            jobs.append(dict(raw=raw, part="2 disguised", group=e["class"], item=i, model=e["model"], set=e["set"], version=k,
                             feature_tcp_len=row["tcp.len"], single=rows["orig"]["tcp.len"] == rows["orig"]["mqtt.len"] + 1
                             + len(length_bytes(int(rows["orig"]["mqtt.len"])))))
    await t.many(jobs, 50)

    for cls, plist in data["captured"].items():                  # one at a time: ids repeat
        for i, p in enumerate(plist):
            raw = bytes.fromhex(p["hex"])
            if split_packets(raw) is None:                       # a fragment of a longer stream
                if cls != "malformed":
                    continue
            base = dict(part="3 captured", group=cls, item=i, weight=p["count"])
            await t.test(raw, version="original", **base)
            for n in (16, 120, 500):
                await t.test(pad(raw, n), version=f"padded +{n}", **base)
            if raw[0] >> 4 == CONNECT and len(raw) >= 14:
                for ka in (0, 1, 65535):
                    await t.test(raw[:10] + ka.to_bytes(2, "big") + raw[12:] if raw[1] < 128 else None,
                                 version=f"keep-alive {ka}", **base)

    rng = np.random.default_rng(42)
    n = min(150, len(data["evasions"]))
    jobs = []
    for i in rng.choice(len(data["evasions"]), n, replace=False):
        e = data["evasions"][i]
        new, orig = (dict(zip(data["features"], e[k])) for k in ("new", "orig"))
        wait = new["tcp.time_delta"] - orig["tcp.time_delta"]
        jobs.append(dict(raw=from_features(new, t.tag()), wait=wait, part="4 real wait", group=e["class"],
                         item=int(i), model=e["model"], set=e["set"], version="new", waited_s=round(wait, 3)))
    await t.many(jobs, 75)
    await idle_login(t)
    return t.rows


# ------------------------------------------------------------------------- reporting
def add_log_evidence(rows, log_text):
    """DISCONNECT has no reply, so read the broker's own log for it."""
    lines = {}
    for line in log_text.splitlines():
        for tag in set(re.findall(r"\bT\d{5}\b", line)):
            lines.setdefault(tag, []).append(line.split(": ", 1)[-1])
    for r in rows:
        mine = [x for x in lines.get(r["test"], []) if not x.startswith("Sending")]
        r["broker_log"] = mine[-1][:140] if mine else ""
        if r["outcome"] == "see_log":
            ok = any(x.startswith("Received DISCONNECT") for x in mine)
            r["outcome"] = "accepted" if ok else "closed_by_broker"


def table(df, index, name, say, weight=None):
    w = df[weight].fillna(1) if weight else pd.Series(1, df.index)
    out = pd.crosstab([df[c] for c in index], df["outcome"], values=w, aggfunc="sum").fillna(0).astype(int)
    built = out.drop(columns="not_buildable", errors="ignore").sum(axis=1)
    acc = out["accepted"] if "accepted" in out else 0
    out["sent"] = built
    out["accepted_pct"] = (100 * acc / built.where(built > 0)).round(2)
    out = out.reset_index()
    say("\n" + name.replace("_", " ").upper())
    say(out.to_string(index=False))
    save_table(out, name, say, subdir="broker")


def main():
    exe = shutil.which("mosquitto") or next((p for p in ("/opt/homebrew/sbin/mosquitto", "/usr/sbin/mosquitto",
                                                         "/usr/local/sbin/mosquitto") if Path(p).exists()), None)
    if not exe:
        sys.exit("Mosquitto is not installed. On a Mac: brew install mosquitto")
    OUT.mkdir(parents=True, exist_ok=True)
    idle = "--only-idle" in sys.argv
    data = None if idle else json.load(gzip.open(HERE / "inputs" / "broker_test_inputs.json.gz"))
    lines = []

    def say(x=""):
        print(x, flush=True)
        lines.append(str(x))

    version = subprocess.run([exe, "-h"], capture_output=True, text=True).stdout.splitlines()[0]
    say(f"{version}; MQTT 3.1.1; {platform.platform()}; Python {platform.python_version()}; "
        f"{datetime.now():%Y-%m-%d %H:%M}")
    log_path = OUT / ("mosquitto_log_idle.txt" if idle else "mosquitto_log.txt")
    with open(log_path, "w") as log:
        broker = subprocess.Popen([exe, "-c", str(CONF), "-v"], stdout=log, stderr=subprocess.STDOUT)
        try:
            time.sleep(1)
            if broker.poll() is not None:
                sys.exit(f"The broker did not start; see {log_path}")
            t0 = time.time()
            rows = asyncio.run(run_all(data))
            say(f"{len(rows):,} tests in {time.time() - t0:.0f} s; broker still running at the end: "
                f"{broker.poll() is None}")
        finally:
            broker.terminate()
            broker.wait(10)
    add_log_evidence(rows, log_path.read_text(errors="replace"))
    df = pd.DataFrame(rows)
    i5 = df[df.part == "5 idle before login"]
    ok, cut = i5[i5.outcome == "accepted"]["item"], i5[i5.outcome == "closed_by_broker"]["item"]
    say(f"5. SILENT BEFORE LOGIN: still accepted after {ok.max()} s, cut off from {cut.min()} s; "
        f"clean cut-off: {bool(ok.max() < cut.min())}")
    if idle:
        save_table(i5[["item", "outcome", "reply"]].rename(columns={"item": "silent_s"}), "idle_before_login",
                   say, subdir="broker")
        return
    (OUT / "tables").mkdir(exist_ok=True)
    df.to_csv(OUT / "every_packet.csv", index=False)

    c = df[df.part == "1 controls"]
    say("\n1. CONTROLS: the test is only trustworthy if good packets pass and bad ones do not")
    say(c[["group", "item", "outcome", "reply"]].to_string(index=False))
    save_table(c[["group", "item", "outcome", "reply"]], "controls", say, subdir="broker")
    say(f"controls as expected: {bool(((c.group == 'good') == (c.outcome == 'accepted')).all())}")

    d = df[df.part == "2 disguised"]
    table(d, ["set", "model", "group", "version"], "disguised_packets", say)
    table(d[d.version == "new"], ["set", "model"], "validity_rate_by_model", say)
    pair = d.pivot(index="item", columns="version", values="outcome")
    say(f"disguised packet got the same outcome as its original: {(pair.new == pair.orig).sum():,} of {len(pair):,}")
    one = d[(d.version == "new") & d.single & (d.outcome != "not_buildable")]
    gap = one.sent_bytes - one.feature_tcp_len
    say(f"bytes on the wire minus tcp.len in the disguised row (single-packet rows): "
        f"{ {int(k): int(v) for k, v in gap.value_counts().items()} }")

    p = df[df.part == "3 captured"]
    table(p, ["group", "version"], "captured_payloads", say, weight="weight")
    o = p[p.version == "original"].set_index(["group", "item"]).outcome
    q = p[(p.version != "original") & (p.outcome != "not_buildable")]
    same = q.outcome.values == o.loc[list(zip(q.group, q.item))].values
    s = pd.DataFrame({"group": q.group.values, "same": same}).groupby("group")["same"].agg(["sum", "count"])
    say("\nchanged payload got the same outcome as the captured original (distinct payloads):")
    say(s.to_string())
    w = df[df.part == "4 real wait"].copy()
    w["wait"] = pd.cut(w.waited_s, [-1, 10.5, 31, 61], labels=["up to 10 s", "10-31 s", "over 31 s"]).astype(str)
    table(w, ["packet", "wait"], "after_real_wait", say)
    say("\ndisguises that are a login (CONNECT) and wait 32 s or more:")
    T, M = (data["features"].index(f) for f in ("tcp.time_delta", "mqtt.msgtype"))
    slow = Counter((e["set"], e["model"]) for e in data["evasions"]
                   if e["new"][M] == 1 and e["new"][T] - e["orig"][T] >= 32)
    say("  ".join(f"{k}: {v}" for k, v in sorted(slow.items())) or "none")
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
