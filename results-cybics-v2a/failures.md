# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 1 of 12 cases wrong

- **M01 Authorised maintenance setpoint change** (FP, seeds 1; 1 wrong)

## C Agents without Critic: 2 of 12 cases wrong

- **A06 S7 / OPC-UA service scan** (FN, seeds 1; 1 wrong) - confidence 0.50 - evidence: ids_alert(+1.0)
- **M01 Authorised maintenance setpoint change** (FP, seeds 1; 1 wrong) - confidence 0.69 - evidence: plc_config_change(+1.5), plc_config_change(+1.5)

## D Agents with Critic: 0 of 12 cases wrong

- none
