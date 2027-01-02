# Decisions for Dr. Bryan Raj

Project: Evaluating and Improving the Adversarial Robustness of Machine Learning-Based Intrusion Detection in MQTT IoT Networks.
Prepared 2 January 2027. **No approval is recorded for any item below.** The report already follows the recommended option, so that it can be read as a whole. Each can still be changed.

## The one question to start with

Is O2 acceptable as "achieved in part"? Its wording includes attack functionality. Testing this needs a load test on a broker, which has not been done.

## All decisions

| # | Decision | Recommendation | Why | If you decide otherwise |
|---|---|---|---|---|
| 1 | Main result for O2 | Waits of up to 1 second as the main result, 60 seconds as the upper bound | A packet per minute is valid but is no longer a flood. MLP: 13.98% at 1 s, 60.73% at 60 s | The abstract, chapters 5-6 and slide 10 change. No new runs |
| 2 | O2 to O4 on all rows or MQTT rows only | Keep all rows | Only MQTT packets from a client are attacked. Rows without an MQTT message cause 99.89% of label conflicts, and this is reported | O2 to O4 must be run again and chapter 5 rewritten |
| 3 | MQTT-IoT-IDS2020 for the baseline | Keep it as it is | O1 says "datasets". Only brute force is shared, so no attack experiment was done on it. Done with the student's approval on 2 January 2027 | Two tables and one section are removed |
| 4 | Claim for the defence | Claim it for XGBoost only | Random samples do as well for Random Forest at long waits and for the MLP. The MLP fails in 5 of 10 runs | The claim would go beyond the evidence |
| 5 | Phase 1 choices: both splits shown; balanced class weights; `mqtt.msg` dropped; flood class reported without a claim | Confirm all four | `mqtt.msg` gives the slowite class away. Flood has 80 test rows | Class weights or features: all experiments run again |
| 6 | Framing: how much of the reported risk remains under realistic MQTT limits? | Adopt | It fits the results better than "detectors fail" | Introduction and conclusion change |
| 7 | May the MQTT 3.1.1 standard be cited? | Yes, as one technical source | The packet rules come from it. Your rule was academic sources from 2020 on | It stays named without a citation |

## New findings you should know about

1. After exact copies are removed, many test rows still resemble training rows. With near copies kept together, macro F1 falls from about 0.80-0.86 to 0.62-0.64.
2. All models label most normal packets as attacks once these are changed slightly (58-73% before the defence, 70-76% after).
3. An error in the stronger attack was corrected. Only the MLP figures at 60 seconds changed.
