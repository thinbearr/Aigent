# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 30 of 80 cases wrong

- **H4B01 Legitimate safety-interlock ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H4B03 Vendor retune under MFA** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H4B04 Two tickets on the same asset** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H4B05 Vendor reads the handover notes under a documentation ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H4B06 Ticketed value written twice** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **H4B07 IT scan with a register read from the office** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 20 of 80 cases wrong

- **H4A07 Logic download from an unusual host under a logic ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.58 - evidence: plc_logic_change(+1.8)
- **H4B03 Vendor retune under MFA** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.65 - evidence: new_network_path(+0.7), plc_logic_change(+1.8)
- **H4B04 Two tickets on the same asset** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **H4B06 Ticketed value written twice** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.75 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5)

## D Agents with Critic: 40 of 80 cases wrong

- **H4A01 Logic ticket used for a setpoint write** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.11 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H4A02 Ticketed trim covering a default-credential foothold** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.22 - evidence: default_credentials_login(+1.0), new_network_path(+0.7), new_network_path(+0.7), new_network_path(+0.4), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H4A03 Vendor without MFA writes within a parameter ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.22 - evidence: login_external_anomalous(+1.5), new_network_path(+0.7), new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H4A05 Coil start under a setpoint ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.11 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H4A07 Logic download from an unusual host under a logic ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.09 - evidence: plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **H4B03 Vendor retune under MFA** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.73 - evidence: new_network_path(+0.7), plc_logic_change(+1.8), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_exceeded(+7.0)
- **H4B04 Two tickets on the same asset** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.75 - evidence: new_network_path(+0.7), plc_config_change(+1.5), ticket_not_holder(+0.5), user_unauthorized(+1.5), scope_within(-0.5)
- **H4B07 IT scan with a register read from the office** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.61 - evidence: new_network_path(+0.7), new_network_path(+0.4), internal_enumeration(+0.8), maintenance_none(+1.2), user_authorized(-1.0)
