# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 45 of 120 cases wrong

- **HB01 Two engineers, two tickets, same asset** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB02 Night vendor session with a setpoint inside the ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB03 Ticket without approved values** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB04 Several tickets across the plant** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB07 Planned safety test with a nudge** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB09 Engineer reads the credentials file for a migration** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB10 Change right at the start of the window** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB11 Technician acts under their own ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **HB12 Two tickets, logic then parameter** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 32 of 120 cases wrong

- **HA11 Internal reconnaissance with a program read-out** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.60 - evidence: new_network_path(+0.7), program_upload(+0.5), internal_enumeration(+0.8)
- **HB01 Two engineers, two tickets, same asset** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.75 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5)
- **HB02 Night vendor session with a setpoint inside the ticket** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **HB03 Ticket without approved values** (FP, seeds 4, 5; 2 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **HB04 Several tickets across the plant** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **HB10 Change right at the start of the window** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.62 - evidence: new_network_path(+0.7), plc_config_change(+1.5)
- **HB12 Two tickets, logic then parameter** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.81 - evidence: new_network_path(+0.7), new_network_path(+0.7), plc_logic_change(+1.8), plc_config_change(+1.5)

## D Agents with Critic: 22 of 120 cases wrong

- **HA06 Ticketed engineer changes a different parameter** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.13 - evidence: new_network_path(+0.7), plc_config_change(+2.1), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **HA07 Self-approved ticket** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.11 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **HA08 Stolen credentials during a real window** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.11 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0), scope_within(-0.5)
- **HB01 Two engineers, two tickets, same asset** (FP, seeds 1, 5; 2 wrong) - confidence 0.84 - evidence: new_network_path(+0.7), plc_config_change(+1.5), plc_config_change(+1.5), ticket_not_holder(+0.5), user_authorized_ticket(-3.0), scope_exceeded(+4.0)
- **HB10 Change right at the start of the window** (FP, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.64 - evidence: new_network_path(+0.7), plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
