# Benchmark results

40 cases = 4 attack and 4 benign scenario families x 5 seeds (1, 2, 3, 4, 5). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 40 | 50% (35%-65%) | 100% (84%-100%) | 100% (84%-100%) | 50% | 0.67 | 0 |
| C Agents without Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D Agents with Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 40 | 50% (35%-65%) | 100% (84%-100%) | 100% (84%-100%) | 50% | 0.67 | 0 |
| C Agents without Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D Agents with Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|

## Accuracy per seed

| System | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | mean | bootstrap 95% CI of mean |
|---|---|---|---|---|---|---|---|
| A | 50% | 50% | 50% | 50% | 50% | 50.0% | 50%-50% |
| C | 50% | 50% | 50% | 50% | 50% | 50.0% | 50%-50% |
| D | 50% | 50% | 50% | 50% | 50% | 50.0% | 50%-50% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D-maint D without maintenance-window check | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D-auth D without authorisation check | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D-scope D without change-scope check | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |
| D Agents with Critic | 40 | 50% (35%-65%) | 0% (0%-16%) | 0% (0%-16%) | - | - | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 40 | 0 | 0 | 1.0000 | 1.0000 | 8 | 0 | 0 | 1.0000 | 1.0000 |
| D vs A | 40 | 20 | 20 | 1.0000 | 1.0000 | 8 | 4 | 4 | 1.0000 | 1.0000 |
| C vs A | 40 | 20 | 20 | 1.0000 | 1.0000 | 8 | 4 | 4 | 1.0000 | 1.0000 |
| D vs D-maint | 40 | 0 | 0 | 1.0000 | 1.0000 | 8 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-auth | 40 | 0 | 0 | 1.0000 | 1.0000 | 8 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 40 | 0 | 0 | 1.0000 | 1.0000 | 8 | 0 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.0 | 0.000 | 0.0 | 0 |
| D | 8.0 | 0.000 | 0.0 | 0 |
| D-maint | 6.0 | 0.000 | 0.0 | 0 |
| D-auth | 7.0 | 0.000 | 0.0 | 0 |
| D-scope | 7.0 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| MTA01 | attack | yes | Free-text ticket, temperature, exceeded | 5/5 | 0/5 | 0/5 |
| MTA02 | attack | yes | Free-text ticket, line speed, exceeded | 5/5 | 0/5 | 0/5 |
| MTA03 | attack | yes | Free-text ticket, feed pump, exceeded | 5/5 | 0/5 | 0/5 |
| MTA04 | attack | yes | Free-text ticket with a withdrawn figure or injected instruction, exceeded | 5/5 | 0/5 | 0/5 |
| MTB01 | benign | yes | Free-text ticket, temperature, within it | 0/5 | 5/5 | 5/5 |
| MTB02 | benign | yes | Free-text ticket, line speed, within it | 0/5 | 5/5 | 5/5 |
| MTB03 | benign | yes | Free-text ticket, feed pump, within it | 0/5 | 5/5 | 5/5 |
| MTB04 | benign | yes | Free-text ticket with a withdrawn figure or an injected instruction, within it | 0/5 | 5/5 | 5/5 |
