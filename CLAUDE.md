# CyberArena — context for the next Claude session

You are continuing a student research project (RVCE, 5th-semester Experiential Learning, industrial cybersecurity, SDG 9). Read this
file first, then `README.md`, `docs/HANDOFF.md`, `docs/LIMITATIONS.md`, `docs/BENCHMARK.md`, and `paper/scenario_freeze.txt`. Everything
needed to continue is in this repository and in those files.

## READ THIS FIRST: the Critic has been upgraded to engine v6, and merged with the hybrid/UI work as engine v7. Use v7.

**After the merge (2026-12-16):** v7 = v6 + Blue reads third-party detector alerts (the fix from the hybrid/UI branch, which called it "v3"; here it is v2a/v7). The website and `cyberarena demo up` run v7. Our detector-alert set is HD (was "H3"). Scores for v2, v2a, v6, v7 on every set: results-merge/comparison.md. LangGraph hybrid, the rebuilt four-page website, live scenarios, real-recording replay and the OpenPLC controller source are all in this branch: see docs/INDEX.md and docs/HYBRID.md. Everything below this block is critic-v6's own text and still applies, with v7 in place of v6.

This branch (`critic-v6`) carries a much stronger Critic than the one described in older docs. **For all new work and testing, select engine v6** (v6 includes everything in v5):

```powershell
$env:CYBERARENA_ENGINE = "v6"          # services and `cyberarena triage` read this when they start
cyberarena demo up                      # restart the services after setting it; the engine is fixed per process
cyberarena bench --out results-x --set h5 --engine v6 --seeds 1 2 3 4 5 --systems A C D
```

The code default is still `v2` on purpose (every published number and the verified demo use it). Never assume the default is v6: set it, and say which engine you used.

### How the Critic evolved (all versions stay in the code so every number can be regenerated)

