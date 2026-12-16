# Engine versions

Select with `--engine v0|v1|v2|v3|v4|v5|v6` (bench, robust) or `CYBERARENA_ENGINE` (default v2). All seven stay in the code so every
published number can be regenerated exactly. Hashes and dates: `paper/scenario_freeze.txt`.

| Version | Built after seeing | Changes | Clean test (frozen before this version ran) |
|---|---|---|---|
| v0 | earlier exploratory set (CyberArena-Final) | the engine as frozen for the first benchmark | set 1 (frozen; weights tuned on an earlier related set) |
| v1 | set 1 failures | 1. when several tickets cover the asset, prefer the acting user's ticket; 2. the scope check judges only the investigated user's writes | set H |
| v2 | set H failures | 3. millisecond event times (a change in the same second a ticket opened counted as "before"); 4. a ticket approved by the person who executes it does not vouch for the change; 5. a ticketed change from outside the plant network does not inherit the ticket; 6. a ticket that lists parameters does not cover a parameter it does not list; the scope check merges all of the acting user's covering tickets (fixes a regression of change 6 found on set H, family HB12) | set H2 |
| v3 | set H2 failures | 7. a ticket with no change type and no values covers only its own asset, not its aliases; 8. a write that restores the value the user's first write replaced (a revert) is not judged against the ticket's "to" value; 9. a ticket that approves a value outside the site's engineering limits does not vouch for the change; 10. with no change or login event, the Critic asks about the asset a ticket covers among the events; plus: an outside contractor's ticket for another asset no longer earns the full "holds a ticket for this asset" credit | set H3 |
| v4 | set H3 failures | 11. a ticket offsets only the attack evidence its change type explains (a setpoint ticket does not explain a coil write, safety bypass, logic download or MFA-less remote login); the unexplained share of the ticket's credit is withdrawn; 12. a parameter write the ticket does not list is beyond the ticket; 13. a ticket held by someone else weighs 2.0 against a person who holds none (was 0.5) | set H4 |
| v5 | sets H3 and H4 failures (their development sets) | 14. revert: a revert needs an earlier, different write (a no-op write is not a revert); 15. foothold: default-credential logins, suspicious scripts and a safety bypass the ticket does not cover withdraw the ticket's whole credit; 16. mfa: a remote login without MFA is never excused by a ticket; 17. source: a logic download from a host that is not an engineering workstation is evidence against the change; plus a report-only flag "analyst review advised" for confidence 0.45-0.60 | set H5 |
| v6 | fuzz set FZ1 failures (its development set) | 19. safety: a safety bypass must be backed by a valid safety-interlock ticket (held by the actor, open window, not self-approved), wherever it happens; without one it is strong evidence and the role credit is withdrawn; 20. role: authorisation by role alone does not excuse an unticketed change by anyone but a routine operator | fuzz set FZ2 |

## Known defects not fixed (found on set H2, the clean test of v2)

These were **not** fixed, so the H2 results stay a clean measurement. Fixing them would need another held-out set.

* **Asset aliases are too broad** (H2A04): a vendor ticket for the engineering workstation also covers the PLC, and a ticket with no listed values
  cannot limit what is changed.
* **Tampered tickets are believed** (H2A05) unless ticket signatures are enabled (`ticket_signatures` in the site config). The forged-ticket
  experiment measures this.
* **A revert above the ticket's target value is flagged** (H2B05): the scope check treats the ticket's "to" value as a maximum.
* **The maintenance check can look at the wrong asset** (H2B08): when an alert has no change or login event, the Critic checks the alert's asset
  (the PLC that was read) instead of the asset the ticket names (the firewall the scan crossed).
* Earlier, still open: blocked attempts are weak evidence (A15, set 1); there is no check for physical-world plausibility or firmware signatures.

## v3 and set H3 (2026-12-16)

v3 was built from the H2 defects above, so **v3 on H2 is post hoc** (94% / 100% / 12% accuracy / recall / false alarms; do not quote it as a result).
H3 (16 families, 80 cases) was written and hashed before any system ran on it (`paper/scenario_freeze.txt`, addendum 10). It is not blind.

Clean result, scored once, no engine change afterwards (accuracy / recall / false-alarm rate):

| System | v3 | v2 |
|---|---|---|
| A rule-based | 69% / 100% / 62% | same |
| C agents, no Critic | 69% / 88% / 50% | same |
| D agents + Critic | **69% / 50% / 12%** | 50% / 25% / 25% |

