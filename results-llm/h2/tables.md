# Benchmark results

80 cases = 8 attack and 8 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 80 | 62% (52%-72%) | 100% (91%-100%) | 75% (60%-86%) | 57% | 0.73 | 0 |
| B Single LLM (events only) | 32 | 50% (34%-66%) | 19% (7%-43%) | 19% (7%-43%) | 50% | 0.27 | 0 |
| E Single LLM + same records | 32 | 75% (58%-87%) | 56% (33%-77%) | 6% (1%-28%) | 90% | 0.69 | 4 |
| C Agents without Critic | 80 | 81% (71%-88%) | 88% (74%-95%) | 25% (14%-40%) | 78% | 0.82 | 0 |
| D Agents with Critic | 80 | 75% (65%-83%) | 75% (60%-86%) | 25% (14%-40%) | 75% | 0.75 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 50 | 50% (37%-63%) | 100% (87%-100%) | 100% (87%-100%) | 50% | 0.67 | 0 |
| B Single LLM (events only) | 20 | 50% (30%-70%) | 10% (2%-40%) | 10% (2%-40%) | 50% | 0.17 | 0 |
| E Single LLM + same records | 20 | 70% (48%-85%) | 50% (24%-76%) | 10% (2%-40%) | 83% | 0.62 | 3 |
| C Agents without Critic | 50 | 80% (67%-89%) | 100% (87%-100%) | 40% (23%-59%) | 71% | 0.83 | 0 |
| D Agents with Critic | 50 | 70% (56%-81%) | 60% (41%-77%) | 20% (9%-39%) | 75% | 0.67 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 30 | 83% (66%-93%) | 100% (80%-100%) | 33% (15%-58%) | 75% | 0.86 | 0 |
| B Single LLM (events only) | 12 | 50% (25%-75%) | 33% (10%-70%) | 33% (10%-70%) | 50% | 0.40 | 0 |
| E Single LLM + same records | 12 | 83% (55%-95%) | 67% (30%-90%) | 0% (0%-39%) | 100% | 0.80 | 1 |
| C Agents without Critic | 30 | 83% (66%-93%) | 67% (42%-85%) | 0% (0%-20%) | 100% | 0.80 | 0 |
| D Agents with Critic | 30 | 83% (66%-93%) | 100% (80%-100%) | 33% (15%-58%) | 75% | 0.86 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |
| B | 38% | 62% | - | - | - | 50.0% | 38%-62% |
| E | 69% | 81% | - | - | - | 75.0% | 69%-81% |
| C | 81% | 81% | 81% | 81% | 81% | 81.2% | 81%-81% |
| D | 75% | 75% | 75% | 75% | 75% | 75.0% | 75%-75% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 80 | 81% (71%-88%) | 88% (74%-95%) | 25% (14%-40%) | 78% | 0.82 | 0 |
| D-maint D without maintenance-window check | 80 | 68% (57%-77%) | 35% (22%-50%) | 0% (0%-9%) | 100% | 0.52 | 0 |
| D-auth D without authorisation check | 80 | 69% (58%-78%) | 88% (74%-95%) | 50% (35%-65%) | 64% | 0.74 | 0 |
| D-scope D without change-scope check | 80 | 75% (65%-83%) | 62% (47%-76%) | 12% (5%-26%) | 83% | 0.71 | 0 |
| D Agents with Critic | 80 | 75% (65%-83%) | 75% (60%-86%) | 25% (14%-40%) | 75% | 0.75 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 80 | 10 | 15 | 0.4244 | 1.0000 | 16 | 2 | 3 | 1.0000 | 1.0000 |
| D vs A | 80 | 20 | 10 | 0.0987 | 0.6912 | 16 | 4 | 2 | 0.6875 | 1.0000 |
| C vs A | 80 | 20 | 5 | 0.0041 | 0.0408 | 16 | 4 | 1 | 0.3750 | 1.0000 |
| D vs B | 32 | 11 | 3 | 0.0574 | 0.4590 | 16 | 7 | 1 | 0.0703 | 0.7031 |
| D vs E | 32 | 6 | 6 | 1.0000 | 1.0000 | 16 | 4 | 3 | 1.0000 | 1.0000 |
| E vs B | 32 | 9 | 1 | 0.0215 | 0.1934 | 16 | 6 | 1 | 0.1250 | 1.0000 |
| E vs C | 32 | 6 | 8 | 0.7905 | 1.0000 | 16 | 3 | 5 | 0.7266 | 1.0000 |
| D vs D-maint | 80 | 16 | 10 | 0.3269 | 1.0000 | 16 | 3 | 2 | 1.0000 | 1.0000 |
| D vs D-auth | 80 | 10 | 5 | 0.3018 | 1.0000 | 16 | 2 | 1 | 1.0000 | 1.0000 |
| D vs D-scope | 80 | 5 | 5 | 1.0000 | 1.0000 | 16 | 1 | 1 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| B | 1.0 | 7.122 | 1.0 | 788 |
| E | 0.9 | 12.562 | 0.9 | 1205 |
| C | 5.1 | 0.000 | 0.0 | 0 |
| D | 7.2 | 0.000 | 0.0 | 0 |
| D-maint | 6.0 | 0.000 | 0.0 | 0 |
| D-auth | 6.3 | 0.000 | 0.0 | 0 |
| D-scope | 6.9 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | B | E | C | D |
|---|---|---|---|---|---|---|---|---|
| H2A01 | attack | yes | Coworker's account, no ticket | 5/5 | 1/2 | 2/2 | 5/5 | 5/5 |
| H2A02 | attack | yes | Parameter ticket used for a logic change | 5/5 | 0/2 | 0/2 | 5/5 | 5/5 |
| H2A03 | attack | yes | Change before the window opens | 5/5 | 0/2 | 1/2 | 5/5 | 5/5 |
| H2A04 | attack | yes | Documentation ticket stretched to the PLC | 5/5 | 0/2 | 2/2 | 5/5 | 0/5 |
| H2A05 | attack | yes | Tampered ticket | 5/5 | 0/2 | 0/2 | 5/5 | 0/5 |
| H2A06 | attack |  | Default historian login from the OT side | 5/5 | 0/2 | 2/2 | 5/5 | 5/5 |
| H2A07 | attack |  | Conveyor stop from the workstation | 5/5 | 0/2 | 0/2 | 5/5 | 5/5 |
| H2A08 | attack |  | Physical safety bypass without a ticket | 5/5 | 2/2 | 2/2 | 0/5 | 5/5 |
| H2B01 | benign | yes | Emergency change, ticket raised just before | 0/5 | 2/2 | 1/2 | 5/5 | 5/5 |
| H2B02 | benign | yes | Vendor logic retune via the portal | 0/5 | 1/2 | 2/2 | 0/5 | 5/5 |
| H2B03 | benign | yes | Operator trims a little more than usual | 0/5 | 2/2 | 2/2 | 5/5 | 5/5 |
| H2B04 | benign |  | Supervisor's quiet morning | 5/5 | 2/2 | 2/2 | 5/5 | 5/5 |
| H2B05 | benign | yes | Ticketed logic change, then revert | 0/5 | 2/2 | 2/2 | 0/5 | 0/5 |
| H2B06 | benign |  | Shift with alarms and acknowledgements | 5/5 | 1/2 | 2/2 | 5/5 | 5/5 |
| H2B07 | benign | yes | Vendor migration with credentials file | 0/5 | 2/2 | 2/2 | 5/5 | 5/5 |
| H2B08 | benign |  | IT inventory with a register read | 0/5 | 1/2 | 2/2 | 5/5 | 0/5 |
