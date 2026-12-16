# Benchmark results

300 cases = 185 attack and 115 benign scenario families x 1 seeds (1). Positive class = attack. Cases come from the simulated Kaveri range, not from a real plant.

## Main table (all cases)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 300 | 62% (56%-67%) | 100% (98%-100%) | 100% (97%-100%) | 62% | 0.76 | 0 |
| C Agents without Critic | 300 | 65% (59%-70%) | 71% (64%-77%) | 44% (36%-53%) | 72% | 0.71 | 0 |
| D Agents with Critic | 300 | 100% (99%-100%) | 100% (98%-100%) | 0% (0%-3%) | 100% | 1.00 | 0 |

## Hard cases only

(approved change that looks like an attack, ticket abuse, borrowed ticket, change beyond the approved value, expired ticket, wrong-asset ticket)

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 86 | 97% (90%-99%) | 100% (96%-100%) | 100% (44%-100%) | 97% | 0.98 | 0 |
| C Agents without Critic | 86 | 71% (61%-79%) | 70% (59%-79%) | 0% (0%-56%) | 100% | 0.82 | 0 |
| D Agents with Critic | 86 | 100% (96%-100%) | 100% (96%-100%) | 0% (0%-56%) | 100% | 1.00 | 0 |

## Easy cases only

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| A Rule-based detector | 214 | 48% (41%-54%) | 100% (96%-100%) | 100% (97%-100%) | 48% | 0.65 | 0 |
| C Agents without Critic | 214 | 63% (56%-69%) | 72% (62%-79%) | 46% (37%-55%) | 59% | 0.65 | 0 |
| D Agents with Critic | 214 | 100% (98%-100%) | 100% (96%-100%) | 0% (0%-3%) | 100% | 1.00 | 0 |

## Accuracy per seed

| System | seed 1 | mean | bootstrap 95% CI of mean |
|---|---|---|---|
| A | 62% | 61.7% | 62%-62% |
| C | 65% | 65.0% | 65%-65% |
| D | 100% | 100.0% | 100%-100% |

## Ablation of the Critic

| System | n | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision | F1 | Unparsed |
|---|---|---|---|---|---|---|---|
| C Agents without Critic | 300 | 65% (59%-70%) | 71% (64%-77%) | 44% (36%-53%) | 72% | 0.71 | 0 |
| D-maint D without maintenance-window check | 300 | 67% (61%-72%) | 46% (39%-54%) | 0% (0%-3%) | 100% | 0.63 | 0 |
| D-auth D without authorisation check | 300 | 100% (99%-100%) | 100% (98%-100%) | 0% (0%-3%) | 100% | 1.00 | 0 |
| D-scope D without change-scope check | 300 | 93% (90%-95%) | 89% (83%-92%) | 0% (0%-3%) | 100% | 0.94 | 0 |
| D Agents with Critic | 300 | 100% (99%-100%) | 100% (98%-100%) | 0% (0%-3%) | 100% | 1.00 | 0 |

## Significance (exact McNemar, Holm-adjusted)

Pooled = every (family, seed) case is one pair; cases of the same family are correlated, so the family-level columns (majority outcome per family) are the conservative reading.

| Comparison (A vs B) | paired cases | A right / B wrong | A wrong / B right | p (exact McNemar) | p (Holm) | families | A right / B wrong | A wrong / B right | p (family level) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| D vs C | 300 | 105 | 0 | 0.0000 | 0.0000 | 300 | 105 | 0 | 0.0000 | 0.0000 |
| D vs A | 300 | 115 | 0 | 0.0000 | 0.0000 | 300 | 115 | 0 | 0.0000 | 0.0000 |
| C vs A | 300 | 64 | 54 | 0.4075 | 0.8150 | 300 | 64 | 54 | 0.4075 | 0.8150 |
| D vs D-maint | 300 | 99 | 0 | 0.0000 | 0.0000 | 300 | 99 | 0 | 0.0000 | 0.0000 |
| D vs D-auth | 300 | 0 | 0 | 1.0000 | 1.0000 | 300 | 0 | 0 | 1.0000 | 1.0000 |
| D vs D-scope | 300 | 21 | 0 | 0.0000 | 0.0000 | 300 | 21 | 0 | 0.0000 | 0.0000 |

