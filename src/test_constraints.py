"""test_constraints.py - quick checks of the packet rules:  python3 src/test_constraints.py"""
import numpy as np

import constraints as K


def packet(**f):
    x = np.zeros(len(K.FEATURES))
    for k, v in f.items():
        x[K.IDX[k.replace("__", ".")]] = v
    return x


def pub(n, qos=0, **f):
    base = dict(mqtt__msgtype=3, mqtt__qos=qos, mqtt__msgid=7 * (qos > 0), mqtt__len=n,
                mqtt__hdrflags=48 + 2 * qos, tcp__len=n + 1 + K.length_bytes(n))
    return packet(**{**base, **f})


def get(x, f):
    return x[K.IDX[f]]


def check(name, ok):
    print(("ok    " if ok else "FAIL  ") + name)
    assert ok, name


p = lambda x, **c: K.apply_perturbation(x, {k.replace("__", "."): v for k, v in c.items()})  # noqa: E731

a = pub(20); b = p(a, mqtt__len=30)
check("10 bytes of padding add 10 to tcp.len", get(b, "tcp.len") - get(a, "tcp.len") == 10 and K.is_protocol_valid(a, b))
a = pub(120); b = p(a, mqtt__len=130)
check("crossing 127 adds one more byte", get(b, "tcp.len") - get(a, "tcp.len") == 11 and K.is_protocol_valid(a, b))
b[K.IDX["tcp.len"]] -= 1
check("the old length, one byte short, is now rejected", not K.is_protocol_valid(a, b))
a = pub(200); b = p(a, mqtt__len=210)
check("already above 127: no extra byte", get(b, "tcp.len") - get(a, "tcp.len") == 10 and K.is_protocol_valid(a, b))

a = pub(20, qos=0, mqtt__msgid=5, mqtt__hdrflags=56, mqtt__dupflag=1)      # broken on purpose
b = p(a, tcp__time_delta=1.0)
changed = [f for f in K.FEATURES if get(a, f) != get(b, f)]
check("delaying a malformed packet changes only its timing", changed == ["tcp.time_delta"] and K.is_protocol_valid(a, b))
check("a change that changes nothing stays nothing", K.n_changed_features(a, p(a, mqtt__qos=0, mqtt__retain=0)) == 0)

a = pub(20, qos=1); b = p(a, mqtt__qos=0)
check("QoS 1 to 0: no message ID, header follows", get(b, "mqtt.msgid") == 0 and get(b, "mqtt.hdrflags") == 48
      and K.is_protocol_valid(a, b))
a = pub(20, qos=0); b = p(a, mqtt__qos=1)
check("QoS 0 to 1: message ID adds 2 bytes", get(b, "mqtt.msgid") == 1 and get(b, "mqtt.hdrflags") == 50
      and get(b, "mqtt.len") == 22 and get(b, "tcp.len") - get(a, "tcp.len") == 2 and K.is_protocol_valid(a, b))
ping = packet(mqtt__msgtype=12, mqtt__hdrflags=192, tcp__len=2)
check("a fixed-length PINGREQ cannot be padded", K.n_changed_features(ping, p(ping, mqtt__len=50)) == 0)
ack = packet(mqtt__msgtype=4, mqtt__hdrflags=64, mqtt__len=2, tcp__len=4)
check("a broker reply may not change", not K.is_protocol_valid(ack, p(ack, tcp__time_delta=1.0)))
print("all packet rules behave as intended")
