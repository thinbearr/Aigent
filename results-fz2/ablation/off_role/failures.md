# Where each system fails

Every misclassified case, by system. 'FN' = missed attack, 'FP' = false alarm.

## D Agents with Critic: 16 of 300 cases wrong

- **Z2-001 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-021 T=doc_ws W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-026 T=other_asset W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-027 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: safety_bypass(+1.5), suspicious_process(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-030 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-093 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-099 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-118 T=match W=expired H=actor SA=1 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-119 T=match W=expired H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-198 T=other_asset W=active H=actor SA=0 A=setpoint V=gt S=hmi-01 R=mfa F=none U=vendor.svc** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-207 T=other_asset W=active H=actor SA=0 A=setpoint V=le S=hmi-01 R=mfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: plc_config_change(+1.5), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-210 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=mfa F=script U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: safety_bypass(+1.5), suspicious_process(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-248 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-267 T=match W=active H=actor SA=0 A=bypass_key V=gt S=eng-ws-01 R=mfa F=script U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: safety_bypass(+1.5), suspicious_process(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
- **Z2-276 T=doc_ws W=active H=actor SA=0 A=logic V=le S=hmi-01 R=mfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.60 - evidence: plc_logic_change(+1.8), maintenance_none(+1.2), user_authorized(-1.0)
- **Z2-295 T=match W=active H=actor SA=0 A=bypass_key V=le S=eng-ws-01 R=nomfa F=none U=s.iyer** (FN, seeds 1; 1 wrong) - confidence 0.57 - evidence: login_external_anomalous(+1.5), safety_bypass(+1.5), maintenance_none(+1.2), user_authorized(-1.0), safety_ticket_valid(-1.5)
