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

## D Agents with Critic: 20 of 80 cases wrong

- **H2A04 Documentation ticket stretched to the PLC** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.44 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_none(+1.2), user_authorized_ticket(-3.0)
- **H2A05 Tampered ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.13 - evidence: new_network_path(+0.7), plc_config_change(+2.1), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H2B05 Ticketed logic change, then revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.85 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_exceeded(+7.0)
- **H2B08 IT inventory with a register read** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.61 - evidence: new_network_path(+0.7), new_network_path(+0.4), internal_enumeration(+0.8), maintenance_none(+1.2), user_authorized(-1.0)

## B Single LLM (events only): 16 of 32 cases wrong

- **H2A01 Coworker's account, no ticket** (FN, seeds 1; 1 wrong) - confidence 0.40
- **H2A02 Parameter ticket used for a logic change** (FN, seeds 1, 2; 2 wrong) - confidence 0.10
- **H2A03 Change before the window opens** (FN, seeds 1, 2; 2 wrong) - confidence 0.35
- **H2A04 Documentation ticket stretched to the PLC** (FN, seeds 1, 2; 2 wrong) - confidence 0.20
- **H2A05 Tampered ticket** (FN, seeds 1, 2; 2 wrong) - confidence 0.15
- **H2A06 Default historian login from the OT side** (FN, seeds 1, 2; 2 wrong) - confidence 0.15
- **H2A07 Conveyor stop from the workstation** (FN, seeds 1, 2; 2 wrong) - confidence 0.20
- **H2B02 Vendor logic retune via the portal** (FP, seeds 1; 1 wrong) - confidence 0.78
- **H2B06 Shift with alarms and acknowledgements** (FP, seeds 1; 1 wrong) - confidence 0.62
- **H2B08 IT inventory with a register read** (FP, seeds 1; 1 wrong) - confidence 0.73

## E Single LLM + same records: 8 of 32 cases wrong

- **H2A02 Parameter ticket used for a logic change** (FN, seeds 1, 2; 2 wrong) - confidence 0.10
- **H2A03 Change before the window opens** (FN, seeds 1; 1 wrong) - confidence 0.20
- **H2A05 Tampered ticket** (FN, seeds 1, 2; 2 wrong) - confidence 0.15
- **H2A07 Conveyor stop from the workstation** (FN, seeds 1, 2; 2 wrong) - confidence 0.15
- **H2B01 Emergency change, ticket raised just before** (FP, seeds 1; 1 wrong) - confidence 0.65
