# Engine versions

Select with `--engine v0|v1|v2` (bench, robust) or `CYBERARENA_ENGINE` (default v2). All three stay in the code so every
published number can be regenerated exactly. Hashes and dates: `paper/scenario_freeze.txt`.

| Version | Built after seeing | Changes | Clean test (frozen before this version ran) |
|---|---|---|---|
| v0 | earlier exploratory set (CyberArena-Final) | the engine as frozen for the first benchmark | set 1 (frozen; weights tuned on an earlier related set) |
| v1 | set 1 failures | 1. when several tickets cover the asset, prefer the acting user's ticket; 2. the scope check judges only the investigated user's writes | set H |
| v2 | set H failures | 3. millisecond event times (a change in the same second a ticket opened counted as "before"); 4. a ticket approved by the person who executes it does not vouch for the change; 5. a ticketed change from outside the plant network does not inherit the ticket; 6. a ticket that lists parameters does not cover a parameter it does not list; the scope check merges all of the acting user's covering tickets (fixes a regression of change 6 found on set H, family HB12) | set H2 |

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
