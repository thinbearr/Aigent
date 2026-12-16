# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 20 of 40 cases wrong

- **H3B01 Approved trim, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B02 Approved trim, medium change alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B03 Quiet shift, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B04 Ticketed inventory scan, scan alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 15 of 40 cases wrong

- **H3A03 Lone critical detector alert** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.60 - evidence: ids_alert(+2.0)
- **H3B01 Approved trim, informational alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.66 - evidence: new_network_path(+0.7), plc_config_change(+1.5), ids_alert(+0.5)
- **H3B02 Approved trim, medium change alert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.71 - evidence: new_network_path(+0.7), plc_config_change(+1.5), ids_alert(+1.0)

## D Agents with Critic: 0 of 40 cases wrong

- none