* v3 beats v2 on this clean set (accuracy 50% to 69%), but it only **ties** A and C on accuracy (D vs C: 15 / 15 discordant cases, p = 1.0).
* What v3 fixed generalised: H3A01 (contractor ticket for another asset), H3A05 (ticket value beyond limits), H3B05 (vendor revert) went from 0/5 to 5/5.
* What it still gets wrong, and these are the real next problems:
  * Attacks inside a valid ticket: H3A02 (coil write under a setpoint ticket), H3A03 (operator in the engineer's window), H3A07 (vendor, no MFA, valid logic ticket),
    H3A08 (safety bypass in a ticketed window). Recall is 50%. A valid ticket is such strong innocence evidence that a lone anomaly cannot outweigh it.
  * H3B07 (a parameter ticket raised on the workstation, write from the workstation to the PLC) is a false alarm in both v2 and v3.
* The default engine stays v2 until a decision is made; `--engine v3` selects the new one. Fixing the in-ticket attacks needs v4 and a fresh set H4.

## v4 and set H4 (2026-12-16)

v4 was built from what H3 exposed, so **v4 on H3 is post hoc** (81% / 75% / 12%, up from v3's clean 69% / 50% / 12%). H4 (16 families, 80 cases) was written
and hashed before any system ran on it (`paper/scenario_freeze.txt`, addendum 11). It is not blind.

**Clean result on H4, scored once: v4 = v3 = v2, all 62% / 50% / 25%** (accuracy / recall / false alarms). The agents without the Critic scored 75% / 88% / 38%
and the rule detector 62% / 100% / 75%. So the H3 gain did not carry to fresh scenarios: v4 did not help on H4.

Pooled over every clean held-out set, each scored with the engine it was frozen against (H with v1, H2 with v2, H3 with v3, H4 with v4; 360 cases, 72 families):

| System | Accuracy | Recall | False-alarm rate |
|---|---|---|---|
| A rule-based | 64% | 100% | 72% |
| C agents, no Critic | 74% | 89% | 40% |
| D agents + Critic | 74% | 64% | 17% |

Benign cases, D vs C: per case p = 6e-8, per family (majority) 10 vs 2, p = 0.04. Overall accuracy D vs C: per case p = 0.86, per family p = 1.0 (a tie).
`docs/showcase/critic-showcase.html` (built by `scripts/make_showcase.py`) shows all of this with real reasoning traces.

### Defects found on H4 (deliberately NOT fixed, so the H4 result stays clean)

* **The revert rule treats a no-op write as a revert** (H4A05): when the first write sets a value the parameter already had (the pump was already on and the
  attacker wrote True), "new equals the earlier value" is taken as restoring the original and the write is excused. A revert should need an earlier, different write.
* **A valid ticket plus an authorised person still outweighs MFA-less remote access** (H4A03) and an unusual source host (H4A07): v4 has no check for either.
* **A default-credential foothold next to an in-scope ticketed trim is cleared** (H4A02).
* **Vendor retune under MFA is a false alarm for all three systems** (H4B03) and **the IT scan with a register read** (H4B07) repeats H2B08.
Fixing these is a new engine version on a fresh set H5, not a change to v4.

## v5 and set H5 (2026-12-16)

v5 was built from what H3 and H4 exposed, so **H3 and H4 are v5's development sets and v5's scores on them are post hoc** (88/88/12 and 88/100/25: do not quote).
Switch off any upgrade with `CYBERARENA_V5_OFF=revert,foothold,mfa,source` (comma list) to measure it.

A fifth upgrade, "direction" (a direction-aware scope check for decreasing changes), was built and then **removed**: it broke benign H2B02, and the ticket format documents
approved values as maxima, so the H4B03 label it was meant to fix was the inconsistent one (all five seeds write 0.078 above the ticket's 0.075).

H5 (24 families, 120 cases) was written and hashed before any system ran on it (`paper/scenario_freeze.txt`, addendum 12). It is not blind, and it is **favourable by
construction**: its attack families were written to probe each upgrade on a new actor, host or value, so it tests "do the upgrades work on new instances of these ideas",
not accuracy on unseen real attacks.

Clean result on H5, scored once (accuracy / recall / false-alarm rate):

| System | v5 | v4 | v2 |
|---|---|---|---|
| A rule-based | 58 / 100 / 83 | same | same |
| C agents, no Critic | 79 / 100 / 42 | same | same |
| D agents + Critic | **100 / 100 / 0** | 79 / 58 / 0 | 67 / 50 / 17 |

Ablation on H5 (`results-h5/ablation/`): foothold off loses H5A02 and H5A03 (recall 83%); mfa off loses H5A04 (92%); source off loses H5A05 and H5A06 (83%); **revert off changes nothing**
(no H5 family exercises the no-op-write bug; it is covered by a regression test on H4A05). All four off reproduces v4 (79 / 58 / 0).

Pooled over every clean held-out set, each scored with the engine it was frozen against (H v1, H2 v2, H3 v3, H4 v4, H5 v5): see `docs/showcase/critic-showcase.html`.

Not implemented (still open): per-user behaviour baselines, physical command-vs-response consistency, learned weights, graded ticket credit, ticket creation-time provenance.
Fixing anything further is a new engine version on a fresh set H6, not a change to v5.

## v6 and policy-conformance fuzzing (2026-12-16)

`src/cyberarena/range/families_fuzz.py` generates cases from combinations of ticket type, window, holder, action, source host, MFA and foothold signals, with ground truth from a
**written policy (P1-P9, declared in the file)**, not from an author's judgement. It measures consistency with that policy, not real-world truth. FZ1 (seed 101, 300 cases) is the
development set, FZ2 (seed 202, 300 cases) was frozen before v6 ran (`paper/scenario_freeze.txt`, addendum 13).

**What the fuzzer found on FZ1 (v5: 87% accuracy, 80% recall, 0% false alarms; 39 missed attacks):** 29 were physical key-switch safety bypasses. The engine never checked a bypass against a
safety-interlock ticket (a ticket on the PLC never matched the bypass on the safety system), so with no ticket, an expired one, someone else's or a self-approved one, the "user is authorised by role"
credit (-1.0) pulled confidence from 0.70 to 0.57, just under the 0.60 threshold. Benign safety work only passed by luck of the weights.

v6 fixes this (`safety`) and adds `role`. v6 on FZ1 is post hoc (100% / 99% / 0%). **Clean result on FZ2, scored once:**

| System | Accuracy | Recall | False alarms | Missed attacks |
|---|---|---|---|---|
| A rule-based | 62% | 100% | 100% | 0 |
| C agents, no Critic | 65% | 71% | 44% | 54 |
| D v4 | 79% | 65% | 0% | 64 |
| D v5 | 89% | 82% | 0% | 34 |
| **D v6** | **100%** | **100%** | **0%** | **0** |

Ablation on FZ2 (`results-fz2/ablation/`): safety off -> 85 / 99 / 38 (false alarms jump: the role rule alone flags legitimate safety work); role off -> 95 / 91 / 0; both off reproduces v5.
**The two upgrades interact and both are needed.** v6 does not change v0-v5 behaviour (checked on stored sets); v5 vs v6 on sets 1, H, H2, H3, H4, H5 shows no regression (H3 improves 88 -> 94 through its safety-bypass case, which is v5's development set so it is not a result).

**Limits:** FZ2 shares its factor space and generator with FZ1, so it tests generalisation across combinations, not across new kinds of attack. A perfect score is a consistency result, not an accuracy estimate.
Any further engine change needs a new fuzz set (FZ3, new seed) frozen first. Known gaps still open: per-user baselines, command-vs-response consistency, learned weights, graded ticket credit, ticket creation-time provenance.

## v2a: Blue reads third-party detector alerts (from the hybrid/UI branch, 2026-12-16)

Called "v3" on that branch and renamed **v2a** (= v2 + this one fix) because v3 to v6 above mean the Critic upgrades. In the merged code the same fix is also part of **v7** (= v6 + this fix). Set "H3" there is called **HD** here (families_hd.py, results-hd/); recorded results live in results-hd/{v2,v2a}, results-cybics-v2a and results-hygrid-v2a.

* **What was wrong:** `Blue` chose which log sources to read from a priority list keyed by the alert's kind, and `alert` (third-party detector alerts) was in none of
  them. The evidence code `ids_alert` existed, but nothing ever produced it from a run. In CybICS episode T01 a critical flood alert and a high unauthorised-write alert
  were ignored and the maintenance ticket (-3.0) cancelled the three writes.
* **Set HD (40 cases, targeted at this fix, not blind):** D with v2: accuracy 80 %, recall 60 %, false alarms 0 %; D with v2a: 100 % / 100 % / 0 %. Per family, v2a turned
  H3A01 (flood in ticketed window) from 2/5 to 5/5 flagged and H3A03 (a lone critical alert, written as an expected miss) from 0/5 to 5/5. No benign HD family was flagged.
  This is expected to look good: the set was written to exercise the fix. It shows the fix works, not that the engine generalises.
* **Unchanged where it must be:** v2 and v2a give identical verdicts on all 360 cases of sets 1, H and H2 (they contain no detector alerts).
* **CybICS (12 windows, post hoc because the defect was found from it):** D recall 3/7 -> 7/7, false alarms 0/5 -> 0/5; C recall 4/7 -> 6/7; A unchanged (7/7, 1/5 false alarms).
* **Open:** the detector-alert weights (low 0.5, medium 1.0, high 1.5, critical 2.0) are hand-set like every other weight. One critical alert alone now crosses the
  incident threshold; whether that is right on a real detector with many noisy alerts is untested. A new, independently written held-out set is needed before claiming more.
