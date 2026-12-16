# CyberArena: repository map

One page to find things. Status and caveats live in README.md and docs/LIMITATIONS.md; this page only says where everything is.

## Run it

| I want to | Command (venv active; on Python 3.14 prefix with `PYTHONPATH=src`) |
|---|---|
| Start everything (plant, agent, both consoles) | `cyberarena demo up`, then `cyberarena demo check` (must print ALL CHECKS PASSED) |
| ...with a real OpenPLC controller | `scripts/openplc_testbed.sh up`, then `cyberarena demo up --plc openplc` |
| Triage my own logs from the command line | `cyberarena triage --events <file> --tickets <file> --site <yaml> --out out/` |
| Reproduce the benchmark | `cyberarena bench --out results --seeds 1 2 3 4 5 --systems A C D` (see docs/BENCHMARK.md) |
| Rebuild RESULTS.md and the results page | `cyberarena summary`, then copy `results-dashboard/index.html` to `web-agent/public/results/` |
| Run the tests | `python -m pytest -q` (89) |

## Where things are served (addressed as `localhost`; every server binds 127.0.0.1 only, so nothing is reachable from other machines)

| Address | What | Process |
|---|---|---|
| :5192 | **The website** (See it work, **Live**, Check your logs, Proof, How it works) | web-agent |
| :5192/twin/index.html | Digital twin: plant physics next to the engine's real verdicts | static page in the agent console |
| :5192/results/index.html | All benchmark results, offline page | static page in the agent console |
| :5191 | Plant console (SAP-style, Range Control) | web-plant |
| :8200 (/docs) | Agent API: `/agent/demo/*` (run a scenario, replay a real recording, switch controller), `/agent/triage`, `/agent/replay`, `/agent/hybrid/*`; older endpoints (redteam, report, chat, export, audit) are API-only, no screen | `cyberarena agent serve` |
| :8000 / :8100 / :5020 | Plant API / range-control API / Modbus | `cyberarena range serve` |
| :1503 / :8081 | OpenPLC Modbus / OpenPLC web UI (only with the testbed container) | `scripts/openplc_testbed.sh` |

The plant side and the agent side are deliberately separate: the agent only reads logs and tickets from the plant.

## Code (`src/cyberarena/`)

| Folder | Contents |
|---|---|
| `core/` | the engine: schema, site config, normalise, read-only gateway, evidence model, Blue/Critic/Forensics (`investigate.py`), systems A-E, versions v0-v3 (`version.py`), reports |
| `adapters/` | CSV, JSON, JSONL, syslog, Zeek, tickets (CSV/XLSX) -> canonical events |
| `range/` | the simulated Kaveri plant (`kaveri/`) and the scenario sets: `families.py` (set 1), `families_h.py`, `families_h2.py`, `families_h3.py` |
| `bench/` | runner, statistics, tables and figures, robustness, summary, learned-weights experiment, HAI |
| `hybrid/` | AI assistance (docs/HYBRID.md): `ticket_reader` (free text to limits), `review` (flag), `explain` (plain summary, Ask why), `policy_text` (site rules from the config), `llmcall` (safe structured LLM call), `redact`; plus the LangGraph graph and the opt-in judge (`adjudicator`, `graph`, `service`) |
| `live/` | the always-on monitor (`monitor.py`: watch, trigger, settle, investigate, dedupe) and the signed n8n notifier (`notify.py`); docs/LIVE.md |
| `agentsvc/` | the agent API: `live_svc.py` (live monitor API), `app.py`, `demo_svc.py` (the live demo), `triage_svc.py` (upload triage), `replay_svc.py` (replay, controller comparison), `hybrid_svc.py`, Red agent, web scanner |
| `integrity/` | hash-chained signed audit log, signed change tickets |
| `connectors/`, `bundle.py` | convert an outside testbed or dataset into a benchmark bundle (`bundles/`) |

## Evidence (kept in place on purpose)

Each `results*/` folder records the command that produced it (`run_info.json`); some are cited by hash in `paper/scenario_freeze.txt`. Do not rename them.

| Folder | What |
|---|---|
| `results/`, `results-v1/`, `results-v2/` | set 1 under engines v0, v1, v2 |
| `results-h/`, `results-h2/` | held-out sets H and H2 under v0, v1, v2 |
| `results-hd/` | set HD (detector alerts; was H3) under v2 (before) and v2a (after the fix) |
| `results-h3/`, `results-h4/`, `results-h5/`, `results-fz1/`, `results-fz2/` | critic-v6 branch: held-out sets H3 to H5 and policy-fuzz sets FZ1/FZ2, per engine version |
| `results-mt/` | set MT: free-text-ticket cases (families_mt.py) |
| `results-ticket/` | ticket-reader scores per model and the verdict effect on MT (`scripts/ticket_eval.py`) |
| `results-assist/` | review-flag usefulness and explainer faithfulness |
| `results-merge/` | every engine (v2, v2a, v6, v7) on every set with identical commands, plus the external recordings: `comparison.md` (scripts/merge_matrix.py) |
| `results-cybics/`, `results-cybics-v2a/` | the CybICS testbed recording under engine v2 and v2a |
| `results-hygrid/` | HyGrid-ICS public dataset (cases.json not kept: regenerable) |
| `results-robustness/`, `results-llm/` | weight sensitivity, ticket quality, forged tickets; single-LLM baselines |
| `results-hybrid/` | real LLM answers per case (sets 1, H, H2, H3) and the offline policy comparison |
| `results-learned/` | learned vs hand-tuned weights (negative result) |
| `results-plc/` | built-in vs OpenPLC controller comparison (live physics) |
| `results-dashboard/`, `RESULTS.md` | everything collected (`cyberarena summary`) |

## Documentation (`docs/`)

BENCHMARK (design, numbers) · LIMITATIONS (read before citing any number) · CHANGELOG-ENGINE (v0-v3) · HANDOFF (continuing the work, gotchas) · CONFIG / ADAPTERS (your own plant) ·
DEMO (script for a live demo) · LIVE (always-on monitor, n8n alerts) · STANDARDS (frameworks, baselines, dual-mode results) · UI (the shared design) · OPENPLC (real controller, comparison) · HYBRID (LangGraph + LLM, guardrails, measured results) · CYBICS (third-party testbed) · AUDIT / TICKETS (signed logs and tickets) · SITES (two-service deployment) · PAPER_OUTLINE.
`paper/` holds the draft and `scenario_freeze.txt` (hashes and a dated log of what was seen before each run).

## Other

`plc/` OpenPLC controller program · `scripts/` openplc_testbed.sh, compare_plc.py, export_twin_data.py, twin/ (twin page source), reproduce_all.ps1, cybics/ ·
`config/`, `examples/` site config and sample logs · `Dockerfile`, `docker-compose*.yml`, `run.sh` · `external/` (git-ignored downloads: KIT S7 data, OpenPLC source).
