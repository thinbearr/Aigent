# Handoff for the next Claude session

You are continuing a student project (RVCE, 5th-sem EL). Read `README.md`, `docs/LIMITATIONS.md`, `docs/BENCHMARK.md`, `paper/scenario_freeze.txt` first.

## Goal (set by the user)

A tool real people can use on real industrial plants **and** paper-grade benchmarks. Read-only alert triage: Blue gathers evidence, Critic challenges it by checking tickets /
authorisation / change scope, Forensics builds timeline and graph, a human approves. It must never change anything in the plant. Engine (`core/`), real-data adapters
(`adapters/`), simulator (`range/`, the Kaveri plant), benchmark (`bench/`).

## Honesty rules the user set (keep them)

* No claim agents beat a strong single LLM given the same records unless data shows it (earlier runs showed a tie).
* No claim of live-plant validation. Status: validated on a simulated range and a public dataset, ready for a pilot.
* Report failures and unflattering numbers as they come out. Weights are hand-tuned; scenarios were written by the authors.
* HAI: sensor time series only; it cannot test the Critic. One file only was approved and used.
* Licence and IP are open: remind the user to pick a licence and check IP rules with their mentor before publishing.
* The user's machine has no Docker: never claim the Docker/OpenPLC parts work.
* Commits are made as the user (Mayur), not as Claude. Do not add co-author trailers unless the user asks.

## State at handoff (all verified by running)

* `pytest` -> 25 passed. `cyberarena triage` works on `examples/`. `cyberarena range generate|list|serve` work. `cyberarena bench` reproduces `results/` in seconds.
* Final results: systems A, C, D + three Critic ablations on 160 cases (see docs/BENCHMARK.md). HAI experiment done (poor precision, reported).
* **Not run: systems B and E** (single LLM). Ollama with `llama3.2:3b` is installed on the user's laptop but is slow and weak. Needs a better model/key.
  Run: `OLLAMA_MODEL=<model> cyberarena bench --systems A B E C D --llm-seeds 1` (narration is off during scoring, on purpose).
* Docker image and `docker-compose.sites.yml`: built and run, demo pre-flight passes (2026-12-10). `docker-compose.yml` OpenPLC profile and `plc/MixTankControl.st`: still untested.

## Known defects (found AFTER the frozen run; deliberately not fixed so results match the freeze)

1. `core/tickets.py` `covering()` returns the first ticket covering asset+time, not the acting user's ticket. Causes B07 (second ticket is valid) to fail 5/5. Fix: prefer the ticket assigned to the acting user.
2. `core/gateway.py` `_t_check_change_scope` judges every config event on the asset, including routine operator nudges by other users. Fix: only judge events by the user under investigation.
3. Blocked attempts are weak evidence (A15). Decide a policy and document it.

If you fix them: make it a **new version**, keep the old results, report before/after, and append an addendum to `paper/scenario_freeze.txt`. Do not quietly overwrite results.

## Suggested next steps (in order)

1. Run B and E with a stronger model on at least one seed; add to the tables; say plainly if the agents do not beat E.
2. Fix defects 1-2 as "v1", re-run, report both.
3. Add scenarios written by someone else (blind), because the authors wrote these and know what the Critic checks. More structurally different families matter more than more seeds (seeds barely vary results).
4. Real-data pilot: export a month of historical alerts + tickets from a friendly plant/lab, map them with `docs/ADAPTERS.md`, compare with analyst decisions.
5. Zeek/Modbus capture adapter; Wazuh/Splunk/Elastic exports.
6. Test Docker + OpenPLC if a machine with Docker is available (docs/OPENPLC.md checklist).
7. Fill `docs/PAPER_OUTLINE.md` further; the paper must state the threats in LIMITATIONS.md.

## Practical notes

* Windows + Git Bash. Create a venv and `pip install -e ".[all]"`. Native Python cannot read git-bash `/tmp` paths; use Windows paths for files Python opens.
* `results/cases/` holds the generated cases (events, tickets, truth). `external/` (HAI data) is git-ignored: re-download `hai-21.03/test1.csv.gz` from github.com/icsdataset/hai if needed (6,149,549 bytes).
* Earlier prototypes (not in this repo): `CyberArena-Final` (demo integration with a React UI) and ICS-Arena phases 1-3 on the user's Desktop.

## Verifiable triage (branch `verifiable-triage`, Avyaya)

* Part 1 done: tamper-evident audit log (`src/cyberarena/integrity/`, `docs/AUDIT.md`, `tests/test_integrity.py`). Recording never
  changes a verdict; the frozen benchmark is identical on all 160 cases.
