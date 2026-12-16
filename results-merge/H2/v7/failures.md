# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 30 of 80 cases wrong

- **H2B01 Emergency change, ticket raised just before** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H2B02 Vendor logic retune via the portal** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H2B03 Operator trims a little more than usual** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H2B05 Ticketed logic change, then revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H2B07 Vendor migration with credentials file** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H2B08 IT inventory with a register read** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 15 of 80 cases wrong

- **H2A08 Physical safety bypass without a ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: safety_bypass(+1.5)
- **H2B02 Vendor logic retune via the portal** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.65 - evidence: new_network_path(+0.7), plc_logic_change(+1.8)
- **H2B05 Ticketed logic change, then revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.79 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8)

## D Agents with Critic: 5 of 80 cases wrong

- **H2B08 IT inventory with a register read** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.61 - evidence: new_network_path(+0.7), new_network_path(+0.4), internal_enumeration(+0.8), maintenance_none(+1.2), user_authorized(-1.0)
