"""
test_dense_attack.py — the dense attack must try everything the main attack tries.

    python3 src/test_dense_attack.py

For typical and edge-case packets: every version that phase2_attacks.py can make
with the main constraint set must also be in independent_checks.variants_of().
"""
import numpy as np

import constraints as K
import independent_checks as IC
from phase2_attacks import candidate_changes, valid_candidates


def packet(mtype, gap, length, kalive=0, cls="dos"):
    x = np.zeros(len(K.FEATURES))
    for f, v in (("mqtt.msgtype", mtype), ("tcp.time_delta", gap), ("mqtt.len", length),
                 ("mqtt.kalive", kalive), ("tcp.len", length + 1 + K.length_bytes(length)),
                 ("mqtt.hdrflags", 16 * mtype)):
        x[K.IDX[f]] = v
    return x, cls


grid = candidate_changes("report", np.random.default_rng(0), 120)
for x, cls in (packet(3, 0.0, 12), packet(3, 0.000137, 126), packet(3, 0.9999, 600), packet(3, 59.99, 20),
               packet(1, 0.0021, 30, 60, "bruteforce"), packet(1, 0.5, 30, 60, "slowite"),
               packet(8, 0.02, 25), packet(12, 0.02, 0), packet(14, 0.0, 0)):
    main = {tuple(np.round(v, 6)) for v in valid_candidates(x, grid, 10_000, cls)}
    V, extra = IC.variants_of(x, cls)
    dense = {tuple(np.round(v, 6)) for v in V}
    assert main <= dense, f"{len(main - dense)} versions of the main attack are missing"
    assert all(K.is_protocol_valid(x, v, cls) for v in V), "the dense attack made an invalid packet"
    assert V[:, IC.T].max() > 60 - 1e-6, "a gap of 60 seconds is never tried"
    print(f"ok    type {int(x[IC.MT]):2d}, gap {x[IC.T]}: all {len(main)} versions covered by {len(V):,}")
print("the dense attack covers the main attack")
