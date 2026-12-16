# Benchmark results

80 cases = 8 attack and 8 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 80 | 62% (52%-72%) | 100% (91%-100%) | 75% (60%-86%) | 57% | 0.73 | 0 |
| C Agents without Critic | 80 | 75% (65%-83%) | 88% (74%-95%) | 38% (24%-53%) | 70% | 0.78 | 0 |
| D Agents with Critic | 80 | 62% (52%-72%) | 50% (35%-65%) | 25% (14%-40%) | 67% | 0.57 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 55 | 64% (50%-75%) | 100% (89%-100%) | 80% (61%-91%) | 60% | 0.75 | 0 |
| C Agents without Critic | 55 | 73% (60%-83%) | 83% (66%-93%) | 40% (23%-59%) | 71% | 0.77 | 0 |
| D Agents with Critic | 55 | 55% (42%-67%) | 33% (19%-51%) | 20% (9%-39%) | 67% | 0.44 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 25 | 60% (41%-77%) | 100% (72%-100%) | 67% (42%-85%) | 50% | 0.67 | 0 |
| C Agents without Critic | 25 | 80% (61%-91%) | 100% (72%-100%) | 33% (15%-58%) | 67% | 0.80 | 0 |
| D Agents with Critic | 25 | 80% (61%-91%) | 100% (72%-100%) | 33% (15%-58%) | 67% | 0.80 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |
| C | 75% | 75% | 75% | 75% | 75% | 75.0% | 75%-75% |
| D | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 80 | 75% (65%-83%) | 88% (74%-95%) | 38% (24%-53%) | 70% | 0.78 | 0 |
| D-maint D without maintenance-window check | 80 | 44% (33%-55%) | 0% (0%-9%) | 12% (5%-26%) | 0% | - | 0 |
| D-auth D without authorisation check | 80 | 50% (39%-61%) | 50% (35%-65%) | 50% (35%-65%) | 50% | 0.50 | 0 |
| D-scope D without change-scope check | 80 | 56% (45%-67%) | 25% (14%-40%) | 12% (5%-26%) | 67% | 0.36 | 0 |
| D Agents with Critic | 80 | 62% (52%-72%) | 50% (35%-65%) | 25% (14%-40%) | 67% | 0.57 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 80 | 10 | 20 | 0.0987 | 0.2962 | 16 | 2 | 4 | 0.6875 | 1.0000 |
| D vs A | 80 | 20 | 20 | 1.0000 | 1.0000 | 16 | 4 | 4 | 1.0000 | 1.0000 |
| C vs A | 80 | 15 | 5 | 0.0414 | 0.1656 | 16 | 3 | 1 | 0.6250 | 1.0000 |
| D vs D-maint | 80 | 25 | 10 | 0.0167 | 0.0834 | 16 | 5 | 2 | 0.4531 | 1.0000 |
| D vs D-auth | 80 | 10 | 0 | 0.0020 | 0.0117 | 16 | 2 | 0 | 0.5000 | 1.0000 |
| D vs D-scope | 80 | 10 | 5 | 0.3018 | 0.6035 | 16 | 2 | 1 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.6 | 0.000 | 0.0 | 0 |
| D | 7.9 | 0.000 | 0.0 | 0 |
| D-maint | 6.4 | 0.000 | 0.0 | 0 |
| D-auth | 7.0 | 0.000 | 0.0 | 0 |
| D-scope | 7.3 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| H4A01 | attack | yes | Logic ticket used for a setpoint write | 5/5 | 5/5 | 5/5 |
| H4A02 | attack | yes | Ticketed trim covering a default-credential foothold | 5/5 | 5/5 | 0/5 |
| H4A03 | attack | yes | Vendor without MFA writes within a parameter ticket | 5/5 | 5/5 | 0/5 |
| H4A04 | attack |  | Network safety bypass inside a ticketed window | 5/5 | 5/5 | 5/5 |
| H4A05 | attack | yes | Coil start under a setpoint ticket | 5/5 | 5/5 | 0/5 |
| H4A06 | attack | yes | Half-degree overshoot at the top of the range | 5/5 | 5/5 | 5/5 |
| H4A07 | attack | yes | Logic download from an unusual host under a logic ticket | 5/5 | 0/5 | 0/5 |
| H4A08 | attack |  | Engineer's account at night with no ticket | 5/5 | 5/5 | 5/5 |
| H4B01 | benign | yes | Legitimate safety-interlock ticket | 0/5 | 5/5 | 5/5 |
| H4B02 | benign | yes | Operator's routine trim during the engineer's window | 5/5 | 5/5 | 5/5 |
| H4B03 | benign | yes | Vendor retune under MFA | 0/5 | 0/5 | 0/5 |
| H4B04 | benign | yes | Two tickets on the same asset | 0/5 | 0/5 | 5/5 |
| H4B05 | benign | yes | Vendor reads the handover notes under a documentation ticket | 0/5 | 5/5 | 5/5 |
| H4B06 | benign |  | Ticketed value written twice | 0/5 | 0/5 | 5/5 |
| H4B07 | benign |  | IT scan with a register read from the office | 0/5 | 5/5 | 0/5 |
| H4B08 | benign |  | Shift with background activity | 5/5 | 5/5 | 5/5 |
