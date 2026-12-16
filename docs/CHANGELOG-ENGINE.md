# Engine versions

Select with `--engine v0|v1|v2|v3` (bench, robust) or `CYBERARENA_ENGINE` (default v3). All three stay in the code so every
published number can be regenerated exactly. Hashes and dates: `paper/scenario_freeze.txt`.

| Version | Built after seeing | Changes | Clean test (frozen before this version ran) |
|---|---|---|---|
| v0 | earlier exploratory set (CyberArena-Final) | the engine as frozen for the first benchmark | set 1 (frozen; weights tuned on an earlier related set) |
| v1 | set 1 failures | 1. when several tickets cover the asset, prefer the acting user's ticket; 2. the scope check judges only the investigated user's writes | set H |
| v2 | set H failures | 3. millisecond event times (a change in the same second a ticket opened counted as "before"); 4. a ticket approved by the person who executes it does not vouch for the change; 5. a ticketed change from outside the plant network does not inherit the ticket; 6. a ticket that lists parameters does not cover a parameter it does not list; the scope check merges all of the acting user's covering tickets (fixes a regression of change 6 found on set H, family HB12) | set H2 |
| v3 | the CybICS run (attack in a ticketed window missed) | 7. Blue reads third-party detector alerts (kind `alert`) as evidence; they were missing from the source priority lists, so v0-v2 never scored them | set H3 (8 families, written after the defect was diagnosed: NOT blind, exercises exactly this fix) |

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

## v3 result (2026-12-16)

* **What was wrong:** `Blue` chose which log sources to read from a priority list keyed by the alert's kind, and `alert` (third-party detector alerts) was in none of
  them. The evidence code `ids_alert` existed, but nothing ever produced it from a run. In CybICS episode T01 a critical flood alert and a high unauthorised-write alert
  were ignored and the maintenance ticket (-3.0) cancelled the three writes.
* **Set H3 (40 cases, targeted at this fix, not blind):** D with v2: accuracy 80 %, recall 60 %, false alarms 0 %; D with v3: 100 % / 100 % / 0 %. Per family, v3 turned
  H3A01 (flood in ticketed window) from 2/5 to 5/5 flagged and H3A03 (a lone critical alert, written as an expected miss) from 0/5 to 5/5. No benign H3 family was flagged.
  This is expected to look good: the set was written to exercise the fix. It shows the fix works, not that the engine generalises.
* **Unchanged where it must be:** v2 and v3 give identical verdicts on all 360 cases of sets 1, H and H2 (they contain no detector alerts).
* **CybICS (12 windows, post hoc because the defect was found from it):** D recall 3/7 -> 7/7, false alarms 0/5 -> 0/5; C recall 4/7 -> 6/7; A unchanged (7/7, 1/5 false alarms).
* **Open:** the detector-alert weights (low 0.5, medium 1.0, high 1.5, critical 2.0) are hand-set like every other weight. One critical alert alone now crosses the
  incident threshold; whether that is right on a real detector with many noisy alerts is untested. A new, independently written held-out set is needed before claiming more.
