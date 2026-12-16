# Learned vs hand-tuned evidence weights

Trained on 160 Set-1 cases, tested on 200 held-out cases (H, H2).

| model | accuracy | recall | false-alarm | AUROC | Brier | ECE |
|---|---|---|---|---|---|---|
| hand-tuned (threshold 0.6) | 80% | 75% | 15% | 0.805 | 0.189 | 0.194 |
| learned (threshold 0.5) | 70% | 75% | 35% | 0.771 | 0.217 | 0.204 |

## Learned weight per evidence code (log-odds)

| code | weight |
|---|---|
| user_unauthorized | +2.50 |
| program_upload | -2.19 |
| maintenance_none | +1.78 |
| plc_logic_change | +1.63 |
| scope_exceeded | +1.35 |
| user_authorized_ticket | -1.34 |
| plc_config_change | +1.23 |
| scope_within | -1.17 |
| user_authorized | +1.06 |
| scan_activity | +0.82 |
| new_network_path | +0.72 |
| safety_bypass | +0.71 |
| internal_enumeration | -0.67 |
| credential_file_access | +0.66 |
| suspicious_process | +0.66 |
| login_anomalous | +0.61 |
| login_external_anomalous | +0.60 |
| default_credentials_login | +0.47 |
| blocked_attempt | +0.35 |
| maintenance_match | +0.35 |
| ticket_not_holder | -0.17 |