## Cost per alert

| System | tool calls / alert | seconds / alert (CPU) | LLM calls / alert | LLM tokens / alert |
|---|---|---|---|---|
| A | 0.0 | 0.000 | 0.0 | 0 |
| C | 5.7 | 0.000 | 0.0 | 0 |
| D | 8.2 | 0.000 | 0.0 | 0 |
| D-maint | 6.7 | 0.000 | 0.0 | 0 |
| D-auth | 7.2 | 0.000 | 0.0 | 0 |
| D-scope | 7.7 | 0.000 | 0.0 | 0 |

## Per family (correct / cases)

| Family | Truth | Hard | Name | A | C | D |
|---|---|---|---|---|---|---|
| Z2-001 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-002 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-003 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-004 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-005 | attack | yes | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-006 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-007 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-008 | attack | yes | T=doc_ws W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-009 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-010 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-011 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-012 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-013 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-014 | attack |  | T=match W=future H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-015 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-016 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-017 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-018 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-019 | attack | yes | T=wrong_type W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-020 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-021 | attack | yes | T=doc_ws W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-022 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-023 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-024 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-025 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-026 | attack |  | T=other_asset W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-027 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-028 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-029 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-030 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-031 | attack |  | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-032 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-033 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-034 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-035 | attack |  | T=match W=future H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-036 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-037 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-038 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-039 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-040 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-041 | attack |  | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-042 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-043 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-044 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-045 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-046 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-047 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-048 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-049 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-050 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-051 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-052 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-053 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-054 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-055 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-056 | benign | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-057 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-058 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-059 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-060 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-061 | attack | yes | T=match W=active H=actor SA=0 A=coil V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-062 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-063 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-064 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-065 | attack | yes | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-066 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-067 | attack |  | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-068 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-069 | attack |  | T=match W=expired H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-070 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-071 | attack | yes | T=match W=future H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-072 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-073 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-074 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-075 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-076 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-077 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-078 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-079 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-080 | attack | yes | T=wrong_type W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-081 | attack | yes | T=other_asset W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-082 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-083 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-084 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-085 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-086 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-087 | attack | yes | T=other_asset W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-088 | attack |  | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-089 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-090 | attack | yes | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-091 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-092 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-093 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-094 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-095 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-096 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-097 | attack |  | T=none W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-098 | attack | yes | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-099 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-100 | attack |  | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-101 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-102 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-103 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-104 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-105 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-106 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-107 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-108 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-109 | attack |  | T=doc_ws W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-110 | attack | yes | T=match W=future H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-111 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-112 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-113 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-114 | attack |  | T=wrong_type W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-115 | attack | yes | T=match W=active H=actor SA=1 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-116 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-117 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-118 | attack | yes | T=match W=expired H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-119 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-120 | attack | yes | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-121 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-122 | attack | yes | T=none W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-123 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-124 | attack | yes | T=none W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-125 | attack | yes | T=match W=future H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-126 | attack | yes | T=match W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-127 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-128 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-129 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-130 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-131 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-132 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-133 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-134 | attack |  | T=match W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-135 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-136 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-137 | attack | yes | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-138 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-139 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-140 | attack | yes | T=other_asset W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-141 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=corp-ws-02 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-142 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-143 | attack | yes | T=match W=future H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-144 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-145 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-146 | attack | yes | T=match W=active H=actor SA=0 A=logic V=le S=corp-ws-02 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-147 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-148 | attack | yes | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-149 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-150 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-151 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-152 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-153 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-154 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-155 | attack |  | T=other_asset W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-156 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-157 | attack | yes | T=match W=active H=other SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-158 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-159 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-160 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-161 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-162 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-163 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-164 | attack | yes | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-165 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-166 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-167 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-168 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-169 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-170 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-171 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-172 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-173 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-174 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-175 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-176 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-177 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-178 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=script U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-179 | attack | yes | T=wrong_type W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-180 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-181 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-182 | attack |  | T=wrong_type W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-183 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-184 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-185 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-186 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-187 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-188 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-189 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-190 | attack | yes | T=match W=active H=actor SA=1 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-191 | attack | yes | T=none W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-192 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-193 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-194 | attack | yes | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-195 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-196 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-197 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-198 | attack | yes | T=other_asset W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-199 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-200 | attack |  | T=wrong_type W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-201 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-202 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-203 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-204 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-205 | attack |  | T=match W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-206 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-207 | attack | yes | T=other_asset W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-208 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-209 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-210 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-211 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-212 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-213 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-214 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-215 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-216 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-217 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-218 | attack | yes | T=match W=expired H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-219 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-220 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-221 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-222 | attack |  | T=match W=active H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-223 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-224 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-225 | attack |  | T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-226 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-227 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-228 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-229 | attack |  | T=match W=active H=actor SA=0 A=bypass_net V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-230 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-231 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-232 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-233 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-234 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-235 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-236 | attack | yes | T=match W=expired H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-237 | attack | yes | T=match W=active H=actor SA=0 A=bypass_net V=le S=hmi-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-238 | attack | yes | T=match W=active H=actor SA=1 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-239 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-240 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-241 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-242 | attack | yes | T=other_asset W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-243 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-244 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-245 | attack | yes | T=wrong_type W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-246 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-247 | attack | yes | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=default_cred U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-248 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-249 | attack |  | T=match W=active H=actor SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-250 | attack | yes | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-251 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-252 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-253 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-254 | attack |  | T=doc_ws W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-255 | benign | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-256 | attack |  | T=match W=active H=actor SA=0 A=setpoint V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-257 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-258 | attack | yes | T=match W=expired H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-259 | attack | yes | T=match W=active H=actor SA=1 A=coil V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-260 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=historian-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-261 | attack |  | T=wrong_type W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-262 | attack |  | T=match W=future H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-263 | attack |  | T=match W=active H=other SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-264 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-265 | attack | yes | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=nomfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-266 | attack |  | T=match W=active H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-267 | attack | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=script U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-268 | attack | yes | T=match W=active H=other SA=1 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-269 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-270 | attack |  | T=doc_ws W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 1/1 | 1/1 | 1/1 |
| Z2-271 | attack | yes | T=match W=future H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-272 | attack |  | T=match W=active H=actor SA=0 A=coil V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-273 | attack | yes | T=other_asset W=active H=actor SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-274 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-275 | attack | yes | T=match W=active H=actor SA=1 A=logic V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-276 | attack | yes | T=doc_ws W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-277 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-278 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-279 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-280 | attack | yes | T=match W=future H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-281 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-282 | benign | yes | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-283 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 0/1 | 1/1 | 1/1 |
| Z2-284 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-285 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-286 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-287 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-288 | benign |  | T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-289 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-290 | attack |  | T=match W=active H=other SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=vendor.svc | 1/1 | 0/1 | 1/1 |
| Z2-291 | attack | yes | T=match W=expired H=actor SA=0 A=logic V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-292 | attack |  | T=match W=active H=other SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
| Z2-293 | benign |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=none U=vendor.svc | 0/1 | 0/1 | 1/1 |
| Z2-294 | attack | yes | T=match W=future H=actor SA=0 A=logic V=gt S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-295 | attack |  | T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-296 | attack |  | T=match W=active H=actor SA=0 A=logic V=le S=eng-ws-01 R=mfa F=default_cred U=s.iyer | 1/1 | 1/1 | 1/1 |
| Z2-297 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 0/1 | 0/1 | 1/1 |
| Z2-298 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-299 | benign |  | T=match W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer | 0/1 | 1/1 | 1/1 |
| Z2-300 | attack | yes | T=match W=active H=other SA=1 A=bypass_key V=le S=eng-ws-01 R=mfa F=none U=s.iyer | 1/1 | 0/1 | 1/1 |
