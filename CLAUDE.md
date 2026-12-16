# CyberArena — context for the next Claude session

You are continuing a student research project (RVCE, 5th-semester Experiential Learning, industrial cybersecurity, SDG 9). Read this
file first, then `README.md`, `docs/HANDOFF.md`, `docs/LIMITATIONS.md`, `docs/BENCHMARK.md`, and `paper/scenario_freeze.txt`. Everything
needed to continue is in this repository and in those files.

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
src/cyberarena/range       the Kaveri simulated plant + families.py / families_h.py / families_h2.py (72 scenario families, 3 frozen sets)
src/cyberarena/bundle.py   the "benchmark bundle" format: any external source plugs in through a small connector
src/cyberarena/connectors  cybics.py, hygrid.py  (external testbed / dataset -> bundle)
src/cyberarena/bench       runner, stats, report, summary, robustness, hai, retry_llm
src/cyberarena/integrity   audit log (ML-DSA-65 signed) + signed tickets   (teammate's work)
src/cyberarena/agentsvc    the two-service split: plant + agent, Red agent, web scanner   (teammate's work)
web-plant / web-agent      the two React consoles
scripts/                   reproduce_all.ps1, run_llm_baselines.ps1, cybics/ (recorder, label.py)
docs/                      ADAPTERS, CONFIG, BENCHMARK, LIMITATIONS, CHANGELOG-ENGINE, DEMO, CYBICS, OPENPLC, HANDOFF, PAPER_OUTLINE, AUDIT, TICKETS, SITES
paper/                     PAPER_DRAFT.md, scenario_freeze.txt (hashes + dated log of what was seen before each run)
results* / bundles/        generated; RESULTS.md and results-dashboard/index.html collect everything
external/                  git-ignored: downloaded datasets (HyGrid-ICS). external-testbeds/ (sibling, outside repo): the CybICS clone
```

## How to run (Windows, Git Bash + the project venv)

```bash
python -m venv .venv && ./.venv/Scripts/python -m pip install -e ".[all]"
./.venv/Scripts/python -m pytest -q                 # 89 tests, all pass (macOS/Linux: .venv/bin/...; on Python 3.14 use PYTHONPATH=src)
./.venv/Scripts/cyberarena demo up                  # start plant+agent+2 consoles; then: cyberarena demo check
./.venv/Scripts/cyberarena bench --out results --seeds 1 2 3 4 5 --systems A C D   # the range benchmark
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
- Docker image + 4-container compose verified. 84 tests pass. One-command demo passes its pre-flight.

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
4. Fix the H2-exposed defects listed in `docs/CHANGELOG-ENGINE.md` only as a new engine version with a fresh held-out set (don't overwrite frozen results).
5. Paper: write **Related Work** with verified citations (the draft invents none), pick figures, choose a venue (workshop/short paper is realistic).
6. Licence and IP: still a placeholder — decide a licence and check IP/publication rules with the mentor. The simulated plant (`range/kaveri/`)
   originates from a teammate's "KPI-main"; credit them.

## Conventions

- Commits in this history were authored as the project owner (Mayur), with no AI co-author trailer. The new owner should use their own identity;
  follow whatever attribution rule your session is given.
- Prefer small, verified steps: run things before claiming they work; say what you ran and what you did not.
```
This branch is `phase-3`. The earlier prototype (a small Phase-1 app) is in history; `main` holds the first CyberArena commit.
```
