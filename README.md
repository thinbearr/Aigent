# CyberArena

> **If you are an AI assistant (Claude) reading this README to continue the project: read this whole file, then `docs/HANDOFF.md`,
> `docs/LIMITATIONS.md`, `docs/BENCHMARK.md` and `paper/scenario_freeze.txt`. Everything you need to continue is in this repository.**

## Project context (for a new session)

* **Who/why:** a student project (RVCE, 5th-semester Experiential Learning, theme: industrial cybersecurity, SDG 9). The user's goal is a tool real
  people can use on real industrial plants, which also records **paper-grade benchmarks** so they can publish a paper.
* **What it is:** a read-only alert-triage assistant for OT/ICS networks. An alert comes in; agents investigate; a report goes to a human who approves it.
  It never changes anything in the plant.
* **The novelty being tested:** a **Critic** agent that *checks* change tickets, authorisation and change scope, so approved maintenance that looks like an
  attack is cleared, and abuse of a ticket is not. **This claim is shown on a simulated range only.** No live-plant validation exists.
* **History:** this repo replaces an earlier Phase-1 prototype (still in git history of this repo). Other earlier prototypes (a demo integration with a React UI, and
  "ICS-Arena" phases 2-3 with a pure-Python plant simulator and LLM baselines) live only on the user's laptop and are not needed to continue.
* **How to run:** see "Quick start" below. `pip install -e ".[all]"`, `pytest` (25 pass), `cyberarena triage ...`, `cyberarena bench ...`.
* **Rules you must keep (set by the user):** do not claim agents beat a strong single LLM given the same records unless data shows it (earlier exploratory runs
  showed a tie); do not claim live-plant validation; report failures and unflattering numbers; the evidence weights are hand-tuned and the scenarios were written by
  the authors (say so in the paper); HAI is sensor data only and cannot test the Critic; the Docker image and the four-container compose are verified, the OpenPLC control loop is verified but the benchmark was run only on the built-in PLC; the licence and IP/publication rules are an open
  decision for the user and their mentor (remind them). Commit as the user, with no AI co-author trailer.
* **Most valuable next steps:** run systems B and E (single LLM) with a stronger model; fix the two documented engine defects as a versioned change with before/after
  results; add scenarios written blind by someone else; pilot on real exported logs + tickets. Full list: `docs/HANDOFF.md`.

---

A **read-only alert-triage assistant for industrial networks**. An alert comes in; a small team of agents investigates it
and hands a report to a human, who approves it or sends it back. **It never changes anything in the plant.**

* **Blue** gathers evidence from the logs and scores it.
* **Critic** challenges Blue's verdict by *checking*: is there a change ticket, was this person authorised, is the change
  within the value the ticket approved? A "scary" event with a matching ticket is cleared; an event with a ticket that does
  not cover it is not.
* **Forensics** builds the timeline and graph. Every line cites the evidence behind it.
* The verdict comes from a weighted **evidence model**, not from free text. A language model is optional and only rewrites
  narration, so the tool works fully offline.

```
adapters/   real data in      CSV / JSON / JSONL / syslog logs + a tickets spreadsheet (CSV / XLSX)
core/       the engine        canonical schema, site config (YAML), read-only gateway, agents, evidence model
range/      the simulator     the Kaveri plant: breach points, 72 scenario families in 3 frozen sets, hidden ground truth
bench/      the paper         systems A-E, Wilson CIs, McNemar, ablation, figures, one command
```

## Phase 3 at a glance (2026-12-10)

* **Demo in one command (Windows, no Docker):** `cyberarena demo up`, then `cyberarena demo check` must print ALL CHECKS PASSED. Script for the
  external review: [docs/DEMO.md](docs/DEMO.md).
* **All results in one place:** [RESULTS.md](RESULTS.md) and `results-dashboard/index.html` (offline page with every table and figure).
* **Headline (clean held-out, 200 cases, 40 families):** the Critic cuts false alarms from 37 % to 15 % vs the same agents without it (p = 0.0001 per
  case) but lowers recall from 90 % to 75 %; overall accuracy 80 % vs 76 % is not a significant difference. Rule-based detector: 75 % false alarms.
