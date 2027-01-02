"""
ids2020_false_alarms.py - why does a detector trained on MQTTset raise so many false
alarms on the normal traffic of MQTT-IoT-IDS2020?

    python3 src/ids2020_false_alarms.py        # about half a minute

Trains the random forest of the cross-dataset check (legitimate against brute force, 12
shared fields) on MQTTset and counts its false alarms for each kind of normal packet in
normal.csv (distinct TCP rows). Explanation only: nothing here was used to choose a
setting. Writes results/ids2020/tables/false_alarms_by_packet.csv.
"""
import pandas as pd

import config
import ids2020_baseline as b
from data_loader import encode, load_raw
from models import fit_model
from utils import Logger, save_table

log = Logger("ids2020_false_alarms")
TYPES = {0: "TCP packet without MQTT content", 1: "CONNECT", 2: "CONNACK", 3: "PUBLISH", 14: "DISCONNECT"}


def kind(r):
    if r.syn:
        return "connection opening (SYN)"
    if r.fin or r.reset:
        return "connection closing (FIN or RST)"
    return TYPES[int(r.mqtt_type)]


def main():
    X, y, _ = encode(load_raw(config.FULL_CSV))
    keep = y.isin(["legitimate", "bruteforce"]).to_numpy()
    Xtr, ytr, _, _ = b.distinct(b.shared_mqttset(X[keep]), (y[keep] == "bruteforce").astype(int).to_numpy())
    d, _ = b.read_file("normal")
    d = d[d["tcp_flag_ack"] >= 0].drop_duplicates(["time_gap"] + b.NUM)
    Z = pd.DataFrame(b.shared_ids(d), columns=b.SHARED)
    Z["false_alarm"] = fit_model("RandomForest", Xtr, ytr).predict(Z.to_numpy())
    Z["packet"] = [kind(r) for r in Z.itertuples()]
    L = pd.DataFrame(Xtr, columns=b.SHARED)[ytr == 0]
    L["packet"] = [kind(r) if int(r.mqtt_type) in TYPES else "PINGREQ or PINGRESP" for r in L.itertuples()]
    out = pd.concat([L.groupby("packet").size().rename("mqttset_training_rows"),
                     Z.groupby("packet").size().rename("ids2020_rows"),
                     (100 * Z.groupby("packet")["false_alarm"].mean()).round(1).rename("false_alarms_pct")], axis=1)
    out = out.astype({"mqttset_training_rows": "Int64", "ids2020_rows": "Int64"}).reset_index()
    save_table(out, "false_alarms_by_packet", log, subdir=b.SUB)
    log(out.to_string(index=False))
    log(f"  all normal packets: {100 * Z['false_alarm'].mean():.1f}% false alarms")
    for n, t in (("MQTTset", L), ("MQTT-IoT-IDS2020", Z)):
        log(f"  {n}: median wait before a PUBLISH {t.loc[t['packet'] == 'PUBLISH', 'time_gap'].median():.6f} s")
    log.save()


if __name__ == "__main__":
    main()