* Part 2 done: signed change tickets (`src/cyberarena/integrity/tickets.py`, `docs/TICKETS.md`, `tests/test_ticket_signatures.py`).
  Policy `off | warn | require` from the site config's `ticket_signatures` section; no section = no change (frozen benchmark identical).
* Still open: signed human approvals; forged-ticket scenarios in the range as a new, separately reported benchmark version
  (do not touch the frozen results); signing tickets in the range's /evidence/tickets.

## Phase 3 (branch `phase-3`, 2026-12-10)

* Engine versions v0/v1/v2 behind `--engine` (docs/CHANGELOG-ENGINE.md); v0 reproduces the frozen results exactly.
* Two new held-out scenario sets: H (24 families, `range/families_h.py`) and H2 (16, `range/families_h2.py`), each frozen before running
  (paper/scenario_freeze.txt addenda 3-5). `--set main|h|h2` on `bench` and `range generate`.
* Robustness experiments: `cyberarena robust` (weights, ticket quality, forged tickets). LLM baselines B/E with Groq gpt-oss-120b on seeds 1-2.
* `cyberarena summary` writes RESULTS.md and results-dashboard/index.html. `scripts/reproduce_all.ps1` regenerates everything.
* `cyberarena demo up|check`: one-command demo on Windows + pre-flight check (docs/DEMO.md). All checks pass on the dev laptop.
* Open: H2 defects listed in docs/CHANGELOG-ENGINE.md are deliberately unfixed (fixing needs a new held-out set H3, ideally written by someone
  outside the team). SIMPLE-ICS real data needs IEEE DataPort access. Licence + attribution of the simulated plant (KPI-main author) still open.

## External sources (2026-12-10)

* Benchmark bundles: `cyberarena/bundle.py` (format), `cyberarena bench --bundle`, `cyberarena bundle validate`, `cyberarena connect <source>`.
* HyGrid-ICS: `external/hygrid-ics/` (git-ignored; 4 files from Zenodo 23250890, md5-checked). Rebuild: `cyberarena connect hygrid --raw external/hygrid-ics
  --out bundles/hygrid-ics` (~2 min), then `cyberarena bench --bundle bundles/hygrid-ics --out results-hygrid --systems A C D` (~4 min).
* CybICS: run on 2026-12-10 (Docker Desktop/Windows). `scripts/cybics/record_docker.sh` records; a labelled campaign of benign + maintenance +
  attack windows was converted (`cyberarena connect cybics`) and benchmarked (results-cybics/, RESULTS.md section 6). Re-record with record_docker.sh.
* LLM baselines: Groq free tier stalls (8,000 tokens/min); only set H2 completed. A paid tier or another provider is needed for sets 1 and H.
  Never chain several runs in background loops: killed runs restarted the next loop iteration and jammed the rate limit.
* Candidate datasets checked so far: KIT "S7 Data Modification Attacks" (Zenodo 15373938, CC BY 4.0, 202 MB, PLC syslog with old/new values; needs
  pyarrow) is the next best fit. Not downloaded.


## Update 2026-12-16 (read this first)

Added since the notes above were written: the alert-reading fix (engine v2a, merged into v7; set HD; both were called v3 / H3 before the merge with critic-v6); Triage, Sources/Replay and controller-comparison screens in the agent console; the static Digital twin
and Results pages (served by the agent console under /twin and /results); a verified OpenPLC controller source; `scripts/compare_plc.py`; learned-weights experiment
(negative). Full list and numbers: README "Update 2026-12-16", docs/CHANGELOG-ENGINE.md (v3), docs/OPENPLC.md. Repo map: docs/INDEX.md.

Things that will bite you:

* **Python 3.14:** an editable install may not import (`No module named cyberarena` with `python -m`). Use `PYTHONPATH=src`, or a 3.12/3.13 venv. `run.sh setup` does a copied
  install, so re-run it after editing `src/` or you will run stale code.
* **Stopping the demo:** `cyberarena demo up` leaves children (plant, agent, two `vite preview`) running if the parent is killed. Check `lsof -iTCP -sTCP:LISTEN` for ports
  5191, 5192, 8000, 8100, 8200 before restarting, or the new servers fail with "address already in use" while the old code keeps serving.