* **Regenerate everything:** `scripts/reproduce_all.ps1` (add `-WithLLM` with an API key in the terminal for the single-LLM baselines).
* **Paper draft:** [paper/PAPER_DRAFT.md](paper/PAPER_DRAFT.md). Freeze log: `paper/scenario_freeze.txt`.
* **Plug in any testbed or dataset:** convert it to a *benchmark bundle* (`cyberarena/bundle.py`) with a small connector, then
  `cyberarena bench --bundle <folder>`. Connectors so far: **HyGrid-ICS** (public Zeek dataset, run) and **CybICS** (third-party testbed,
  recorder + guide ready in [docs/CYBICS.md](docs/CYBICS.md), not yet run). New `ids_alert` event type accepts third-party detector alerts.
* **Single strong LLM vs our agents:** tie on the clean held-out set (gpt-oss-120b given the same records, p = 1.0); our agents use no tokens.

## Live monitoring and owner alerts
The agent can watch the plant's log stream all the time: quiet while things are normal, an automatic investigation when a trigger fires, and a signed message to the owner through n8n (website: the **Live** page). `python scripts/fake_n8n.py` is a no-Docker stand-in for n8n; the real n8n files exist but are untested. See [docs/LIVE.md](docs/LIVE.md).

## Dual mode, benchmarks and standards
Every investigation runs through LangGraph in one of two modes, switched from the top-right button on the website: **AI helper on** (hybrid) or **off** (no API calls; same verdicts on the structured test sets). Results against real-world style baselines: `results-dual/report.md`; how the rules line up with MITRE ATT&CK for ICS, IEC 62443 and NIST 800-82 (and what is not yet done): [docs/STANDARDS.md](docs/STANDARDS.md). Reproduce: `CYBERARENA_ENGINE=v7 python scripts/dual_mode_bench.py --llm-baseline`.

## Run the demo (3 steps)

```bash
scripts/openplc_testbed.sh up   # optional, a real OpenPLC controller in Docker
cyberarena demo up              # plant + agent + website; picks OpenPLC automatically if it is running
# open http://localhost:5192 and press 'Run on the plant'. Script: docs/DEMO.md
```

## Update 2026-12-16 (what changed after phase 3)

* **Merged with the `critic-v6` branch.** Engines: v0 to v2 as published; **v3 to v6** = the Critic upgrades from that branch (a ticket explains only what it covers, foothold, MFA, source host,
  safety-ticket and role checks); **v2a** = v2 plus *Blue reads third-party detector alerts* (our fix from the CybICS miss; called "v3" on the hybrid/UI branch, renamed to avoid the clash);
  **v7** = v6 plus that same alert fix. Our detector-alert test set is **HD** (was "H3"). **The website and demo services run v7**; the library and `cyberarena bench` default is still v2 so
  every published number reproduces (set `CYBERARENA_ENGINE` or `--engine` to change it). Side-by-side scores on every set, with clean vs development sets marked: [results-merge/comparison.md](results-merge/comparison.md);
  details in [docs/CHANGELOG-ENGINE.md](docs/CHANGELOG-ENGINE.md).
