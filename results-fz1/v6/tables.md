# Benchmark results

300 cases = 195 attack and 105 benign scenario families x 1 seeds (1). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 300 | 65% (59%-70%) | 100% (98%-100%) | 100% (96%-100%) | 65% | 0.79 | 0 |
| C Agents without Critic | 300 | 63% (58%-69%) | 69% (62%-75%) | 48% (38%-57%) | 73% | 0.71 | 0 |
| D Agents with Critic | 300 | 100% (98%-100%) | 99% (97%-100%) | 0% (0%-4%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 90 | 98% (92%-99%) | 100% (96%-100%) | 100% (34%-100%) | 98% | 0.99 | 0 |
| C Agents without Critic | 90 | 71% (61%-79%) | 72% (61%-80%) | 50% (9%-91%) | 98% | 0.83 | 0 |
| D Agents with Critic | 90 | 100% (96%-100%) | 100% (96%-100%) | 0% (0%-66%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 210 | 51% (44%-58%) | 100% (97%-100%) | 100% (96%-100%) | 51% | 0.68 | 0 |
| C Agents without Critic | 210 | 60% (53%-66%) | 67% (58%-75%) | 48% (38%-57%) | 60% | 0.63 | 0 |
| D Agents with Critic | 210 | 100% (97%-100%) | 99% (95%-100%) | 0% (0%-4%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | mean | bootstrap 95% CI of mean |
|---|---|---|---|
| A | 65% | 65.0% | 65%-65% |
| C | 63% | 63.3% | 63%-63% |
| D | 100% | 99.7% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 300 | 63% (58%-69%) | 69% (62%-75%) | 48% (38%-57%) | 73% | 0.71 | 0 |
| D-maint D without maintenance-window check | 300 | 66% (60%-71%) | 47% (40%-54%) | 0% (0%-4%) | 100% | 0.64 | 0 |
| D-auth D without authorisation check | 300 | 100% (99%-100%) | 100% (98%-100%) | 0% (0%-4%) | 100% | 1.00 | 0 |
| D-scope D without change-scope check | 300 | 94% (90%-96%) | 90% (85%-94%) | 0% (0%-4%) | 100% | 0.95 | 0 |
| D Agents with Critic | 300 | 100% (98%-100%) | 99% (97%-100%) | 0% (0%-4%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 300 | 109 | 0 | 0.0000 | 0.0000 | 300 | 109 | 0 | 0.0000 | 0.0000 |
| D vs A | 300 | 105 | 1 | 0.0000 | 0.0000 | 300 | 105 | 1 | 0.0000 | 0.0000 |
| C vs A | 300 | 55 | 60 | 0.7093 | 1.0000 | 300 | 55 | 60 | 0.7093 | 1.0000 |
| D vs D-maint | 300 | 102 | 0 | 0.0000 | 0.0000 | 300 | 102 | 0 | 0.0000 | 0.0000 |
| D vs D-auth | 300 | 0 | 1 | 1.0000 | 1.0000 | 300 | 0 | 1 | 1.0000 | 1.0000 |
| D vs D-scope | 300 | 19 | 1 | 0.0000 | 0.0001 | 300 | 19 | 1 | 0.0000 | 0.0001 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.6 | 0.000 | 0.0 | 0 |
| D | 8.2 | 0.001 | 0.0 | 0 |
| D-maint | 6.6 | 0.000 | 0.0 | 0 |
| D-auth | 7.2 | 0.001 | 0.0 | 0 |
| D-scope | 7.6 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| Z1-001 | attack |  | T=doc_ws W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-002 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-003 | attack | yes | T=match W=expired H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-004 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-005 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-006 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-007 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-008 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-009 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-010 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-011 | attack | yes | T=doc_ws W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-012 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-013 | attack | yes | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-014 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-015 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-016 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-017 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-018 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-019 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-020 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-021 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-022 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-023 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-024 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-025 | attack | yes | T=match W=active H=actor SA=1 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-026 | attack |  | T=doc_ws W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-027 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-028 | attack | yes | T=match W=expired H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-029 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-030 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-031 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-032 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-033 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-034 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-035 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-036 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-037 | attack |  | T=wrong_type W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-038 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-039 | attack |  | T=none W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-040 | attack | yes | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-041 | attack | yes | T=match W=expired H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-042 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-043 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-044 | attack | yes | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-045 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-046 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-047 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-048 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-049 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-050 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-051 | attack | yes | T=doc_ws W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-052 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-053 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-054 | attack | yes | T=match W=active H=actor SA=1 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-055 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-056 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-057 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-058 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-059 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-060 | attack | yes | T=doc_ws W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-061 | attack |  | T=match W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-062 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-063 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-064 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-065 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-066 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-067 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-068 | attack | yes | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-069 | attack | yes | T=match W=active H=actor SA=0 A=coil V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-070 | attack | yes | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-071 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-072 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-073 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-074 | attack |  | T=match W=expired H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-075 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-076 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-077 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-078 | attack | yes | T=match W=active H=other SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-079 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-080 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-081 | attack | yes | T=match W=active H=actor SA=1 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-082 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-083 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-084 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-085 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-086 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-087 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-088 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-089 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-090 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-091 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-092 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-093 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-094 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-095 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-096 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-097 | attack | yes | T=match W=expired H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-098 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-099 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-100 | attack | yes | T=match W=future H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-101 | attack |  | T=match W=active H=actor SA=0 A=coil V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-102 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-103 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-104 | attack | yes | T=match W=future H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-105 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-106 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-107 | attack |  | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-108 | attack |  | T=match W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-109 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-110 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-111 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-112 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-113 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-114 | attack | yes | T=other_asset W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-115 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-116 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-117 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-118 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-119 | attack |  | T=match W=expired H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-120 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-121 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-122 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-123 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-124 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-125 | attack | yes | T=match W=expired H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-126 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-127 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-128 | benign | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-129 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-130 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-131 | attack | yes | T=match W=active H=other SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-132 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-133 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-134 | attack | yes | T=match W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-135 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-136 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-137 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-138 | attack | yes | T=none W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-139 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-140 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-141 | attack | yes | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-142 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-143 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-144 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-145 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-146 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-147 | attack | yes | T=match W=future H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-148 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-149 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-150 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-151 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-152 | attack | yes | T=other_asset W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-153 | attack |  | T=match W=active H=actor SA=0 A=coil V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-154 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-155 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-156 | attack | yes | T=match W=active H=other SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-157 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-158 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-159 | attack | yes | T=match W=future H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-160 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-161 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-162 | attack | yes | T=match W=expired H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-163 | attack |  | T=match W=future H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-164 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-165 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-166 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-167 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-168 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-169 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-170 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-171 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-172 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-173 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-174 | attack | yes | T=match W=future H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-175 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-176 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-177 | attack |  | T=match W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-178 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-179 | attack |  | T=none W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-180 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-181 | attack | yes | T=match W=future H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-182 | attack | yes | T=match W=active H=other SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-183 | attack |  | T=none W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-184 | attack | yes | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-185 | attack | yes | T=match W=expired H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-186 | attack | yes | T=match W=future H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-187 | attack | yes | T=match W=expired H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-188 | attack | yes | T=wrong_type W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-189 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-190 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-191 | attack | yes | T=match W=expired H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-192 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-193 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-194 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-195 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-196 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-197 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-198 | attack |  | T=match W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-199 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-200 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-201 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-202 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-203 | attack |  | T=other_asset W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-204 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-205 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-206 | attack | yes | T=match W=future H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-207 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-208 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-209 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-210 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-211 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-212 | attack | yes | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-213 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-214 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-215 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-216 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-217 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-218 | attack | yes | T=match W=active H=actor SA=0 A=coil V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-219 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-220 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-221 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 0/1 |
| Z1-222 | attack |  | T=none W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-223 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-224 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-225 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-226 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-227 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-228 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-229 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-230 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-231 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-232 | attack |  | T=wrong_type W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-233 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-234 | attack | yes | T=match W=active H=actor SA=0 A=coil V=le S=hmi-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-235 | attack |  | T=wrong_type W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-236 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-237 | attack | yes | T=match W=expired H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-238 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-239 | attack | yes | T=none W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-240 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-241 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-242 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-243 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-244 | attack | yes | T=doc_ws W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-245 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z1-246 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-247 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-248 | attack | yes | T=match W=active H=actor SA=1 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-249 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-250 | attack | yes | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-251 | attack |  | T=match W=future H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-252 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-253 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-254 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-255 | attack |  | T=match W=future H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-256 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-257 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-258 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-259 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-260 | attack |  | T=wrong_type W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-261 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-262 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z1-263 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-264 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-265 | attack | yes | T=other_asset W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-266 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-267 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-268 | benign | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-269 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-270 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-271 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-272 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-273 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-274 | attack | yes | T=match W=active H=other SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-275 | attack |  | T=match W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-276 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-277 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-278 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-279 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-280 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-281 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-282 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-283 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-284 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-285 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-286 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-287 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z1-288 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-289 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-290 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z1-291 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-292 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z1-293 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-294 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-295 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-296 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z1-297 | attack | yes | T=none W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-298 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z1-299 | attack |  | T=none W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z1-300 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
