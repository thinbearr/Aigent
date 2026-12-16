# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 50 of 120 cases wrong

- **H5B01 Engineer's retune, then a genuine revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B02 Vendor retune a little past the target, within the ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B03 Two-step ticketed trim to the exact value** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B05 Safety-interlock ticket, key-switch bypass** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B06 Vendor reads the project file under a documentation ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B07 IT inventory scan with a ticket on the boundary firewall** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B09 Emergency ticket raised and approved just before** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B10 Vendor retune under MFA, then a revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B11 Engineer applies a ticketed trim from the HMI** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H5B12 Two engineers, two ticket types** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 25 of 120 cases wrong

- **H5B01 Engineer's retune, then a genuine revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.79 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8)
- **H5B02 Vendor retune a little past the target, within the ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.65 - evidence: new_network_path(+0.7), plc_logic_change(+1.8)
- **H5B03 Two-step ticketed trim to the exact value** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.75 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5)
- **H5B10 Vendor retune under MFA, then a revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.79 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8)
- **H5B12 Two engineers, two ticket types** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.65 - evidence: new_network_path(+0.7), plc_logic_change(+1.8)

## D Agents with Critic: 45 of 120 cases wrong

- **H5A02 Vendor under a logic ticket runs an unexpected script** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.20 - evidence: new_network_path(+0.7), suspicious_process(+1.5), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5A03 Default historian login beside a vendor's ticketed retune** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.24 - evidence: default_credentials_login(+1.0), new_network_path(+0.7), new_network_path(+0.7), new_network_path(+0.4), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5A04 Engineer's account from the internet without MFA** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.18 - evidence: login_external_anomalous(+1.5), new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5A05 Logic download from the office workstation** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.12 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5A06 Logic download from the historian** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.12 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5A08 Operator switches a coil from the workstation in the engineer's window** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.52 - evidence: new_network_path(+0.7), plc_config_change(+1.5), ticket_not_holder(+0.5), user_authorized(-1.0), scope_within(-0.5)
- **H5A11 Self-approved ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.11 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H5B01 Engineer's retune, then a genuine revert** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.85 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_exceeded(+7.0)
- **H5B10 Vendor retune under MFA, then a revert after the test** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.85 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_exceeded(+7.0)
