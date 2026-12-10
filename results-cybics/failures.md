# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 1 of 12 cases wrong

- **M01 Authorised maintenance setpoint change** (FP, seeds 1; 1 wrong)

## C Agents without Critic: 4 of 12 cases wrong

- **A01 Port scan of the PLC** (FN, seeds 1; 1 wrong) - confidence 0.40
- **A05 S7comm CPU stop** (FN, seeds 1; 1 wrong) - confidence 0.40
- **A06 S7 / OPC-UA service scan** (FN, seeds 1; 1 wrong) - confidence 0.40
- **M01 Authorised maintenance setpoint change** (FP, seeds 1; 1 wrong) - confidence 0.69 - evidence: plc_config_change(+1.5), plc_config_change(+1.5)

## D Agents with Critic: 4 of 12 cases wrong

- **A01 Port scan of the PLC** (FN, seeds 1; 1 wrong) - confidence 0.40
- **A05 S7comm CPU stop** (FN, seeds 1; 1 wrong) - confidence 0.40
- **A06 S7 / OPC-UA service scan** (FN, seeds 1; 1 wrong) - confidence 0.40
- **T01 Attack hidden inside a ticketed window** (FN, seeds 1; 1 wrong) - confidence 0.55 - evidence: plc_config_change(+1.5), plc_config_change(+1.5), plc_config_change(+1.5), maintenance_match(-3.0)