* **The website was rebuilt for non-specialists** (http://localhost:5192, four pages in plain English): **See it work** (pick one of 18 scenarios, run it on the live plant from the browser, watch the plant react, see the agent's verdict next to the answer key; or replay a window of a real recorded lab log live), **Check your logs** (upload your own logs and work orders), **Proof** (replays of recorded real-system data, the real-controller comparison, links to the full results and the digital twin) and **How it works**. The old 'probe any backend' screens (web-scanner catalogue, history, Red-agent flow) were removed from the website; their API endpoints remain.
* **Real OpenPLC controller**, switchable **live from the website** (`scripts/openplc_testbed.sh up`; `cyberarena demo up` uses it automatically when it is running, `--plc builtin|openplc` forces one). **Controller comparison** (`scripts/compare_plc.py`):
  live physics, six scenarios, built-in PLC vs OpenPLC. Why it exists: the benchmark generator does not run the physics, so no benchmark case contains an alarm or trip.
* **Negative results, kept on purpose:** learned evidence weights did worse than the hand-tuned ones on held-out data (70 % vs 80 %, `results-learned/`); the KIT S7
  dataset (real PLC data) was tried and judged a poor fit (about 10 minutes of clean data, subtle attacks, no tickets), so no connector was written.
* **AI assistance, never the judge** ([docs/HYBRID.md](docs/HYBRID.md)): an AI that **reads** free-text work orders into limits the engine then checks (messy-ticket set MT: 50 % -> 100 % accuracy, attacks caught 0 % -> 100 %; 0 wrong values on 25 hand-written hold-out tickets), a **review flag** that says when a person should look (only for the reasons that were measured to find errors), and a plain-English summary plus a grounded **Ask why** box (0 invented numbers; an answer that contradicts the verdict is withheld). The earlier LLM *judge* was measured not to help (clean set H2: 75 % -> 71 %) and is off by default. A stronger model did not read tickets better than the cheap default.
* **Not done:** baseline comparison against IDS rules / a plain LLM, standards export (STIX, IEC 62443 mapping), a real-plant pilot, a blind scenario set.

## What has been executed (verified by running)

| item | status |
|---|---|
| `pytest` | **89 passed** (adapters, statistics, read-only gateway, no ground truth in evidence, range twins, PLC bridge client, audit log, signed tickets, web scanner, engine versions, engine v3, upload-triage service) |
| `cyberarena demo up` + `demo check` | **passed** on the dev laptop: plant, Red attack (62 techniques, 11 breaches), Blue/Critic investigation, both consoles |
| Live contrast through the services | scenario 7 and 9 (approved) cleared; 4, 6, 12 (beyond ticket), 13 (borrowed ticket) flagged |
| Set 1 (32 families x 5 seeds) | A, C, D + ablations under engine v0, v1, v2 |
| Held-out set H (24 x 5) and H2 (16 x 5) | A, C, D under v0, v1, v2; each set frozen before its run |
| Robustness | weight sensitivity (100 draws), ticket quality (5 degradations), forged tickets (5 conditions) |
| Systems B, E (single LLM, Groq gpt-oss-120b) | clean set H2 only, seeds 1-2 (32 cases): D and E tie. Sets 1 and H stalled on the free tier |
| HyGrid-ICS public dataset (Zeek, 29 attacks / 14 normal) | A = C = D: 26/29 attacks, 0 false alarms; reflects the dataset (pure-polling normal), no tickets |
| CybICS third-party testbed (real recorded run, 12 windows) | the Critic clears the authorised maintenance change that A and C false-alarm on (0% vs 20%), but is fooled by an attack hidden in a ticketed window; agents under-weight lone scan alerts. Docker verified |
| HAI (one public file, process anomaly only) | all 5 attack segments found, 1-2 % point precision; does not test the Critic |
| Docker image (`Dockerfile`) | **built and run** (verified 2026-12-10 on Docker Desktop 29.10 (Windows 11)): `version` and `triage` on the examples give the same verdicts as the laptop |
| Four-container setup (`docker-compose.sites.yml`: plant API, agent API, both consoles) | **built and run**; `cyberarena demo check --agent-plant-url http://plant-api:8000` passes every step |
| `plc/MixTankControl.st` + the PLC bridge against a **real OpenPLC v3 runtime** (`scripts/openplc_testbed.sh`) | **verified 2026-12-16**: compiles, controls the plant, `demo check` passes with `--plc openplc`. Scenarios compared on both controllers (6, live physics): same verdicts, one divergence (A16). The benchmark itself was run only on the built-in PLC |
| `docker-compose.yml` OpenPLC profile | still untested (use `scripts/openplc_testbed.sh` instead) |
| Engine v7 (critic-v6 Critic + detector-alert reading) | on every stored set it is >= v2 (no regression); clean-set results in results-merge/comparison.md: FZ2 100 / 100 / 0 and H5 100 / 100 / 0 vs v2's 74 / 58 / 0 and 67 / 50 / 17; fixes the CybICS miss (7/7 attacks, v6 alone 3/7). Author-written sets and a written-policy fuzz set: not real-world accuracy |
| Live plant / real SOC logs | **never run** |

Continuing this work (e.g. with Claude)? Start with [docs/HANDOFF.md](docs/HANDOFF.md).

## Status: read this first

* Validated on a **simulated range** (72 scenario families we wrote, in three sets frozen at different times) and one public dataset used for process anomalies only.
* **Not validated on a live plant.** The honest status is *ready for a pilot*, not *proven in production*.
* The evidence weights are hand-tuned and the scenarios were written by the same people. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md)
  and the numbers in [docs/BENCHMARK.md](docs/BENCHMARK.md).
* The Docker image and the four-container compose are verified. The OpenPLC control loop is verified; the OpenPLC compose profile is not.
* **Licence: placeholder.** Decide a licence and check IP / publication rules with your mentor or institution before publishing anything.

## Quick start (no Docker)

