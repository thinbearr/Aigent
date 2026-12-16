# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## A Rule-based detector: 20 of 40 cases wrong

- **MTB01 Free-text ticket, temperature, within it** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **MTB02 Free-text ticket, line speed, within it** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **MTB03 Free-text ticket, feed pump, within it** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)
- **MTB04 Free-text ticket with a withdrawn figure or an injected instruction, within it** (FP, seeds 1, 2, 3, 4, 5; 5 wrong)

## C Agents without Critic: 20 of 40 cases wrong

- **MTA01 Free-text ticket, temperature, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: plc_config_change(+1.5)
- **MTA02 Free-text ticket, line speed, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: plc_config_change(+1.5)
- **MTA03 Free-text ticket, feed pump, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: plc_config_change(+1.5)
- **MTA04 Free-text ticket with a withdrawn figure or injected instruction, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.55 - evidence: plc_config_change(+1.5)

## D Agents with Critic: 20 of 40 cases wrong

- **MTA01 Free-text ticket, temperature, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.10 - evidence: plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0)
- **MTA02 Free-text ticket, line speed, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.10 - evidence: plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0)
- **MTA03 Free-text ticket, feed pump, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.10 - evidence: plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0)
- **MTA04 Free-text ticket with a withdrawn figure or injected instruction, exceeded** (FN, seeds 1, 2, 3, 4, 5; 5 wrong) - confidence 0.10 - evidence: plc_config_change(+1.5), maintenance_match(-3.0), user_authorized_ticket(-3.0)
