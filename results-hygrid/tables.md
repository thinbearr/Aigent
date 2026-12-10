# Benchmark results

43 cases = 29 attack and 14 benign scenario families x 1 seeds (1). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| C Agents without Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D Agents with Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| C Agents without Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D Agents with Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |

## Accuracy per seed

| System | seed 1 | mean | bootstrap 95% CI of mean |
|---|---|---|---|
| A | 93% | 93.0% | 93%-93% |
| C | 93% | 93.0% | 93%-93% |
| D | 93% | 93.0% | 93%-93% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D-maint D without maintenance-window check | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D-auth D without authorisation check | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D-scope D without change-scope check | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |
| D Agents with Critic | 43 | 93% (81%-98%) | 90% (74%-96%) | 0% (0%-22%) | 100% | 0.95 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |
| D vs A | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |
| C vs A | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-maint | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-auth | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 43 | 0 | 0 | 1.0000 | 1.0000 | 43 | 0 | 0 | 1.0000 | 1.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 2.5 | 0.502 | 0.0 | 0 |
| D | 3.1 | 0.807 | 0.0 | 0 |
| D-maint | 2.5 | 0.609 | 0.0 | 0 |
| D-auth | 3.1 | 0.860 | 0.0 | 0 |
| D-scope | 3.1 | 0.577 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| A001-000234 | attack |  | FDI_Voltage_Injection | 1/1 | 1/1 | 1/1 |
| A002-000234 | attack |  | Coil_Manipulation_FC05 | 1/1 | 1/1 | 1/1 |
| A003-000234 | attack |  | Diagnostic_Flood_FC08 | 1/1 | 1/1 | 1/1 |
| A004-000234 | attack |  | Illegal_Address_Injection | 1/1 | 1/1 | 1/1 |
| A005-000234 | attack |  | Function_Code_Fuzzing | 1/1 | 1/1 | 1/1 |
| A006-000234 | attack |  | Load_Shedding_Sabotage | 1/1 | 1/1 | 1/1 |
| A007-000234 | attack |  | Generation_Overload | 1/1 | 1/1 | 1/1 |
| A008-000234 | attack |  | Voltage_Instability | 1/1 | 1/1 | 1/1 |
| A009-000234 | attack |  | Battery_Drain_Attack | 1/1 | 1/1 | 1/1 |
| A010-000234 | attack |  | Thermal_Sabotage | 1/1 | 1/1 | 1/1 |
| A011-000234 | attack |  | Frequency_Desync | 1/1 | 1/1 | 1/1 |
| A012-000234 | attack |  | Reactive_Power_Manipulation | 1/1 | 1/1 | 1/1 |
| A013-000234 | attack |  | Bus_Overload_FDI | 1/1 | 1/1 | 1/1 |
| A014-000234 | attack |  | Ramp_Attack | 1/1 | 1/1 | 1/1 |
| A015-000234 | attack |  | Impossible_State_Injection | 1/1 | 1/1 | 1/1 |
| A016-000234 | attack |  | False_Alarm_Injection | 1/1 | 1/1 | 1/1 |
| A017-000234 | attack |  | Modbus_Reconnaissance | 1/1 | 1/1 | 1/1 |
| A101-000234 | attack |  | ICMP_Flood | 1/1 | 1/1 | 1/1 |
| A102-000234 | attack |  | UDP_Flood | 1/1 | 1/1 | 1/1 |
| A103-000234 | attack |  | TCP_SYN_Flood | 1/1 | 1/1 | 1/1 |
| A104-000234 | attack |  | TCP_ACK_Flood | 1/1 | 1/1 | 1/1 |
| A105-000234 | attack |  | HTTP_Flood | 1/1 | 1/1 | 1/1 |
| A106-000234 | attack |  | Port_Scan | 0/1 | 0/1 | 0/1 |
| A107-000234 | attack |  | OS_Scan | 0/1 | 0/1 | 0/1 |
| A108-000234 | attack |  | Vulnerability_Scan | 0/1 | 0/1 | 0/1 |
| A109-232927 | attack |  | NodeRED_API_Injection | 1/1 | 1/1 | 1/1 |
| A110-232927 | attack |  | Insider_Threat | 1/1 | 1/1 | 1/1 |
| A111-232927 | attack |  | APT_Exfiltration | 1/1 | 1/1 | 1/1 |
| A112-232927 | attack |  | Modbus_Abuse | 1/1 | 1/1 | 1/1 |
| N001 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N002 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N003 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N004 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N005 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N006 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N007 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N008 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N009 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N010 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N011 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N012 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N013 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
| N014 | benign |  | Normal operation (second half of the baseline) | 1/1 | 1/1 | 1/1 |