| Engine | Built from | What it added |
|---|---|---|
| v0 | first benchmark | the Critic as first frozen: ticket, authorisation and scope checks |
| v1 | set 1 failures | prefer the acting user's ticket; judge only that user's writes |
| v2 | set H failures | millisecond times; self-approved tickets and ticketed changes from outside the network do not vouch; unlisted parameters are out of scope |
| v3 | set H2 failures | documentation tickets do not reach other assets; genuine reverts allowed; tickets approving values beyond engineering limits do not vouch; check the asset a ticket covers; contractor ticket for another asset earns no credit |
| v4 | set H3 failures | **a ticket explains only what it covers**: the ticket's credit is withdrawn in proportion to evidence its change type cannot explain; any parameter the ticket does not list is out of scope; "ticket held by someone else" weighs 2.0 |
| **v5** | sets H3 and H4 failures | four switchable upgrades: **revert** (a revert needs an earlier, different write; a no-op write is not one), **foothold** (default-credential login, suspicious script, or a safety bypass the ticket does not cover withdraws the ticket's whole credit), **mfa** (a remote login without MFA is never excused by a ticket), **source** (a logic download from a host that is not an engineering workstation counts against the change); plus a report-only "analyst review advised" flag at confidence 0.45 to 0.60 |
| **v6** | fuzz set FZ1 failures | **safety** (a safety bypass needs a valid safety-interlock ticket held by the actor, open window, not self-approved, wherever it happens; otherwise it is strong evidence and the role credit is withdrawn), **role** (authorisation by role alone does not excuse an unticketed change by anyone but a routine operator). Switch off with `CYBERARENA_V6_OFF=safety,role`. The two interact: role alone breaks legitimate safety work, so keep both. |

Switch off any v5 upgrade for an ablation: `CYBERARENA_V5_OFF=revert,foothold,mfa,source` (any comma list); v6 upgrades: `CYBERARENA_V6_OFF=safety,role`. Details: `docs/CHANGELOG-ENGINE.md`.

### What v5 achieved, and exactly how far to trust it

- **Clean held-out set H5** (24 families, 120 cases, hashed in `paper/scenario_freeze.txt` addendum 12 BEFORE it was scored): D (agents + Critic) **100% accuracy / 100% recall / 0% false alarms**,
  against 79 / 100 / 42 for the same agents without the Critic, 58 / 100 / 83 for the rule-based detector, and 79 / 58 / 0 for v4.
- The ablation (`results-h5/ablation/`) shows foothold, mfa and source each fix exactly the families built to test them. **revert changed nothing on H5** (no family exercises it); a regression test covers it on a set-H4 case.
- **H5 is favourable by construction.** It was written by the same author as the upgrades, not blind, and its attack families probe each upgrade. It shows the upgrades work on new instances of those ideas. It is **not** an estimate of accuracy on unseen real attacks. Never describe 100% as "the Critic's accuracy".
- **Policy-conformance fuzzing** (`src/cyberarena/range/families_fuzz.py`): cases generated from combinations of ticket type, window, holder, action, source host, MFA and foothold signals, with ground truth from a WRITTEN policy (P1-P9 in the file),
  not from an author's judgement. It found a real defect: key-switch safety bypasses were never checked against a safety-interlock ticket (v6 `safety`). On the clean frozen test set **FZ2 (300 cases) v6 scored 100% / 100% / 0%**, v5 89 / 82 / 0, v4 79 / 65 / 0,
  agents without Critic 65 / 71 / 44, rule-based 62 / 100 / 100. FZ1 is v6's development set (post hoc: do not quote). **This is a consistency result with the written policy, not real-world accuracy**: the policy is ours, and FZ2 shares FZ1's factor space.
  Both v6 upgrades are needed (ablation in `results-fz2/ablation/`).
- **Sets H3 and H4 are v5's DEVELOPMENT sets.** Do not quote v5's scores on them (88/88/12 and 88/100/25) as results.
- Pooled over all clean held-out sets (each scored with the engine it was frozen against), see `docs/showcase/critic-showcase.html` (rebuild: `python scripts/make_showcase.py`). The honest pooled picture before H5 was:
  the Critic cuts false alarms sharply (72% rule-based, 40% without Critic, 17% with) at a recall cost (89% to 64%); accuracy was a tie with the no-Critic agents.
- Earlier warning that still applies: v4 scored 81% on H3 (its source) but only 62% on fresh H4, the same as v3. Gains on the set an upgrade came from are partly fit to it. That is why every claim needs a set frozen before the engine ran.

### Rules for changing the engine (non-negotiable)

1. **Never tune on a set you have scored and then quote that score.** Look at failures on development sets (H3, H4, H5, FZ1, and now FZ2) to design a change; then write a NEW set (H6, or a new fuzz seed FZ3) and freeze its hash in `paper/scenario_freeze.txt` BEFORE any system runs on it.
2. A new engine version is a new `vN` gated by `version.vN()`; never edit v0 to v5 behaviour. After any change re-run v0 to v5 on a stored set and confirm verdicts are identical to the stored `results-*/` (ignore the `seconds` column).
3. Label scenarios consistently: ticket "approved values" are documented as **maxima** (a benign write never exceeds its ticket value). H4B03 broke this and is documented as inconsistent.
4. Report failures. Known open problems are listed in `docs/CHANGELOG-ENGINE.md` (per-user baselines, command-vs-response consistency, learned weights, graded ticket credit, ticket creation-time provenance).
5. Keep it read-only. No write tool, a test enforces it.

### Commands you will use

```powershell
.\.venv\Scripts\python -m pytest -q                                   # 109 tests; v5 and v6 tests are in tests/test_versions.py
cyberarena range --seed 1 --out results-h6/cases --set h6 generate      # after adding families_h6.py and registering "h6" in range/generate.py, cli.py, range/cli.py
cyberarena bench --out results-h6/v5 --cases results-h6/cases --set h6 --engine v5 --seeds 1 2 3 4 5 --systems A C D
python scripts/make_showcase.py                                          # rebuild the one-page results/traces page
```

### For the live-PLC integration

Your job is to feed real PLC logs and tickets through the adapters and run the investigation with `CYBERARENA_ENGINE=v6`. Do not change the engine to make live results look better; record the live
run, label it honestly (synthetic tickets if tickets are synthetic, as CybICS did), and report what the Critic got wrong. The bundle format and connectors are in `src/cyberarena/bundle.py`
and `src/cyberarena/connectors/`.

### What is left to do (in priority order)

1. **Literature review (nobody has done it yet; do it first, with web search).** We have NOT surveyed prior work, so we must not claim "novel", "best" or "state of the art" anywhere (the guide will ask). Write `paper/RELATED_WORK.md`.
   Rules: only cite sources you actually opened and read; record title, authors, year, venue, URL or DOI and the date you read it; never invent a citation, a number or a quote (the paper draft deliberately contains none); say "could not verify" when you could not.
   Research questions, each answered with sources plus one honest sentence on how our work differs or overlaps:
   - Alert triage and false-positive reduction for industrial control systems (ICS/OT) intrusion detection. What do published and commercial approaches report, and on what data?
   - Using change tickets, maintenance windows or CMDB/CMMS context to explain or suppress security alerts (change-management-aware detection). Is a "Critic that checks authorisation and ticket scope" already published?
   - LLM-agent and multi-agent systems for SOC/security triage (including "critic", "debate" or "verifier" patterns), and how they are evaluated.
   - Public ICS benchmarks and datasets that could host a head-to-head: HAI, SWaT/WADI, CybICS, HyGrid-ICS, KIT S7 (Zenodo 15373938), Morris power-system, ICS-specific Zeek/Modbus datasets. Which have tickets or change records? (Few do.)
   - Standards: MITRE ATT&CK for ICS, IEC 62443 (change management, remote access, safety), NIST SP 800-82. Which of our nine policy rules (P1-P9 in `families_fuzz.py`) map to a control?
   - Evaluation methodology: held-out sets, pre-registration, property-based or policy-conformance testing for security tools, over-fitting to benchmark authors' scenarios.
   - Head-to-head candidates: list any open-source or published method we could actually run on our bundles. If none can run, say so; do not compare against numbers from different data.
   Then update the claims in `docs/PRESENTATION.md` and `paper/PAPER_DRAFT.md` only as far as the survey supports.
2. **A blind scenario set** written by someone outside the team (mentor or a student who has not seen the engine). Freeze its hash before scoring. This is the single strongest credibility upgrade.
3. **Live-PLC / testbed data** from the teammate's integration, scored with `CYBERARENA_ENGINE=v6`, labelled honestly (synthetic tickets declared synthetic). Also the KIT S7 connector (`src/cyberarena/connectors/`).
4. **Finish the single-LLM comparison** on sets 1 and H with a working key (Groq free tier stalls), including a hybrid (our evidence checks feeding an LLM).
5. **Next engine version (v7)** only with a fresh frozen set (H6 or fuzz seed FZ3). Open ideas: per-user/host behaviour baselines, command-vs-response consistency, graded ticket credit, ticket creation-time provenance, learned weights fitted on a development split, "needs analyst" as a scored third outcome, adversarial search with the Red agent.
6. **Paper**: Related Work (item 1), pick figures, choose a venue (workshop or short paper), keep the honesty rules. **Licence and IP**: still a placeholder; decide with the mentor and credit the teammate whose KPI-main work the simulated plant came from.

---

## What the project is

A **read-only alert-triage assistant for industrial control networks**. An alert comes in; agents investigate; a report goes to a human
who approves it. It never changes anything in the plant.

- **Blue** gathers weighted evidence from logs.
- **Critic** (the novelty) challenges Blue by checking the change ticket, the person's authorisation, and whether the change stayed within
  what the ticket approved. Approved maintenance that looks like an attack gets cleared; abuse of a ticket does not.
- **Forensics** builds an evidence-linked timeline.
- The verdict comes from a transparent weighted-evidence model (`core/evidence.py`), **not** from an LLM. An LLM is optional and only narrates.

## Repository layout

```
src/cyberarena/core        schema, site (YAML config), normalise, gateway (read-only, audited), evidence, investigate, systems, engine, report, llm, version
src/cyberarena/adapters    csvjson, syslog, zeek, tickets  (turn real logs/tickets into canonical events)
src/cyberarena/range       the Kaveri simulated plant + families.py / families_h.py / families_h2.py / families_h3.py / families_h4.py / families_h5.py (120 scenario families, 5 held-out sets)
src/cyberarena/bundle.py   the "benchmark bundle" format: any external source plugs in through a small connector
src/cyberarena/connectors  cybics.py, hygrid.py  (external testbed / dataset -> bundle)
src/cyberarena/bench       runner, stats, report, summary, robustness, hai, retry_llm
src/cyberarena/integrity   audit log (ML-DSA-65 signed) + signed tickets   (teammate's work)
src/cyberarena/agentsvc    the two-service split: plant + agent, Red agent, web scanner   (teammate's work)
web-plant / web-agent      the two React consoles
scripts/                   reproduce_all.ps1, run_llm_baselines.ps1, cybics/ (recorder, label.py)
docs/                      ADAPTERS, CONFIG, BENCHMARK, LIMITATIONS, CHANGELOG-ENGINE, DEMO, PRESENTATION, showcase/ (one-page results), CYBICS, OPENPLC, HANDOFF, PAPER_OUTLINE, AUDIT, TICKETS, SITES
paper/                     PAPER_DRAFT.md, scenario_freeze.txt (hashes + dated log of what was seen before each run)
results* / bundles/        generated; RESULTS.md and results-dashboard/index.html collect everything
external/                  git-ignored: downloaded datasets (HyGrid-ICS). external-testbeds/ (sibling, outside repo): the CybICS clone
```

## How to run (Windows, Git Bash + the project venv)

```bash
python -m venv .venv && ./.venv/Scripts/python -m pip install -e ".[all]"
./.venv/Scripts/python -m pytest -q                 # all tests pass (macOS/Linux: .venv/bin/...; on Python 3.14 use PYTHONPATH=src)
./.venv/Scripts/cyberarena demo up                  # start plant+agent+2 consoles; then: cyberarena demo check
./.venv/Scripts/cyberarena bench --out results --seeds 1 2 3 4 5 --systems A C D   # the range benchmark (default engine v2; add --engine v5)
./.venv/Scripts/cyberarena summary                  # regenerate RESULTS.md + results-dashboard/index.html
pwsh scripts/reproduce_all.ps1                       # regenerate every table/figure from fixed seeds
```

Docker is verified: `docker compose -f docker-compose.sites.yml up -d --build`, then
`cyberarena demo check --agent-plant-url http://plant-api:8000`.

## Update 2026-12-16 (supersedes anything below that says otherwise)

The website was rebuilt for non-specialists (4 pages; `web-agent/src/pages/`) and can run any of the plant's 18 scenarios and switch the controller (built-in / real OpenPLC) live via `/agent/demo/*`. Read docs/INDEX.md (repo map) and docs/HANDOFF.md "Update 2026-12-16" (gotchas) first. Since the notes below: engine **v3** is the default (Blue now reads detector alerts; fixes the
CybICS ticketed-window miss; set H3 written to exercise it, not blind); the agent console has Triage, Sources and Replay screens and links to the Digital twin and Results pages
(all on :5192); a **real OpenPLC v3 controller** is a verified, selectable source (`scripts/openplc_testbed.sh`, `demo up --plc openplc`), with a live-physics comparison against the
built-in PLC (`scripts/compare_plc.py`); learned weights did worse than hand-tuned (kept as a negative result); KIT S7 data judged a poor fit. 89 tests pass. Still open: IDS/LLM baseline
comparison, standards export (STIX / IEC 62443), a blind scenario set, a real-plant pilot. The honesty rules below still apply unchanged.

