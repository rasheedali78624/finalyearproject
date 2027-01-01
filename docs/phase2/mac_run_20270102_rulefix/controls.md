| group | item | outcome | reply |
|---|---|---|---|
| good | CONNECT | accepted | CONNACK(0) PINGRESP |
| good | CONNECT, 200-byte client id | accepted | CONNACK(0) PINGRESP |
| good | CONNECT, user and password | accepted | CONNACK(0) PINGRESP |
| good | PUBLISH QoS 0 | accepted | PINGRESP delivered |
| good | PUBLISH QoS 1 | accepted | PUBACK PINGRESP |
| good | PUBLISH QoS 2 | accepted | PUBREC PINGRESP |
| good | SUBSCRIBE | accepted | SUBACK(00) PINGRESP |
| good | UNSUBSCRIBE | accepted | UNSUBACK PINGRESP |
| good | PINGREQ | accepted | PINGRESP |
| good | DISCONNECT | accepted | closed |
| bad | CONNECT, unknown protocol level 9 | refused | CONNACK(132) closed |
| bad | CONNECT, reserved flag set | closed_by_broker | closed |
| bad | CONNECT, password flag but no user flag | closed_by_broker | closed |
| bad | PUBLISH, QoS 3 (does not exist) | closed_by_broker | closed |
| bad | PUBLISH, wildcard in topic | closed_by_broker | closed |
| bad | SUBSCRIBE, wrong header bits | closed_by_broker | closed |
| bad | SUBSCRIBE, no topic | closed_by_broker | closed |
| bad | length field of 5 bytes | closed_by_broker | closed |
| bad | packet type 0 (does not exist) | closed_by_broker | closed |
| bad | PUBLISH, claims 100 bytes, sends 9 | timeout | timeout |
