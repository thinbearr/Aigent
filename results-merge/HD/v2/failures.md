# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 20 of 40 cases wrong

- **H3B01 Approved trim, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B02 Approved trim, medium change alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B03 Quiet shift, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B04 Ticketed inventory scan, scan alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 15 of 40 cases wrong

- **H3A03 Lone critical detector alert** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.40
- **H3B01 Approved trim, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **H3B02 Approved trim, medium change alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)

## D Agents with Critic: 8 of 40 cases wrong

- **H3A01 Write flood inside the ticketed window** (FN, seeds 3, 4, 5; 3 wrong) - confidence 0.57 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5), plc_config_change(+1.5), plc_config_change(+1.5), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0)
- **H3A03 Lone critical detector alert** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.40
