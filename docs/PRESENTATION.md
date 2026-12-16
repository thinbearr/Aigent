# Final presentation pack (industry experts)

Everything below is taken from `RESULTS.md`, `results-h2/v2/tables.md`, `docs/DEMO.md` and `CLAUDE.md`. Nothing here is new data.
Pre-flight on 2026-12-16: `cyberarena demo up` then `cyberarena demo check` printed **ALL CHECKS PASSED** (10/10).

---------------------------------------------------------------------------------------------------

## 0. The 30-second pitch (memorise this)

"OT security teams drown in alerts, and a big share are approved maintenance that only *looks* like an attack. Today an analyst
checks the change ticket, the person and the value by hand. CyberArena does that check automatically, read-only, and shows its
evidence. Our idea is a **Critic** agent: it does not just score an alert, it argues the innocent explanation and *tests* it against
the ticket, the person's authorisation and the approved value. It clears approved work and still catches ticket abuse."

## 1. What is different (say these four things)

1. **The Critic checks, it doesn't guess.** Three checks: is there a ticket covering this asset and time, is this person authorised,
   did the change stay within the value the ticket approved. A rule-based detector cannot ask those questions.
2. **Read-only by construction.** There is no write tool in the code base and a test enforces it. A human approves every report.
3. **Explainable and cheap.** The verdict is a transparent weighted-evidence score, not an LLM opinion. No tokens, about 1 ms per
   alert, works offline, deterministic, every conclusion cites its evidence and its tool calls. (An LLM is optional and only narrates.)
4. **We report where it fails.** Every number below has its weakness stated. That is deliberate.

## 2. The proof (what we actually measured)

Lead with the **clean held-out** table (frozen before the engine version ran): 200 cases, 40 scenario families.

| System | Accuracy | Recall | False-alarm rate |
|---|---|---|---|
| A rule-based detector | 62% | 100% | **75%** |
| C agents, no Critic | 76% | 90% | 37% |
| D agents + Critic | 80% | 75% | **15%** |

What we can claim:
- The Critic cuts false alarms (75% for the rule detector, 37% without the Critic, 15% with it).
- Per 100 alerts, a rule detector sends 100 to a human (43 false); with the Critic, 51 (9 false). Workload roughly halves.
- Ablation (set H2): switching off the maintenance-window check drops recall to 35%; switching off the authorisation check raises
  false alarms to 50%. So the checks are doing real work, each in a different place.
- Forged tickets: recall falls from 94% to 33%; requiring signed tickets restores 94%. A stolen issuer key defeats it (stated limit).
- Ran unchanged on a public dataset (HyGrid-ICS, 26/29 attacks found, 0 false alarms) and a third-party testbed (CybICS, real recorded run).
- 84 tests pass; one-command demo and the 4-container Docker compose are verified.

## 3. The honest slide (put this on screen; experts respect it)

- **Recall fell** from 90% to 75% when the Critic is on. Overall accuracy (80% vs 76%) is **not** a significant difference.
- **Significance caveat.** The false-alarm drop is significant per case (p = 0.0001), but cases of one family are correlated.
  At family level (the conservative reading) it is p = 0.22, not significant. Say "per case" if you quote the small p-value.
- **On the clean set H2 alone the Critic scored 75% vs 81% for agents without it.** It trades missed attacks for fewer false alarms.
- **A strong single LLM ties** with our agents (gpt-oss-120b, given the same records, p = 1.0; only set H2 completed). We do not claim to beat it.
- **No live-plant validation.** Simulated range + public data + third-party testbed. Status: ready for a pilot.
- Scenarios were written by the team; weights are hand-tuned. We froze every set with a hash (`paper/scenario_freeze.txt`).
- CybICS has only 12 windows. The Critic cleared the authorised change but was **fooled by an attack hidden inside a ticketed window**.

## 4. Live demo order (about 10 minutes)

Full script: `docs/DEMO.md`. Short version:

