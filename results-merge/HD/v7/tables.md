# Benchmark results

40 cases = 4 attack and 4 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 40 | 50% (35%-65%) | 100% (84%-100%) | 100% (84%-100%) | 50% | 0.67 | 0 |
| C Agents without Critic | 40 | 62% (47%-76%) | 75% (53%-89%) | 50% (30%-70%) | 60% | 0.67 | 0 |
| D Agents with Critic | 40 | 100% (91%-100%) | 100% (84%-100%) | 0% (0%-16%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 25 | 40% (23%-59%) | 100% (72%-100%) | 100% (80%-100%) | 40% | 0.57 | 0 |
| C Agents without Critic | 25 | 60% (41%-77%) | 100% (72%-100%) | 67% (42%-85%) | 50% | 0.67 | 0 |
| D Agents with Critic | 25 | 100% (87%-100%) | 100% (72%-100%) | 0% (0%-20%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 15 | 67% (42%-85%) | 100% (72%-100%) | 100% (57%-100%) | 67% | 0.80 | 0 |
| C Agents without Critic | 15 | 67% (42%-85%) | 50% (24%-76%) | 0% (0%-43%) | 100% | 0.67 | 0 |
| D Agents with Critic | 15 | 100% (80%-100%) | 100% (72%-100%) | 0% (0%-43%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 50% | 50% | 50% | 50% | 50% | 50.0% | 50%-50% |
| C | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |
| D | 100% | 100% | 100% | 100% | 100% | 100.0% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 40 | 62% (47%-76%) | 75% (53%-89%) | 50% (30%-70%) | 60% | 0.67 | 0 |
| D-maint D without maintenance-window check | 40 | 88% (74%-95%) | 75% (53%-89%) | 0% (0%-16%) | 100% | 0.86 | 0 |
| D-auth D without authorisation check | 40 | 88% (74%-95%) | 100% (84%-100%) | 25% (11%-47%) | 80% | 0.89 | 0 |
| D-scope D without change-scope check | 40 | 100% (91%-100%) | 100% (84%-100%) | 0% (0%-16%) | 100% | 1.00 | 0 |
| D Agents with Critic | 40 | 100% (91%-100%) | 100% (84%-100%) | 0% (0%-16%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 40 | 15 | 0 | 0.0001 | 0.0003 | 8 | 3 | 0 | 0.2500 | 1.0000 |
| D vs A | 40 | 20 | 0 | 0.0000 | 0.0000 | 8 | 4 | 0 | 0.1250 | 0.7500 |
| C vs A | 40 | 10 | 5 | 0.3018 | 0.6035 | 8 | 2 | 1 | 1.0000 | 1.0000 |
| D vs D-maint | 40 | 5 | 0 | 0.0625 | 0.2500 | 8 | 1 | 0 | 1.0000 | 1.0000 |
| D vs D-auth | 40 | 5 | 0 | 0.0625 | 0.2500 | 8 | 1 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 40 | 0 | 0 | 1.0000 | 1.0000 | 8 | 0 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 6.0 | 0.000 | 0.0 | 0 |
| D | 8.5 | 0.000 | 0.0 | 0 |
| D-maint | 7.0 | 0.000 | 0.0 | 0 |
| D-auth | 7.5 | 0.000 | 0.0 | 0 |
| D-scope | 8.0 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| H3A01 | attack | yes | Write flood inside the ticketed window | 5/5 | 5/5 | 5/5 |
| H3A02 | attack | yes | Borrowed ticket, detector fires | 5/5 | 5/5 | 5/5 |
| H3A03 | attack |  | Lone critical detector alert | 5/5 | 0/5 | 5/5 |
| H3A04 | attack |  | Scan then detector-only write alert | 5/5 | 5/5 | 5/5 |
| H3B01 | benign | yes | Approved trim, informational alert | 0/5 | 0/5 | 5/5 |
| H3B02 | benign | yes | Approved trim, medium change alert | 0/5 | 0/5 | 5/5 |
| H3B03 | benign |  | Quiet shift, informational alert | 0/5 | 5/5 | 5/5 |
| H3B04 | benign | yes | Ticketed inventory scan, scan alert | 0/5 | 5/5 | 5/5 |