* **One bridge per PLC:** never run two plants against the same OpenPLC container (they overwrite each other's registers). Stop `demo up` before `compare_plc.py run --backend openplc`.
* **Ports:** the OpenPLC container is on 127.0.0.1:1503 (Modbus) and :8081 (UI) so it does not clash with the CybICS testbed's containers (8080, 1502).
* **Frozen files:** families*.py, connectors, evidence.py, investigate.py etc. are hash-recorded in paper/scenario_freeze.txt. Change them only as a new engine version with a new addendum.
* **Large data kept out of git:** `external/` (KIT S7 parquet 202 MB, OpenPLC source clone 76 MB), `bundles/*/events.jsonl`, `results-hygrid/cases.json`.
* The twin page is generated: edit `scripts/twin/template.html`, run `python scripts/export_twin_data.py`, rebuild `web-agent`.
* Results page: `cyberarena summary` regenerates RESULTS.md and results-dashboard/index.html; copy the latter to `web-agent/public/results/index.html`.

* **Data restored 2026-12-16:** `external/hygrid-ics/` (3 files) and `external/hai-21.03/test1.csv.gz` are back (user-supplied; bundle and HAI hashes match the freeze log). `bundles/hygrid-ics/events.jsonl` and `results-hygrid/cases.json` regenerated. HyGrid replays again on the Sources page; `cyberarena summary` shows it computed rather than copied.

* **Hybrid / LLM key:** `OPENAI_API_KEY` is in the git-ignored `.env` (loaded by `cyberarena.envfile` at CLI start; only the agent process gets it). The key was pasted into a chat session: **rotate it** and set a spend limit on the OpenAI project. Real calls cost about 1,000 tokens each; the 440 calls used for results-hybrid/ were a small fraction of a dollar at gpt-4.1-mini rates (prices not assumed in code).
* **Hybrid result:** it did not beat the deterministic engine (docs/HYBRID.md). H2 is burned for the hybrid; a redesign needs a fresh held-out set (write it, hash it in paper/scenario_freeze.txt, then run).

* **Website (rebuilt 2026-12-16):** `web-agent/src/pages/{Demo,Logs,Proof,About}.tsx`, shared bits in `ui.tsx`, `lib.ts`, `components.tsx`. Hash routing (`#/try`, `#/logs`, `#/proof`, `#/about`). The old landing / threats / history / Red-agent screens were deleted (they are in git history); their endpoints still exist. The demo page talks only to `/agent/demo/*`, which holds the plant's developer token server-side (`DEV_TOKEN`, default `arena-dev-token`).
* **A demo run** (`agentsvc/demo_svc.py`): reset the plant -> note the newest log id -> run the plant's own scenario -> watch 9 s -> the agent reads only logs and tickets after that id. The answer key is attached to the result after the verdict.
* **Replay of real recordings on the See it work page:** `GET /agent/demo/recordings`, `POST /agent/demo/replay` (same job store and one-at-a-time lock as scenario runs). It plays one episode of a benchmark bundle (`bundles/*`) back as a scrolling log feed, then runs the normal engine on the whole episode and shows the verdict next to the episode's label. HyGrid needs `bundles/hygrid-ics/events.jsonl` (rebuilt from `external/hygrid-ics`); the most recently used bundle is cached in memory (HyGrid is ~50 MB of log lines).

* **AI assistance (branch ai-assist, built after the critic-v6 merge):** the AI is a reader / flagger / explainer, never the judge. Modules in `src/cyberarena/hybrid/`: ticket_reader, review, explain, policy_text, llmcall, assist. Set MT (families_mt.py, results-mt/) tests the reader; scores in results-ticket/; flag and explainer checks in results-assist/. The old LLM judge is opt-in (`HYBRID_JUDGE=on`) because it was measured not to help. Details: docs/HYBRID.md.
* **Known flaw to fix next:** the reader prompt says a 'from X to Y' range's maximum is the upper end, so a DECREASE ('0.08 to 0.065') can be read as 0.08 by a literal model. Fixing it changes the frozen prompt: write a fresh hold-out set first (paper/scenario_freeze.txt addendum H-19).
* Two live scenarios (18, 19) use a one-sentence work order; run them with 'AI reads work orders' off and on.

* **Live monitor (branch live-monitor):** `src/cyberarena/live/` (monitor, signed n8n notifier), `agentsvc/live_svc.py`, website page `web-agent/src/pages/Live.tsx`, `scripts/fake_n8n.py`, `docker-compose.n8n.yml` + `n8n/` + `scripts/n8n_setup.sh` (the real n8n files were run against n8n 3.6.5 on 2026-12-17 and work: see docs/LIVE.md; `tests/test_n8n_real.py`). Details and safety design: docs/LIVE.md. The monitor starts from 'now', pauses while a See-it-work run is in progress, and `demo check` stops it around its own attack.