1. `cyberarena demo up`, `cyberarena demo check` (done already; rerun 30 minutes before). Tabs: agent console 5192, plant console 5191, `results-dashboard/index.html` (offline fallback).
2. **Red breaks in, Blue finds out** (3 min): Connect, Launch attack, Investigate. Point at the confidence meter rising and the Critic challenging each alternative.
3. **The key contrast** (4 min): scenario 7 (approved change) is cleared; 6 (no ticket), 12 (valid ticket, value 93 vs 74 approved) and 13 (someone else's window) are flagged.
   Line: "A rule detector flags all four. Agents without the Critic flag scenario 7 too. The Critic's job is that difference."
   Background activity is random, so say "this is one live run".
4. **Trust features** (2 min): sign tickets, edit one value, verify fails and names the ticket.
5. **Numbers** (2 min): open the results page, clean held-out table only.

If the consoles fail, present from the results page. Never improvise a live fix in front of the experts.

## 5. Walkthrough cases from the real benchmark (set H2, 5 seeds each, correct / cases)

| Case | A rule | C no Critic | D Critic | Why it is a good story |
|---|---|---|---|---|
| H2B02 Vendor logic retune via the portal (benign) | 0/5 | 0/5 | **5/5** | Best example: approved vendor work that both A and C flag; the Critic checks ticket, MFA login and value, and clears it |
| H2B01 Emergency change, ticket raised just before (benign) | 0/5 | 5/5 | 5/5 | Shows the Critic handling emergency tickets |
| H2B07 Vendor migration reading the credentials file (benign) | 0/5 | 5/5 | 5/5 | Scary-looking file read, legitimate under a ticket |
| H2A08 Safety bypass without a ticket (attack) | 5/5 | **0/5** | **5/5** | A case where agents without the Critic **miss** the attack |
| H2A02 Parameter ticket used for a logic change (attack) | 5/5 | 5/5 | 5/5 | Ticket exists but does not cover this change type |
| H2A04 Documentation ticket stretched to the PLC (attack) | 5/5 | 5/5 | **0/5** | **Failure we found:** ticket aliases too broad |
| H2A05 Tampered ticket (attack) | 5/5 | 5/5 | **0/5** | **Failure:** forged ticket believed unless signatures are on |
| H2B05 Ticketed logic change, then revert (benign) | 0/5 | 0/5 | 0/5 | **Failure:** the revert is flagged as exceeding the ticket |

Tell the failures as "what we found and what the next version fixes". The fixes are written down in `docs/CHANGELOG-ENGINE.md`
and are the next engine version, scored on a fresh set, not on this one.

## 6. Likely questions and answers

**Did you write your own tests?**
Yes. We say so on the slide. We froze each scenario set with a hash before running it and kept post-hoc numbers separate
(`paper/scenario_freeze.txt`). The next step is a blind set written by someone outside the team.

**How is this different from asking an LLM?**
We tested exactly that: given the same records, a strong LLM ties with our agents. We don't claim to beat it. Ours costs no tokens,
runs offline in about 1 ms, is deterministic, and cites its evidence and tool calls. The point is that the *check against the ticket*
is the valuable step, and ours does it transparently.

**Does it work on a live plant?**
Not yet. It has run on a simulated plant, a public dataset and a third-party testbed. A teammate is working on live PLC integration;
until a live run exists we say "ready for a pilot".

**Why did recall drop?**
A valid ticket is strong evidence for innocence (a heavy negative weight). That clears real maintenance and also lets some attacks
that hide inside a ticketed window through (we saw this on CybICS). It is the main limitation and the main research direction.

**Are the weights tuned to your tests?**
Hand-tuned, yes. We ran a sensitivity test shaking every weight by +/-50%: the Critic beats agents without it in 100% / 99% of draws on
two sets and 63% on the hardest set (H2). Sets 1 and H are post hoc for v2, so the H2 figure is the honest one.

**Could it change something in the plant?**
No. There is no write tool, a test enforces that, every call is audited, and the audit log is signed and tamper-evident.

**What if the ticket is forged?**
Recall drops from 94% to 33% without signatures. With signed tickets required it returns to 94%. A stolen signing key defeats it.

**What would you do next?**
Fix the four defects found on H2 as a new engine version and score it on a freshly frozen set; add a blind scenario set; add a
per-user behaviour baseline and checks that compare the action against the ticket's expected source host and window; pilot on a plant's
exported historical alerts.

## 7. Do NOT say

- "Our Critic beats an LLM", "outperforms", or "state of the art". It ties.
- "Validated on a real plant" or "production-ready".
- Quote set 1 or the set H results under v2 (100%/100%/0%): those are post hoc, the engine was changed after seeing them.
- The "p = 0.0001" without "per case" and the family-level p = 0.22 next to it.
- v3's score on H2 or v4's score on H3: both are post hoc (the engine was built from those sets' failures). Quote the pooled clean numbers in section 9.

## 9. The upgrades we built (v3 and v4) and what they taught us

Open the one-page showcase: `docs/showcase/critic-showcase.html` (offline; rebuild with `python scripts/make_showcase.py`). It has the pooled numbers,
the workload table, and four real reasoning traces (two wins, one catch the no-Critic agents miss, one failure).

**Pooled over every clean held-out set (360 cases, 72 families; each set scored with the engine it was frozen against):**

| System | Accuracy | Recall | False-alarm rate |
|---|---|---|---|
| Rule-based | 64% | 100% | 72% |
| Agents, no Critic | 74% | 89% | 40% |
| Agents + Critic | 74% | 64% | **17%** |

Say: "The Critic cuts false alarms from 72% (rule-based) and 40% (same agents without it) to 17%. At family level, benign cases: 10 families
better with the Critic, 2 worse, p = 0.04. Accuracy is a tie. The price is recall, 89% to 64%."

**What v3 and v4 taught us (this is the strongest honesty point you have):**
- v3 fixed four defects found on H2. On a fresh set (H3) its Critic scored 69% / 50% / 12% (accuracy / recall / false alarms); three of the fixes generalised.
- v4 ("a ticket explains only what it covers") raised the Critic on H3 to 81% / 75% / 12%, **but H3 was where its failures came from**, so that is post hoc.
  On a fresh set (H4) v4 scored the same as v3: 62% / 50% / 25%. The H3 gain was partly fit to H3.
- That is why we freeze each set before running. Say: "we measured our own over-fitting, and we report it."
- On H4 we also found a bug in our own revert rule by reading a failed trace. We left it unfixed so the H4 number stays clean; it is on the next-version list.

Notes: v3 and v4 are not the default (the demo and all published numbers use v2); select with `--engine v3` / `--engine v4`. H3 and H4 are written by us, not blind.
Do not quote v3 on H2, v4 on H3 or v4 on H2 as results (post hoc).

**Engine v5 (built last):** four upgrades (revert, foothold, MFA, source host) with per-upgrade switches. On the clean set H5 (24 families, frozen before scoring) v5's Critic
scored 100% / 100% / 0% against 79% / 100% / 42% for the same agents without it, and the ablation shows each upgrade fixes the families built to test it.
Say it carefully: "H5 was written to probe each upgrade, so it shows the upgrades work on new instances of those ideas; it is not an accuracy estimate for real attacks."
Do not quote v5 on H3 or H4 (development sets). Select with `CYBERARENA_ENGINE=v5`; v5 is not the default on this branch's demo.

**Engine v6 and policy-conformance fuzzing (the last upgrade):** we wrote the Critic's policy down (nine rules) and generated 300 + 300 cases from combinations nobody wrote by hand, with
ground truth from the written policy. The fuzzer found a real safety gap: key-switch safety bypasses were never checked against a safety-interlock ticket (29 of 39 missed attacks on the development set).
Engine v6 fixes it. On the clean frozen test set FZ2 (300 cases): v6 100% / 100% / 0%, against 89 / 82 / 0 for v5, 79 / 65 / 0 for v4, 65 / 71 / 44 for agents without the Critic and 62 / 100 / 100 for the rule-based detector.
Say it carefully: "this shows the Critic follows its written policy across combinations we did not hand-write, and that the fuzzer finds real defects. It does not show the policy is right in the real world."
Both upgrades are needed (ablation: either one alone breaks something). Do not call it "unprecedented": we have not surveyed the literature.

## 8. Slide outline (about 8 slides)

1. Problem: alerts that are really approved maintenance.
2. Idea: Blue, Critic, Forensics, human approves; read-only.
3. How the Critic checks: ticket, person, scope (one small diagram).
4. Live demo (scenarios 7, 6, 12, 13).
5. Evidence: the clean held-out table and the workload-per-100-alerts table.
6. Honest limits: recall drop, tie with LLM, no live plant, failures we found.
7. Beyond the simulator: HyGrid-ICS, CybICS, live PLC integration in progress.
8. Next steps: fix the defects found on H4 as v5 on a fresh set H5, a blind set, a pilot. Add one slide with the section 9 pooled table and one with the over-fitting story.