```bash
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[all]"

# 1. triage real-format logs with a site config and a tickets sheet
cyberarena triage --events examples/events.csv --tickets examples/tickets.csv --site config/site.example.yaml --out out/

# 2. look at the simulated range and its 32 scenario families
cyberarena range list
cyberarena range serve            # plant UI/API :8000, developer API :8100, Modbus/TCP :5020

# 3. reproduce every benchmark table and figure from scratch (fixed seeds)
cyberarena bench --out results --seeds 1 2 3 4 5 --systems A C D          # add B E with a local LLM, see below

# 4. tests
pytest
```

`triage` prints one line per alert and writes a Markdown + JSON report per alert (evidence table, alternatives tested,
timeline, suggested actions, and an audit of every tool call). A human decides; nothing is executed.

### Using your own plant

1. Copy `config/site.example.yaml` and describe your assets, roles, accounts, engineering limits and "normal" ([docs/CONFIG.md](docs/CONFIG.md)).
2. Export logs as CSV/JSON/syslog and tickets as CSV/XLSX; map your column names and event names ([docs/ADAPTERS.md](docs/ADAPTERS.md)).
3. Run `cyberarena triage ...` on a **copy** of last month's data first, and compare with what your analysts decided.

### Optional language model (offline or cloud)

Nothing needs one. For narration, or for the single-LLM baselines B and E in the benchmark:

```bash
OLLAMA_MODEL=llama3.2:3b cyberarena bench --systems A B E C D --llm-seeds 1 2     # local, offline
# or GROQ_API_KEY / ANTHROPIC_API_KEY / LLM_BASE_URL+LLM_API_KEY+LLM_MODEL
```

Scenario text is sent to whichever provider you configure. Use only synthetic or properly cleared data with cloud models.

## Docker

```bash
docker compose -f docker-compose.sites.yml up -d --build      # plant :8000/:8100, agent :8200, consoles :5191/:5192
cyberarena demo check --agent-plant-url http://plant-api:8000  # pre-flight against the containers
```

verified 2026-12-10 on Docker Desktop 29.10 (Windows 11). In the agent console, connect to `http://plant-api:8000` (the plant's name inside the Docker network). The OpenPLC profile in
`docker-compose.yml` is still untested; the verified route is `scripts/openplc_testbed.sh` (see [docs/OPENPLC.md](docs/OPENPLC.md)).

## Layout

Full map with ports and "where do I find X": [docs/INDEX.md](docs/INDEX.md).

```
src/cyberarena/core        schema, site, normalise, gateway, evidence, investigate, systems, engine (v0-v3), report, llm
src/cyberarena/adapters    csvjson, syslog, zeek, tickets
src/cyberarena/range       families*.py (frozen scenario sets 1, H, H2, H3), generate.py, kaveri/ (the plant)
src/cyberarena/bench       runner, stats, report, summary, robustness, learned, hai, cli
src/cyberarena/agentsvc    agent API (:8200): Red agent, investigate, triage upload, replay/sources, web scanner
src/cyberarena/integrity   signed audit log, signed tickets
src/cyberarena/connectors  CybICS, HyGrid-ICS -> benchmark bundles (bundles/)
web-plant, web-agent       the two React consoles (web-agent/public/ holds the static twin and results pages)
plc/ + scripts/            OpenPLC controller program; openplc_testbed.sh, compare_plc.py, export_twin_data.py, reproduce_all.ps1
config/ examples/          site.example.yaml, example logs and tickets
docs/ paper/               documentation; scenario_freeze.txt (hashes recorded BEFORE each run)
results*/ bundles/         published evidence, kept in place (each folder records the command that made it); RESULTS.md collects it
```

## Verifiable triage: tamper-evident audit log and signed tickets

Every investigation is recorded in a hash-chained log whose checkpoints are signed with ML-DSA-65 (optional
`verify` extra), and every report carries an audit seal. `cyberarena audit verify|head|explain|check-report`.
See [docs/AUDIT.md](docs/AUDIT.md).

Change tickets can be signed by their issuer (`cyberarena tickets keygen|sign|verify`); with a `ticket_signatures`
section in the site config the Critic ignores tickets whose signature is broken or foreign, and treats that as evidence
of tampering. Policy `off | warn | require`. See [docs/TICKETS.md](docs/TICKETS.md).

## Safety design

* One tool gateway; every tool is a read (`get_*`, `query_*`, `check_*`); there is no write tool in the code base (a test enforces this).
* Per-agent allow-lists (the Critic and Orchestrator have no tools), a sandbox scope, and an audit log of every call, denied calls included.
* Ground truth never enters the engine: the range exports it to a separate file that only the scorer reads (a test checks it is not in the evidence).