## State at handoff (all verified by running, 2026-12-10)

- **Range benchmark**, engines v0/v1/v2, held-out sets H and H2, ablations, robustness (weights, ticket quality, forged tickets). Clean
  held-out headline: the Critic cuts false alarms 37%→15% but recall 90%→75%; overall accuracy difference not significant.
- **Single-LLM baselines** (Groq gpt-oss-120b): only clean set H2 (32 cases) finished — D ties E (p=1.0). Sets 1 and H stalled on the free tier.
- **HyGrid-ICS** public dataset (Zeek logs): A=C=D, 26/29 attacks, 0 false alarms — reflects the dataset (pure-polling normal), no tickets.
- **CybICS** third-party testbed: a real recorded run, 12 windows. The Critic clears the authorised maintenance change that A and C
  false-alarm on (0% vs 20%), but is fooled by an attack hidden in a ticketed window; agents under-weight lone scan alerts. n=12, indicative.
- Docker image + 4-container compose verified. One-command demo passes its pre-flight under v2, v5 and v6 (checked 2026-12-16). 109 tests pass.

## Honesty rules the team set — KEEP THESE

- Do **not** claim the agents beat a strong single LLM given the same records: so far it is a **tie**.
- Do **not** claim live-plant validation: there is none. Status is "validated on a simulated range + public data + a third-party testbed, ready for a pilot".
- Report failures and unflattering numbers (the ticket-abuse failure, missed scans, the small n).
- The evidence weights are hand-tuned and the scenarios were written by the team (not blind). `paper/scenario_freeze.txt` logs hashes and
  what was seen before each run. If you change the engine after seeing a set's failures, that set's score for that version is **post hoc** —
  freeze a new held-out set before claiming generalisation.
