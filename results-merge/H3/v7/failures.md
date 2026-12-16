# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 25 of 80 cases wrong

- **H3B01 Planned trim to the exact ticketed value** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B03 Two-step ticketed trim** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B05 Vendor retune, then revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B07 Setpoint ticket raised on the workstation** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H3B08 IT inventory scan with a ticket on the firewall** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 25 of 80 cases wrong

- **H3A08 Safety bypass inside a ticketed window** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: safety_bypass(+1.5)
- **H3B01 Planned trim to the exact ticketed value** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **H3B03 Two-step ticketed trim** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.75 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5)
- **H3B05 Vendor retune, then revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.79 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8)
- **H3B07 Setpoint ticket raised on the workstation** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)

## D Agents with Critic: 5 of 80 cases wrong

- **H3B07 Setpoint ticket raised on the workstation** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.72 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0), role_is_not_a_ticket(+1.0)
