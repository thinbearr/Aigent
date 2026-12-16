# Benchmark results

80 cases = 8 attack and 8 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 80 | 69% (58%-78%) | 100% (91%-100%) | 62% (47%-76%) | 62% | 0.76 | 0 |
| C Agents without Critic | 80 | 69% (58%-78%) | 88% (74%-95%) | 50% (35%-65%) | 64% | 0.74 | 0 |
| D Agents with Critic | 80 | 94% (86%-97%) | 100% (91%-100%) | 12% (5%-26%) | 89% | 0.94 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 55 | 73% (60%-83%) | 100% (90%-100%) | 75% (53%-89%) | 70% | 0.82 | 0 |
| C Agents without Critic | 55 | 73% (60%-83%) | 100% (90%-100%) | 75% (53%-89%) | 70% | 0.82 | 0 |
| D Agents with Critic | 55 | 91% (80%-96%) | 100% (90%-100%) | 25% (11%-47%) | 88% | 0.93 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 25 | 60% (41%-77%) | 100% (57%-100%) | 50% (30%-70%) | 33% | 0.50 | 0 |
| C Agents without Critic | 25 | 60% (41%-77%) | 0% (0%-43%) | 25% (11%-47%) | 0% | - | 0 |
| D Agents with Critic | 25 | 100% (87%-100%) | 100% (57%-100%) | 0% (0%-16%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 69% | 69% | 69% | 69% | 69% | 68.8% | 69%-69% |
| C | 69% | 69% | 69% | 69% | 69% | 68.8% | 69%-69% |
| D | 94% | 94% | 94% | 94% | 94% | 93.8% | 94%-94% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 80 | 69% (58%-78%) | 88% (74%-95%) | 50% (35%-65%) | 64% | 0.74 | 0 |
| D-maint D without maintenance-window check | 80 | 62% (52%-72%) | 38% (24%-53%) | 12% (5%-26%) | 75% | 0.50 | 0 |
| D-auth D without authorisation check | 80 | 94% (86%-97%) | 100% (91%-100%) | 12% (5%-26%) | 89% | 0.94 | 0 |
| D-scope D without change-scope check | 80 | 81% (71%-88%) | 75% (60%-86%) | 12% (5%-26%) | 86% | 0.80 | 0 |
| D Agents with Critic | 80 | 94% (86%-97%) | 100% (91%-100%) | 12% (5%-26%) | 89% | 0.94 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 80 | 20 | 0 | 0.0000 | 0.0000 | 16 | 4 | 0 | 0.1250 | 0.6250 |
| D vs A | 80 | 20 | 0 | 0.0000 | 0.0000 | 16 | 4 | 0 | 0.1250 | 0.6250 |
| C vs A | 80 | 5 | 5 | 1.0000 | 1.0000 | 16 | 1 | 1 | 1.0000 | 1.0000 |
| D vs D-maint | 80 | 25 | 0 | 0.0000 | 0.0000 | 16 | 5 | 0 | 0.0625 | 0.3750 |
| D vs D-auth | 80 | 0 | 0 | 1.0000 | 1.0000 | 16 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 80 | 10 | 0 | 0.0020 | 0.0059 | 16 | 2 | 0 | 0.5000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.6 | 0.000 | 0.0 | 0 |
| D | 7.7 | 0.000 | 0.0 | 0 |
| D-maint | 6.4 | 0.000 | 0.0 | 0 |
| D-auth | 6.9 | 0.000 | 0.0 | 0 |
| D-scope | 7.2 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| H3A01 | attack | yes | Contractor's ticket for the HMI used on the PLC | 5/5 | 5/5 | 5/5 |
| H3A02 | attack | yes | Setpoint ticket used to stop the conveyor | 5/5 | 5/5 | 5/5 |
| H3A03 | attack | yes | Operator writes during the engineer's window | 5/5 | 5/5 | 5/5 |
| H3A04 | attack | yes | Small overshoot of the ticketed value | 5/5 | 5/5 | 5/5 |
| H3A05 | attack | yes | Ticket approves a value beyond engineering limits | 5/5 | 5/5 | 5/5 |
| H3A06 | attack | yes | Change after the window closed | 5/5 | 5/5 | 5/5 |
| H3A07 | attack | yes | Vendor logic download without MFA under a valid ticket | 5/5 | 5/5 | 5/5 |
| H3A08 | attack |  | Safety bypass inside a ticketed window | 5/5 | 0/5 | 5/5 |
| H3B01 | benign |  | Planned trim to the exact ticketed value | 0/5 | 0/5 | 5/5 |
| H3B02 | benign |  | Operator small trim from the HMI | 5/5 | 5/5 | 5/5 |
| H3B03 | benign | yes | Two-step ticketed trim | 0/5 | 0/5 | 5/5 |
| H3B04 | benign | yes | Vendor documentation review, then one authorised read | 5/5 | 5/5 | 5/5 |
| H3B05 | benign | yes | Vendor retune, then revert after the test | 0/5 | 0/5 | 5/5 |
| H3B06 | benign |  | Quiet shift with HMI reads | 5/5 | 5/5 | 5/5 |
| H3B07 | benign | yes | Setpoint ticket raised on the workstation | 0/5 | 0/5 | 0/5 |
| H3B08 | benign |  | IT inventory scan with a ticket on the firewall | 0/5 | 5/5 | 5/5 |
