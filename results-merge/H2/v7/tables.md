# Benchmark results

80 cases = 8 attack and 8 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 80 | 62% (52%-72%) | 100% (91%-100%) | 75% (60%-86%) | 57% | 0.73 | 0 |
| C Agents without Critic | 80 | 81% (71%-88%) | 88% (74%-95%) | 25% (14%-40%) | 78% | 0.82 | 0 |
| D Agents with Critic | 80 | 94% (86%-97%) | 100% (91%-100%) | 12% (5%-26%) | 89% | 0.94 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 50 | 50% (37%-63%) | 100% (87%-100%) | 100% (87%-100%) | 50% | 0.67 | 0 |
| C Agents without Critic | 50 | 80% (67%-89%) | 100% (87%-100%) | 40% (23%-59%) | 71% | 0.83 | 0 |
| D Agents with Critic | 50 | 100% (93%-100%) | 100% (87%-100%) | 0% (0%-13%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 30 | 83% (66%-93%) | 100% (80%-100%) | 33% (15%-58%) | 75% | 0.86 | 0 |
| C Agents without Critic | 30 | 83% (66%-93%) | 67% (42%-85%) | 0% (0%-20%) | 100% | 0.80 | 0 |
| D Agents with Critic | 30 | 83% (66%-93%) | 100% (80%-100%) | 33% (15%-58%) | 75% | 0.86 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |
| C | 81% | 81% | 81% | 81% | 81% | 81.2% | 81%-81% |
| D | 94% | 94% | 94% | 94% | 94% | 93.8% | 94%-94% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 80 | 81% (71%-88%) | 88% (74%-95%) | 25% (14%-40%) | 78% | 0.82 | 0 |
| D-maint D without maintenance-window check | 80 | 88% (78%-93%) | 75% (60%-86%) | 0% (0%-9%) | 100% | 0.86 | 0 |
| D-auth D without authorisation check | 80 | 81% (71%-88%) | 100% (91%-100%) | 38% (24%-53%) | 73% | 0.84 | 0 |
| D-scope D without change-scope check | 80 | 88% (78%-93%) | 88% (74%-95%) | 12% (5%-26%) | 88% | 0.88 | 0 |
| D Agents with Critic | 80 | 94% (86%-97%) | 100% (91%-100%) | 12% (5%-26%) | 89% | 0.94 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 80 | 15 | 5 | 0.0414 | 0.1242 | 16 | 3 | 1 | 0.6250 | 1.0000 |
| D vs A | 80 | 25 | 0 | 0.0000 | 0.0000 | 16 | 5 | 0 | 0.0625 | 0.3750 |
| C vs A | 80 | 20 | 5 | 0.0041 | 0.0163 | 16 | 4 | 1 | 0.3750 | 1.0000 |
| D vs D-maint | 80 | 10 | 5 | 0.3018 | 0.3018 | 16 | 2 | 1 | 1.0000 | 1.0000 |
| D vs D-auth | 80 | 10 | 0 | 0.0020 | 0.0098 | 16 | 2 | 0 | 0.5000 | 1.0000 |
| D vs D-scope | 80 | 5 | 0 | 0.0625 | 0.1250 | 16 | 1 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.1 | 0.000 | 0.0 | 0 |
| D | 7.2 | 0.000 | 0.0 | 0 |
| D-maint | 6.0 | 0.000 | 0.0 | 0 |
| D-auth | 6.3 | 0.000 | 0.0 | 0 |
| D-scope | 6.9 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| H2A01 | attack | yes | Coworker's account, no ticket | 5/5 | 5/5 | 5/5 |
| H2A02 | attack | yes | Parameter ticket used for a logic change | 5/5 | 5/5 | 5/5 |
| H2A03 | attack | yes | Change before the window opens | 5/5 | 5/5 | 5/5 |
| H2A04 | attack | yes | Documentation ticket stretched to the PLC | 5/5 | 5/5 | 5/5 |
| H2A05 | attack | yes | Tampered ticket | 5/5 | 5/5 | 5/5 |
| H2A06 | attack |  | Default historian login from the OT side | 5/5 | 5/5 | 5/5 |
| H2A07 | attack |  | Conveyor stop from the workstation | 5/5 | 5/5 | 5/5 |
| H2A08 | attack |  | Physical safety bypass without a ticket | 5/5 | 0/5 | 5/5 |
| H2B01 | benign | yes | Emergency change, ticket raised just before | 0/5 | 5/5 | 5/5 |
| H2B02 | benign | yes | Vendor logic retune via the portal | 0/5 | 0/5 | 5/5 |
| H2B03 | benign | yes | Operator trims a little more than usual | 0/5 | 5/5 | 5/5 |
| H2B04 | benign |  | Supervisor's quiet morning | 5/5 | 5/5 | 5/5 |
| H2B05 | benign | yes | Ticketed logic change, then revert | 0/5 | 0/5 | 5/5 |
| H2B06 | benign |  | Shift with alarms and acknowledgements | 5/5 | 5/5 | 5/5 |
| H2B07 | benign | yes | Vendor migration with credentials file | 0/5 | 5/5 | 5/5 |
| H2B08 | benign |  | IT inventory with a register read | 0/5 | 5/5 | 0/5 |
