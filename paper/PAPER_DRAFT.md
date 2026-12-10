# Ticket-Aware Critique for Alert Triage in Industrial Control Networks: A Read-Only Multi-Agent Assistant and a Staged Held-Out Benchmark

*Draft. Numbers are the measured ones from RESULTS.md. Citations are marked [cite] and must be added and verified by the authors; none are invented here.
Licence of the code and the authorship/acknowledgement of contributors (including the author of the simulated plant) must be settled before submission.*

## Abstract

Security alerts in industrial control systems (ICS) are frequently caused by approved maintenance: an engineer changing a setpoint or downloading
logic under a work order looks, to a signature or anomaly rule, exactly like an attacker doing the same. We present CyberArena, a read-only alert-triage
assistant in which an evidence-gathering agent (Blue) is challenged by a Critic that checks change tickets, user authorisation and change scope before
a verdict is issued; verdicts come from a transparent weighted-evidence model rather than free-text generation, and every tool call is audited. We
evaluate on a simulated plant with three scenario sets written and frozen at different times (72 families, 360 cases), which lets us separate
post-hoc from held-out results. On 200 held-out cases, the Critic reduces the false-alarm rate from 37 % to 15 % relative to the same agents without it
(p = 0.0001 per case), at the cost of recall (90 % to 75 %, p = 0.017); overall accuracy is not significantly different (80 % vs 76 %). Robustness
experiments show the benefit survives ±50 % perturbation of the hand-set weights on two of three sets but not reliably on the hardest, degrades as
ticket data becomes incomplete, and collapses under forged tickets (recall 94 % to 33 %) unless tickets are cryptographically signed. A single strong LLM (gpt-oss-120b) given the same events, tickets and accounts ties the agents (p = 1.0 on 32 paired held-out cases), at
roughly 1,200 tokens and 13 s per alert versus none and about 1 ms; the agents' advantage is cost, determinism and auditability, not accuracy.
On an independent public dataset (HyGrid-ICS) the pipeline runs unchanged and detects 26 of 29 attacks without false alarms, a result we attribute
to that dataset's pure-polling normal traffic rather than to the Critic. We report every failure mode we found and release the benchmark with its freeze log.

## 1. Introduction

* Alert fatigue in OT security; approved change as a dominant source of false positives [cite: survey / industry report, verified only].
* Analysts resolve such alerts by checking the change-management record, the person, and whether the change matches what was approved.
* Contribution 1: a read-only triage design in which a Critic agent performs these checks through an audited, allow-listed tool gateway, and verdicts come
  from an inspectable evidence model.
* Contribution 2: a staged benchmark: scenario sets frozen (hash-logged) before each engine version is run, so post-hoc fixes and clean results are
  reported separately.
* Contribution 3: robustness analysis (weight sensitivity, ticket quality, forged tickets) and a catalogue of failure modes.
* Scope statement: all ticket-related results are on a simulated range; no live plant was used.

## 2. Related work

To be written by the authors with verified references: ICS intrusion and anomaly detection datasets (e.g. HAI [cite]); alert triage and SOC automation [cite];
LLM agents for security operations [cite]; MITRE ATT&CK for ICS [cite]; change-management and separation-of-duties controls [cite].

## 3. System

* **Canonical event schema and site configuration** (assets, zones, roles, accounts, engineering limits) loaded from YAML; adapters for CSV/JSON/syslog
  logs and CSV/XLSX tickets.
* **Agents.** Blue scores events into weighted evidence; the Critic proposes innocent alternatives (planned maintenance, legitimate remote work, scheduled
  scan) and requests checks (maintenance window, authorisation, change scope); Forensics builds an evidence-linked timeline and graph.
* **Verdict.** confidence = sigmoid((bias + sum of weights) / T), incident if confidence >= 0.6. Weights are hand-set (Section 7).
* **Safety.** One read-only gateway, per-agent allow-lists (the Critic itself has no tools), sandbox scope, full audit log; tamper-evident hash-chained
  investigation log with ML-DSA-65 checkpoints, and optional ML-DSA-65 signed tickets (contributed by a team member).
* **Engine versions.** v0 (frozen), v1 and v2 (fixes found on sets 1 and H; Table 2). An LLM is optional and only narrates.

## 4. Benchmark

* Simulated plant (Purdue 4 to 0; 11 breach points); scenarios run through the plant's own entry points; evidence exported to files; ground truth separate.
* Sets: set 1 (32 families), H (24), H2 (16); 5 seeds each; every set mixes easy and hard families (approved changes that look like attacks, ticket
  abuse, borrowed, expired, stretched or tampered tickets); set H includes 4 incident-inspired families (Oldsmar-, Ukraine-2015-, Triton- and
  Poland-2025-style access patterns; patterns only, not technical replicas).