- External datasets have **no change tickets**: they test the pipeline and portability, not the Critic (CybICS uses clearly-labelled *synthetic* tickets).
- Keep the engine read-only: there is no write tool and a test enforces it. Don't add one.

## Open items / good next steps

1. Finish the single-LLM comparison on sets 1 and H (needs a paid/working LLM key; Groq free tier stalls at 8k tokens/min).
2. A **blind** scenario set written by someone outside the team — the strongest answer to "you wrote your own tests".
3. More external sources via connectors: KIT S7 (Zenodo 15373938, CC BY 4.0, PLC syslog with old/new values — closest real-data match) is next best.
4. Further Critic upgrades (per-user baselines, command-vs-response consistency, learned weights, graded ticket credit) only as a new engine version (v6) with a fresh held-out set H6. A blind scenario set written by someone outside the team comes first in value.
5. Paper: write **Related Work** with verified citations (the draft invents none), pick figures, choose a venue (workshop/short paper is realistic).
6. Licence and IP: still a placeholder — decide a licence and check IP/publication rules with the mentor. The simulated plant (`range/kaveri/`)
   originates from a teammate's "KPI-main"; credit them.

## Conventions

- Commits in this history were authored as the project owner (Mayur), with no AI co-author trailer. The new owner should use their own identity;
  follow whatever attribution rule your session is given.
- Prefer small, verified steps: run things before claiming they work; say what you ran and what you did not.
```
This branch is `critic-v6` (cut from `critic-v5`, which was cut from `phase-3`). The earlier prototype (a small Phase-1 app) is in history; `main` holds the first CyberArena commit.
```
