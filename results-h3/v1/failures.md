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

## D Agents with Critic: 40 of 80 cases wrong

- **H3A01 Contractor's ticket for the HMI used on the PLC** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.50 - evidence: new_network_path(+0.7), plc_config_change(+2.1), maintenance_none(+1.2), user_authorized_ticket(-3.0)
- **H3A02 Setpoint ticket used to stop the conveyor** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.18 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H3A03 Operator writes during the engineer's window** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.52 - evidence: new_network_path(+0.7), plc_config_change(+1.5), ticket_not_holder(+0.5), user_authorized(-1.0), scope_within(-0.5)
- **H3A05 Ticket approves a value beyond engineering limits** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.13 - evidence: new_network_path(+0.7), plc_config_change(+2.1), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H3A07 Vendor logic download without MFA under a valid ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.25 - evidence: login_external_anomalous(+1.5), new_network_path(+0.7), new_network_path(+0.7), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H3A08 Safety bypass inside a ticketed window** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.57 - evidence: safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **H3B05 Vendor retune, then revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.85 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_exceeded(+7.0)
- **H3B07 Setpoint ticket raised on the workstation** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.64 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
