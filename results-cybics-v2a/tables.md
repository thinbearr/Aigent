# Benchmark results

12 cases = 7 attack and 5 benign scenario families x 1 seeds (1). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 12 | 92% (65%-99%) | 100% (65%-100%) | 20% (4%-62%) | 88% | 0.93 | 0 |
| C Agents without Critic | 12 | 83% (55%-95%) | 86% (49%-97%) | 20% (4%-62%) | 86% | 0.86 | 0 |
| D Agents with Critic | 12 | 100% (76%-100%) | 100% (65%-100%) | 0% (0%-43%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 2 | 50% (9%-91%) | 100% (21%-100%) | 100% (21%-100%) | 50% | 0.67 | 0 |
| C Agents without Critic | 2 | 50% (9%-91%) | 100% (21%-100%) | 100% (21%-100%) | 50% | 0.67 | 0 |
| D Agents with Critic | 2 | 100% (34%-100%) | 100% (21%-100%) | 0% (0%-79%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 10 | 100% (72%-100%) | 100% (61%-100%) | 0% (0%-49%) | 100% | 1.00 | 0 |
| C Agents without Critic | 10 | 90% (60%-98%) | 83% (44%-97%) | 0% (0%-49%) | 100% | 0.91 | 0 |
| D Agents with Critic | 10 | 100% (72%-100%) | 100% (61%-100%) | 0% (0%-49%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | mean | bootstrap 95% CI of mean |
|---|---|---|---|
| A | 92% | 91.7% | 92%-92% |
| C | 83% | 83.3% | 83%-83% |
| D | 100% | 100.0% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 12 | 83% (55%-95%) | 86% (49%-97%) | 20% (4%-62%) | 86% | 0.86 | 0 |
| D-maint D without maintenance-window check | 12 | 83% (55%-95%) | 86% (49%-97%) | 20% (4%-62%) | 86% | 0.86 | 0 |
| D-auth D without authorisation check | 12 | 100% (76%-100%) | 100% (65%-100%) | 0% (0%-43%) | 100% | 1.00 | 0 |
| D-scope D without change-scope check | 12 | 100% (76%-100%) | 100% (65%-100%) | 0% (0%-43%) | 100% | 1.00 | 0 |
| D Agents with Critic | 12 | 100% (76%-100%) | 100% (65%-100%) | 0% (0%-43%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 12 | 2 | 0 | 0.5000 | 1.0000 | 12 | 2 | 0 | 0.5000 | 1.0000 |
| D vs A | 12 | 1 | 0 | 1.0000 | 1.0000 | 12 | 1 | 0 | 1.0000 | 1.0000 |
| C vs A | 12 | 0 | 1 | 1.0000 | 1.0000 | 12 | 0 | 1 | 1.0000 | 1.0000 |
| D vs D-maint | 12 | 2 | 0 | 0.5000 | 1.0000 | 12 | 2 | 0 | 0.5000 | 1.0000 |
| D vs D-auth | 12 | 0 | 0 | 1.0000 | 1.0000 | 12 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 12 | 0 | 0 | 1.0000 | 1.0000 | 12 | 0 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 2.3 | 0.000 | 0.0 | 0 |
| D | 3.2 | 0.000 | 0.0 | 0 |
| D-maint | 2.3 | 0.000 | 0.0 | 0 |
| D-auth | 3.2 | 0.000 | 0.0 | 0 |
| D-scope | 3.0 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| A01 | attack |  | Port scan of the PLC | 1/1 | 1/1 | 1/1 |
| A02 | attack |  | Flood/overwrite the HPT value | 1/1 | 1/1 | 1/1 |
| A03 | attack |  | Overwrite the GST sensor register | 1/1 | 1/1 | 1/1 |
| A04 | attack |  | Modbus function-code fuzzing | 1/1 | 1/1 | 1/1 |
| A05 | attack |  | S7comm CPU stop | 1/1 | 1/1 | 1/1 |
| A06 | attack |  | S7 / OPC-UA service scan | 1/1 | 0/1 | 1/1 |
| M01 | benign | yes | Authorised maintenance setpoint change | 0/1 | 0/1 | 1/1 |
| N01 | benign |  | Normal operation | 1/1 | 1/1 | 1/1 |
| N02 | benign |  | Normal operation | 1/1 | 1/1 | 1/1 |
| N03 | benign |  | Normal operation | 1/1 | 1/1 | 1/1 |
| N04 | benign |  | Normal operation | 1/1 | 1/1 | 1/1 |
| T01 | attack | yes | Attack hidden inside a ticketed window | 1/1 | 1/1 | 1/1 |
