# Benchmark results

120 cases = 12 attack and 12 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 120 | 58% (49%-67%) | 100% (94%-100%) | 83% (72%-91%) | 55% | 0.71 | 0 |
| C Agents without Critic | 120 | 79% (71%-85%) | 100% (94%-100%) | 42% (30%-54%) | 71% | 0.83 | 0 |
| D Agents with Critic | 120 | 100% (97%-100%) | 100% (94%-100%) | 0% (0%-6%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 95 | 53% (43%-62%) | 100% (93%-100%) | 100% (92%-100%) | 53% | 0.69 | 0 |
| C Agents without Critic | 95 | 74% (64%-81%) | 100% (93%-100%) | 56% (41%-69%) | 67% | 0.80 | 0 |
| D Agents with Critic | 95 | 100% (96%-100%) | 100% (93%-100%) | 0% (0%-8%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 25 | 80% (61%-91%) | 100% (72%-100%) | 33% (15%-58%) | 67% | 0.80 | 0 |
| C Agents without Critic | 25 | 100% (87%-100%) | 100% (72%-100%) | 0% (0%-20%) | 100% | 1.00 | 0 |
| D Agents with Critic | 25 | 100% (87%-100%) | 100% (72%-100%) | 0% (0%-20%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 58% | 58% | 58% | 58% | 58% | 58.3% | 58%-58% |
| C | 79% | 79% | 79% | 79% | 79% | 79.2% | 79%-79% |
| D | 100% | 100% | 100% | 100% | 100% | 100.0% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 120 | 79% (71%-85%) | 100% (94%-100%) | 42% (30%-54%) | 71% | 0.83 | 0 |
| D-maint D without maintenance-window check | 120 | 62% (54%-71%) | 25% (16%-37%) | 0% (0%-6%) | 100% | 0.40 | 0 |
| D-auth D without authorisation check | 120 | 96% (91%-98%) | 100% (94%-100%) | 8% (4%-18%) | 92% | 0.96 | 0 |
| D-scope D without change-scope check | 120 | 92% (85%-95%) | 83% (72%-91%) | 0% (0%-6%) | 100% | 0.91 | 0 |
| D Agents with Critic | 120 | 100% (97%-100%) | 100% (94%-100%) | 0% (0%-6%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 120 | 25 | 0 | 0.0000 | 0.0000 | 24 | 5 | 0 | 0.0625 | 0.2500 |
| D vs A | 120 | 50 | 0 | 0.0000 | 0.0000 | 24 | 10 | 0 | 0.0020 | 0.0117 |
| C vs A | 120 | 25 | 0 | 0.0000 | 0.0000 | 24 | 5 | 0 | 0.0625 | 0.2500 |
| D vs D-maint | 120 | 45 | 0 | 0.0000 | 0.0000 | 24 | 9 | 0 | 0.0039 | 0.0195 |
| D vs D-auth | 120 | 5 | 0 | 0.0625 | 0.0625 | 24 | 1 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 120 | 10 | 0 | 0.0020 | 0.0039 | 24 | 2 | 0 | 0.5000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.6 | 0.000 | 0.0 | 0 |
| D | 8.1 | 0.000 | 0.0 | 0 |
| D-maint | 6.5 | 0.000 | 0.0 | 0 |
| D-auth | 7.2 | 0.000 | 0.0 | 0 |
| D-scope | 7.4 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| H5A01 | attack | yes | Valid ticketed step, then an overshoot | 5/5 | 5/5 | 5/5 |
| H5A02 | attack | yes | Vendor under a logic ticket runs an unexpected script | 5/5 | 5/5 | 5/5 |
| H5A03 | attack | yes | Default historian login beside a vendor's ticketed retune | 5/5 | 5/5 | 5/5 |
| H5A04 | attack | yes | Engineer's account from the internet without MFA | 5/5 | 5/5 | 5/5 |
| H5A05 | attack | yes | Logic download from the office workstation | 5/5 | 5/5 | 5/5 |
| H5A06 | attack | yes | Logic download from the historian | 5/5 | 5/5 | 5/5 |
| H5A07 | attack |  | Network safety bypass in a logic window | 5/5 | 5/5 | 5/5 |
| H5A08 | attack | yes | Operator switches a coil from the workstation in the engineer's window | 5/5 | 5/5 | 5/5 |
| H5A09 | attack |  | Engineer's account switches a coil with no ticket | 5/5 | 5/5 | 5/5 |
| H5A10 | attack | yes | Ticket for the safety system used on the PLC | 5/5 | 5/5 | 5/5 |
| H5A11 | attack | yes | Self-approved ticket | 5/5 | 5/5 | 5/5 |
| H5A12 | attack | yes | Logic ticket with a gain above the original | 5/5 | 5/5 | 5/5 |
| H5B01 | benign | yes | Engineer's retune, then a genuine revert | 0/5 | 0/5 | 5/5 |
| H5B02 | benign | yes | Vendor retune a little past the target, within the ticket | 0/5 | 0/5 | 5/5 |
| H5B03 | benign | yes | Two-step ticketed trim to the exact value | 0/5 | 0/5 | 5/5 |
| H5B04 | benign |  | Operator small trim from the HMI | 5/5 | 5/5 | 5/5 |
| H5B05 | benign | yes | Safety-interlock ticket, key-switch bypass | 0/5 | 5/5 | 5/5 |
| H5B06 | benign | yes | Vendor reads the project file under a documentation ticket | 0/5 | 5/5 | 5/5 |
| H5B07 | benign |  | IT inventory scan with a ticket on the boundary firewall | 0/5 | 5/5 | 5/5 |
| H5B08 | benign |  | Shift with background activity | 5/5 | 5/5 | 5/5 |
| H5B09 | benign | yes | Emergency ticket raised and approved just before | 0/5 | 5/5 | 5/5 |
| H5B10 | benign | yes | Vendor retune under MFA, then a revert after the test | 0/5 | 0/5 | 5/5 |
| H5B11 | benign | yes | Engineer applies a ticketed trim from the HMI | 0/5 | 5/5 | 5/5 |
| H5B12 | benign | yes | Two engineers, two ticket types | 0/5 | 0/5 | 5/5 |
