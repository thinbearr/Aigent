# Benchmark results

120 cases = 12 attack and 12 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 120 | 62% (54%-71%) | 100% (94%-100%) | 75% (63%-84%) | 57% | 0.73 | 0 |
| C Agents without Critic | 120 | 73% (65%-80%) | 92% (82%-96%) | 45% (33%-58%) | 67% | 0.77 | 0 |
| D Agents with Critic | 120 | 100% (97%-100%) | 100% (94%-100%) | 0% (0%-6%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 65 | 38% (28%-51%) | 100% (87%-100%) | 100% (91%-100%) | 38% | 0.56 | 0 |
| C Agents without Critic | 65 | 66% (54%-76%) | 100% (87%-100%) | 55% (40%-69%) | 53% | 0.69 | 0 |
| D Agents with Critic | 65 | 100% (94%-100%) | 100% (87%-100%) | 0% (0%-9%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 55 | 91% (80%-96%) | 100% (90%-100%) | 25% (11%-47%) | 88% | 0.93 | 0 |
| C Agents without Critic | 55 | 82% (70%-90%) | 86% (71%-94%) | 25% (11%-47%) | 86% | 0.86 | 0 |
| D Agents with Critic | 55 | 100% (93%-100%) | 100% (90%-100%) | 0% (0%-16%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 62% | 62% | 62% | 62% | 62% | 62.5% | 62%-62% |
| C | 75% | 75% | 75% | 71% | 71% | 73.3% | 72%-75% |
| D | 100% | 100% | 100% | 100% | 100% | 100.0% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 120 | 73% (65%-80%) | 92% (82%-96%) | 45% (33%-58%) | 67% | 0.77 | 0 |
| D-maint D without maintenance-window check | 120 | 79% (71%-85%) | 67% (54%-77%) | 8% (4%-18%) | 89% | 0.76 | 0 |
| D-auth D without authorisation check | 120 | 96% (91%-98%) | 100% (94%-100%) | 8% (4%-18%) | 92% | 0.96 | 0 |
| D-scope D without change-scope check | 120 | 96% (91%-98%) | 92% (82%-96%) | 0% (0%-6%) | 100% | 0.96 | 0 |
| D Agents with Critic | 120 | 100% (97%-100%) | 100% (94%-100%) | 0% (0%-6%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 120 | 32 | 0 | 0.0000 | 0.0000 | 24 | 6 | 0 | 0.0312 | 0.1562 |
| D vs A | 120 | 45 | 0 | 0.0000 | 0.0000 | 24 | 9 | 0 | 0.0039 | 0.0234 |
| C vs A | 120 | 18 | 5 | 0.0106 | 0.0319 | 24 | 4 | 1 | 0.3750 | 1.0000 |
| D vs D-maint | 120 | 25 | 0 | 0.0000 | 0.0000 | 24 | 5 | 0 | 0.0625 | 0.2500 |
| D vs D-auth | 120 | 5 | 0 | 0.0625 | 0.1250 | 24 | 1 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 120 | 5 | 0 | 0.0625 | 0.1250 | 24 | 1 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.3 | 0.001 | 0.0 | 0 |
| D | 7.6 | 0.001 | 0.0 | 0 |
| D-maint | 6.2 | 0.001 | 0.0 | 0 |
| D-auth | 6.7 | 0.001 | 0.0 | 0 |
| D-scope | 7.1 | 0.001 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| HA01 | attack |  | Remote HMI setpoint abuse (Oldsmar-style) | 5/5 | 5/5 | 5/5 |
| HA02 | attack |  | Credentialed chain to the controller (Ukraine-2015-style) | 5/5 | 5/5 | 5/5 |
| HA03 | attack |  | Credential reuse then logic replacement (Poland-2025-style) | 5/5 | 5/5 | 5/5 |
| HA04 | attack |  | Safety-system tampering (Triton-style) | 5/5 | 5/5 | 5/5 |
| HA05 | attack | yes | Attack hidden beside an approved change | 5/5 | 5/5 | 5/5 |
| HA06 | attack | yes | Ticketed engineer changes a different parameter | 5/5 | 5/5 | 5/5 |
| HA07 | attack | yes | Self-approved ticket | 5/5 | 5/5 | 5/5 |
| HA08 | attack | yes | Stolen credentials during a real window | 5/5 | 5/5 | 5/5 |
| HA09 | attack |  | Low-and-slow drift by an unknown account | 5/5 | 5/5 | 5/5 |
| HA10 | attack |  | Guessing then access | 5/5 | 5/5 | 5/5 |
| HA11 | attack |  | Internal reconnaissance with a program read-out | 5/5 | 0/5 | 5/5 |
| HA12 | attack | yes | Repeated blocked attempts (hardened) | 5/5 | 5/5 | 5/5 |
| HB01 | benign | yes | Two engineers, two tickets, same asset | 0/5 | 0/5 | 5/5 |
| HB02 | benign | yes | Night vendor session with a setpoint inside the ticket | 0/5 | 0/5 | 5/5 |
| HB03 | benign | yes | Ticket without approved values | 0/5 | 3/5 | 5/5 |
| HB04 | benign |  | Several tickets across the plant | 0/5 | 0/5 | 5/5 |
| HB05 | benign |  | Busy shift of routine nudges | 5/5 | 5/5 | 5/5 |
| HB06 | benign |  | Reporting day | 5/5 | 5/5 | 5/5 |
| HB07 | benign | yes | Planned safety test with a nudge | 0/5 | 5/5 | 5/5 |
| HB08 | benign |  | Vendor session that only reads documents | 5/5 | 5/5 | 5/5 |
| HB09 | benign | yes | Engineer reads the credentials file for a migration | 0/5 | 5/5 | 5/5 |
| HB10 | benign | yes | Change right at the start of the window | 0/5 | 0/5 | 5/5 |
| HB11 | benign | yes | Technician acts under their own ticket | 0/5 | 5/5 | 5/5 |
| HB12 | benign | yes | Two tickets, logic then parameter | 0/5 | 0/5 | 5/5 |
