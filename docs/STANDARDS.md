# How CyberArena lines up with industry standards, and how it is measured

**Read this first.** The mappings below are *the author's reading* of public frameworks, written from knowledge of them. I did **not** have the IEC 62443 text (it is paywalled) and did not re-check every ATT&CK page, so treat every control number as "to be confirmed by someone with the standard in hand" before it goes into a paper. Nothing here is a certification or a compliance claim. Citations are deliberately not invented: the sources are named, not quoted.

## 1. Our policy rules against the frameworks
The nine written rules (P1 to P9, `src/cyberarena/range/families_fuzz.py`) say what a safe change looks like. The engine's evidence is tagged with MITRE ATT&CK for ICS techniques already (`core/evidence.py`).

| Rule | What it checks | MITRE ATT&CK for ICS (in the code) | IEC 62443-3-3 area (author's reading, unverified) | NIST SP 800-82 theme (unverified) |
|---|---|---|---|---|
| P1 | an active ticket covers the asset | T0836 Modify Parameter, T0889 Modify Program | change control and authorization enforcement (SR 2.1) | configuration and change management |
| P2 | the actor is the ticket's holder | T0859 Valid Accounts | identification of users, authorization (SR 1.1, SR 2.1) | access control |
| P3 | the action is covered by the ticket's change type | T0836, T0889, T0845 Program Upload | authorization enforcement (SR 2.1) | change management |
| P4 | the value stays within the approved maximum | T0836 Modify Parameter, T0831 Manipulation of Control | software and information integrity (SR 3.x) | process integrity, safe operating limits |
| P5 | remote sessions use MFA | T0886 Remote Services, T0859 | multifactor authentication for interfaces (SR 1.1 enhancement), untrusted-network access (SR 1.13) | remote access |
| P6 | logic is downloaded only from an engineering workstation | T0889 Modify Program | zone boundary protection and access (SR 5.2, SR 2.1) | network segmentation, engineering workstation hardening |
| P7 | no foothold signs (default credentials, unexpected scripts) | T0859, T0853 Scripting | authenticator management (SR 1.5) | credential hygiene |
| P8 | a person cannot approve their own change | (no technique: a separation-of-duties control) | authorization enforcement, separation of duties (SR 2.1 area) | change management |
| P9 | safety bypass only by the physical key, under a safety ticket | T0880 Loss of Safety | functional safety is covered by IEC 61511 / IEC 61508, not 62443-3-3 | safety systems |

What this table does and does not mean: CyberArena *checks events against these rules after the fact* (alert triage). It does not enforce them, and it implements no 62443 requirement itself. The honest claim is "our rules are in the same spirit as these controls".

## 2. Evaluation practice we follow, and where it falls short
| Practice | Status |
|---|---|
| Held-out sets frozen by hash before scoring | done (`paper/scenario_freeze.txt`); clean sets are labelled, development sets are not quoted as generalisation |
| Policy-conformance testing (cases generated from a written policy) | done (fuzz sets FZ1/FZ2); a consistency check with *our* policy, not real-world accuracy |
| Confidence intervals and paired tests | Wilson 95% intervals; exact McNemar between systems; Holm correction in the main benchmark |
| Standard detection metrics | accuracy, precision, recall, F1, false-alarm rate, Matthews correlation (MCC) |
| Analyst-workload metric | alert reduction versus the rule detector (share of its false alarms removed); review flags raised |
| Cost and latency | seconds per alert, tokens per alert |
| Baselines a practitioner would compare with | rule-based detector (what a SIEM/IDS rule set gives), agents without the Critic, one LLM given the same records |
| Public ICS datasets (HAI, HyGrid-ICS, CybICS testbed, KIT S7) | HyGrid-ICS and CybICS run; HAI downloaded but process-data only; KIT S7 a poor fit. None of them carries change tickets, so they test the pipeline, not the Critic |
| A blind set written by someone outside the team | **not done**; the single strongest credibility step still missing |
| Comparison with a commercial or open-source OT detector (Zeek/Suricata ICS rules, Claroty, Nozomi, Dragos) | **not done**; none can be run on our ticket-based bundles, and we will not quote vendor numbers measured on other data |
| Real-plant pilot | **not done** |

## 3. Results (engine v7, seed 1; `results-dual/report.md`, from `scripts/dual_mode_bench.py`)
Everything runs through the LangGraph graph; "AI off" and "AI on" are its two modes. Single case set per row, small n: read the intervals.

| Set (status) | Rule detector | Agents, no Critic | Agents + Critic | LangGraph, AI off | LangGraph, AI on | One LLM + same records |
|---|---|---|---|---|---|---|
| H5, 24 cases (clean) accuracy / false alarms | 58% / 83% | 79% / 42% | 100% / 0% | 100% / 0% | 100% / 0% | 50% / 8% (recall 8%) |
| FZ2, 300 cases (clean) accuracy / false alarms | 62% / 100% | 65% / 44% | 100% / 0% | 100% / 0% | 100% / 0% | 50% / 8% (recall 24%) |
| HD, 8 cases (purpose-built) | 50% | 62% | 100% | 100% | 100% | 88% |
| MT, 8 cases (free-text work orders, purpose-built) | 50% | 50% | 50% | 50% | **100%** | 62% |

What it shows, and does not:
- **The AI-off graph equals the plain engine on every case** (also tested on 31 stored cases). Turning the AI off costs nothing on the structured sets.
- **The AI helper matters only where tickets are free text** (MT: 50% to 100%). That is the case for keeping it, and it is a small, purpose-built set.
- **Against a rule detector the Critic's gain is large and significant** (H5 McNemar p=0.002; FZ2 p<1e-30). But H5 and FZ2 are *consistency* checks: written by the same author as the engine, H5 probes the upgrades, FZ2 shares FZ1's factor space and policy. This is not accuracy on unseen real attacks.
- **The single-LLM baseline is weak here** (zero-shot, one cheap model, one prompt, one run): it is a "just ask a chatbot" reference, not a tuned system, and it was a large token spender (about 354k tokens for the whole table; at gpt-4.1-mini prices a few tenths of a dollar). A stronger prompt or model could close part of the gap; I did not tune it.
- The AI helper's time is mostly waiting for the model (about 2 s a case on MT); the AI-off graph is about 10 ms.

## 4. Where to go next to be "industry standard"
1. A blind set from a mentor or another student, frozen before scoring.
2. Run an open-source detector (Zeek with an ICS protocol parser, or Suricata ICS rules) on the recorded network captures and score it with the same metrics.
3. Export findings as STIX 2.1 bundles and as a table of IEC 62443 requirements touched, so a SOC can ingest them.
4. A pilot on a real or hardware-in-the-loop plant with real change tickets from a maintenance system.
