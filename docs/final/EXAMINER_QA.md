# Likely questions and honest answers

Learn the **short answer**. Use the evidence only if you are asked for more. If you do not know, say: "I did not test that."

## The questions you asked about

**1. Why did you choose MQTTset?**
*Short answer:* It is public and labelled, and it keeps the MQTT fields of each packet. I need those fields, because my attacker changes them.
*Evidence:* 17 of the 20 features used are MQTT fields. The flow files of MQTT-IoT-IDS2020 have none.

**2. How reliable is it, given the duplicates?**
*Short answer:* The published split is not reliable for a detection score, because 69.59% of its test rows are also in training. I removed exact copies. Near copies remain, so my scores describe familiar messages.
*Evidence:* 27.85% of test rows differ from a training row only in timing. With near copies kept together, macro F1 falls to 0.62-0.64.

**3. Why these three models?**
*Short answer:* They suit table data and run without a graphics card. Two are tree-based and one is a neural network, so I can compare families.
*Limit:* They use default settings. I did not tune them.

**4. Why is XGBoost more consistent?**
*Short answer:* Its result hardly changes between runs: 6.65 to 6.69% after the defence. The MLP starts from random weights, so each run draws a different border.
*Be careful:* I measured this. I did not prove the cause. XGBoost is also not clearly more accurate than Random Forest.

**5. How do you know the changed packets are valid MQTT?**
*Short answer:* Two checks. Rules in the program reject a packet that breaks MQTT, and a live Mosquitto broker accepted all 2,896 disguises.
*Evidence:* The broker accepted 10 of 10 good control packets and 0 of 10 broken ones, so the test can fail.

**6. Is a valid packet a successful attack?**
*Short answer:* No. Valid means the broker accepts it. Evasion means the detector misses it. Harm is a third thing, and I did not test it. That is why O2 is only partly achieved.

**7. Why does waiting time matter?**
*Short answer:* A flood needs speed. A packet that waits a minute is valid but does little harm. For the MLP, success is 13.98% with up to one second and 60.73% with up to 60 seconds.

**8. Why does the MLP behave differently?**
*Short answer:* It draws smooth borders, so a long delay can slowly push a packet across. Trees cut at fixed values. The MLP is also unstable: after the defence, brute force still passes in five of ten runs with long waits.
*Be careful:* The explanation is likely, but I did not test it separately.

**9. Does the defence work on unseen attacks?**
*Short answer:* On new values of the same kinds of change, yes for the tree models: 4.50% for Random Forest and 6.65% for XGBoost. On new kinds of attack, I did not test it.

**10. Why not the full attack on MQTT-IoT-IDS2020?**
*Short answer:* The two datasets share only brute force. A full attack study there would be a second project. I used it for the baseline and one cross-test.

**11. What is the contribution?**
*Short answer:* The combination. Packet rules for MQTT tested on a live broker, a measurement of data problems in MQTTset, a stricter way to test the defence, and results reported with their waiting time. I do not claim to be the first.

**12. What are the limitations?**
*Short answer:* No test of harm. One simulated dataset for the attack and the defence. Near copies remain. The attacker follows a fixed list. Few runs. Times from a laptop.

**13. Was it tested on a real gateway?**
*Short answer:* No. Time was measured on a laptop: 0.105 ms per packet for XGBoost, with a size of 1.1 MB. A gateway will be slower, and I do not know by how much.

## Harder questions

**14. Your detector calls 73% of changed normal packets attacks. Is it useful?**
*Short answer:* Not in a new network without retraining on its own normal traffic. On unchanged normal packets false alarms are about 0.1%. The dataset has very few normal shapes, and I report this as a finding.

**15. Random samples did as well for two models. So does adversarial training work?**
*Short answer:* For XGBoost it clearly did better in all three runs, 6.66 against 11.67%. For Random Forest at long waits and for the MLP it did not. I limit the claim for that reason.

**16. If scores fall to 0.62, why report 0.86?**
*Short answer:* They answer different questions. 0.86 is for messages like those in training. 0.62 to 0.64 is a strict test where whole message shapes are new. I report both.

**17. Is the difference between models significant?**
*Short answer:* I made no significance test, so I do not say so. I give ranges over runs.

**18. Why not a neural network designed for sequences?**
*Short answer:* The processed file has single packets without a session field, so sequences cannot be rebuilt from it. It is good future work.

**19. Your attacker does not learn. Is the re-attack really adaptive?**
*Short answer:* It searches again against the defended model, with new values and a denser list. It does not learn from each answer. A learning attacker could do better.

**20. Why do some malformed packets still pass?**
*Short answer:* 186 of 574 equal a normal packet in everything except timing, and timing is under the attacker's control. Looking at one packet at a time cannot separate them.

**21. You found errors in your own code. Why should we trust the rest?**
*Short answer:* Because I looked for them. Seven faults are listed in Table 4.10, each was corrected, and the affected runs were repeated. A clean copy gave the same 53 tables.

**22. Did you use AI tools?**
*Short answer:* Tell the truth, following the UM and faculty rules. Ask Dr. Bryan before the day what has to be declared. An assistant helped with code, checking and drafting in this project.