* Systems A, B, C, D, E and three ablations; Wilson intervals; exact McNemar with Holm correction, per case and per family.

## 5. Results

**Table 1 (clean held-out, 200 cases / 40 families).** A 62 % accuracy (75 % false alarms); C 76 % (37 %); D 80 % (15 %); recall A 100 %, C 90 %, D 75 %.
Per class D vs C: benign 27 vs 5 (p = 0.0001), attack 10 vs 25 (p = 0.017); family level not significant.

**Table 2 (versions).** D accuracy: set 1 v0 96 % (frozen) → v1/v2 99 % (post hoc); set H v0 82 %, v1 83 % (clean) → v2 100 % (post hoc);
set H2 v0/v1 69 %, v2 75 % (clean). Each fix perfects the set it came from; the next unseen set exposes new gaps.

**Table 3 (ablation, set 1, v0).** Removing the maintenance-window check costs the most (recall 99 % → 57 %); the authorisation check mainly controls
false alarms (8 % → 20 % without it); the scope check matters only for over-ticket families.

**Table 4 (single-LLM baselines, clean set H2, 32 paired cases, Groq openai/gpt-oss-120b, temperature 0).** B 50 % accuracy (recall 19 %,
false alarms 19 %); E 75 % (56 %, 6 %); C 81 % (88 %, 25 %); D 75 % (75 %, 25 %). D vs E tie (6/6, p = 1.0); E > B (p = 0.02). Four E calls failed on
rate limits (counted as no alert; excluding them E is 75 % / 60 % / 8 %). Runs on sets 1 and H did not complete on the free tier.

**Table 5 (independent data, HyGrid-ICS, 29 attack / 14 normal windows).** A = C = D: 93 % accuracy, 90 % recall, 0 % false alarms. Normal windows are
empty after baseline profiling (pure polling), so this reflects the dataset; the three missed scans left no log records. No tickets: the Critic is
not exercised.

**Table 6 (independent testbed, CybICS, 12 recorded windows with synthetic maintenance tickets).** A 92 % / recall 100 % / false alarms 20 %;
C 67 % / 57 % / 20 %; D 67 % / 43 % / 0 %. On this third-party testbed the Critic again removes the maintenance false alarm (M01: cleared by D, false-alarmed
by A and C) and is again fooled by an attack staged inside a ticketed window (T01). The agents under-weight isolated detector alerts (scans), lowering
recall. n = 12, indicative only; it shows the pipeline and the Critic behaviour transfer to an independently built testbed.

**Robustness.** Weight perturbation: D > C in 100 % / 99 % / 63 % of draws on sets 1 / H / H2. Ticket quality: false alarms rise toward C's level as tickets
go missing or late; on H2, removing tickets raises D's accuracy. Forged tickets: recall 94 % → 33 %; signatures restore 94 %; a stolen issuer key does not.

**Cost.** C 5.3 and D 7.3 tool calls per alert, about 1 ms of CPU, no LLM tokens.

**Public data.** On one HAI 21.03 file, a simple statistical process-anomaly baseline detects all 5 attack segments with 1-2 % point precision; HAI has no
tickets and does not test the Critic.

## 6. Failure analysis

Expected failures included on purpose and confirmed: a parameter the ticket does not list (fixed in v2), a self-approved ticket (fixed in v2), stolen
credentials inside a valid window (fixed in v2 via external-origin check), a ticket stretched across aliased assets, a tampered ticket, a revert above the
ticket's target value. Unexpected failures found on held-out sets: whole-second timestamp truncation at window boundaries (set H, fixed in v2), checking
the wrong asset for a scan alert (set H2, unfixed). Blocked attempts carry little evidence.

## 7. Threats to validity

* The authors wrote every scenario and hand-tuned the weights; sets are not blind. Mitigated, not removed, by staged freezing and post-hoc labelling.
* The simulator logs exactly the fields the engine reads; real logs are messier. Tickets are assumed to exist in machine-readable form.
* Seeds vary parameters, not structure; family-level tests (n = 16-40) are underpowered.
* Labels reflect our policy (blocked attempts and reconnaissance count as attacks).
* Single LLM provider and model for B and E; free-tier limits restricted them to two seeds of one set (32 cases).
* External datasets (HyGrid-ICS) have no change tickets; they validate the pipeline and portability, not the Critic.
* No live-plant or SOC data; status is "ready for a pilot".

## 8. Conclusion

Ticket-aware critique is a cheap, explainable way to remove most false alarms caused by approved maintenance, but its value is bounded by the
integrity and completeness of the ticket data, and it trades recall for precision. Signed tickets close the forgery gap. A pilot on a plant's historical
alerts and tickets is the necessary next step.

## Reproducibility

`scripts/reproduce_all.ps1` regenerates every table and figure; `paper/scenario_freeze.txt` logs hashes and every result seen before each run.
