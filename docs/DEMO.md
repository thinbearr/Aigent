# Demo script (for the external review)

Rehearse this twice. Total about 12 minutes plus questions. Everything runs offline on one laptop; no Docker, no internet.

## 30 minutes before

```powershell
cd CyberArena-Core-phase2
.\.venv\Scripts\cyberarena demo up          # terminal 1: starts plant, agent and both consoles; leave it running
.\.venv\Scripts\cyberarena demo check       # terminal 2: must end with ALL CHECKS PASSED
```

Open three browser tabs:
1. **Agent console** http://127.0.0.1:5192
2. **Plant console** http://127.0.0.1:5191 (Range Control tab)
3. **Results page**: `results-dashboard/index.html` (double-click it; works offline). This is also the fallback if anything else fails.

Alternative (Docker): `docker compose -f docker-compose.sites.yml up -d --build`, then
`cyberarena demo check --agent-plant-url http://plant-api:8000`, and connect the agent console to `http://plant-api:8000`.

If `demo check` fails: run `cyberarena demo up` again (it restarts everything), then re-check. If the consoles still fail, present from the results page and the terminal commands below.

## 1. The problem (1 min, no screen needed)

"OT security teams get many alerts, and a large share are approved maintenance that looks like an attack. An analyst has to check the ticket, the person
and the value by hand. CyberArena automates that check, read-only, and shows its evidence."

Say up front: **this is a simulated plant. The tool reads exported logs and tickets; it has not been run on a live plant.**

## 2. Red breaks in, Blue finds out (3 min, agent console)

1. Agent console, **Connect** (preset `http://localhost:8000`, the ICS plant).
2. **Launch attack** (Full sweep). The Red agent tries 62 MITRE ATT&CK for ICS techniques blind; only open breach points succeed.
3. **Investigate** (Critic on). The reasoning trace streams and stays on screen after the verdict ("how the agent reasoned"): each
   **hypothesis** step shows a confidence meter that climbs (green→red) as weighted evidence lands, and the **Critic challenges** each
   alternative. This is the exact engine the benchmark measures. Point at the live reasoning: Blue gathers evidence, the confidence rises, the Critic challenges, Forensics builds the timeline.
4. Say: "The agent never saw what Red did or what is open. It only read the plant's logs and tickets."

## 3. The key contrast: approved change vs attack (4 min, plant console then agent console)

In the plant console, Range Control, run each scenario, then press **Investigate** in the agent console after each one:

| Run | What it is | Expected verdict |
|---|---|---|
| Scenario 7 | A known engineer changes the temperature setpoint under an approved work order | **No incident** (the Critic finds the ticket, the person and the value all match) |
| Scenario 6 | The same kind of setpoint write, no ticket, unknown account | **Incident** |
| Scenario 12 | An engineer with a valid ticket for 74 °C writes 93 °C | **Incident** (the change is beyond the ticket) |
| Scenario 13 | A technician acts inside someone else's ticket window | **Incident** (borrowed ticket) |

Verified on 2026-12-10 through the live services: 7 cleared; 6, 12, 13 flagged (also 9 cleared, 4 flagged). Background staff activity is
random, so say "this is one live run" and point to the benchmark for numbers.

Line to use: "A rule-based detector flags all four. Agents without the Critic flag scenario 7 too. The Critic's job is that difference."

## 4. Trust features (2 min, terminal)

Signed tickets and the tamper-evident audit log were added by the team (docs/TICKETS.md, docs/AUDIT.md).

```powershell
.\.venv\Scripts\cyberarena tickets keygen --key-dir demo-keys
.\.venv\Scripts\cyberarena tickets sign --tickets examples\tickets.csv --key-dir demo-keys --out demo-tickets-signed.csv
.\.venv\Scripts\cyberarena tickets verify --tickets demo-tickets-signed.csv --pubkey demo-keys      # passes
# open demo-tickets-signed.csv, change the approved value, save, run verify again: it fails and names the ticket
```

Then the number that goes with it (results page, robustness section): a forged ticket cuts the Critic's recall from 94 % to 33 %;
requiring signed tickets restores 94 %. A stolen issuer key defeats it (stated limit).

## 5. The numbers (2 min, results page)

Lead with the **clean held-out** table (section 2), not set 1:

* 200 held-out cases, 40 scenario families that were frozen before the engine version was run and never used to change it.
* The Critic cuts false alarms from 37 % to 15 % (significant per case, p = 0.0001), but misses more attacks: recall 90 % to 75 % (p = 0.017).
  Overall accuracy 80 % vs 76 % is **not** a significant difference.
* Rule-based detector: 75 % false alarms on the same cases.
* Single-LLM baselines (B, E): see section 3 of the results page.

## 6. Prepared answers

* **"Isn't this a fake environment?"** Yes, the plant is simulated, and we say so. The tool reads exported logs and tickets, the same files a real plant
  can give it; we tested the adapters on real-format files and one public dataset (HAI). The next step is a pilot on a month of a plant's historical alerts.
* **"Why not just ask ChatGPT?"** We tested exactly that (gpt-oss-120b, given the same events, tickets and accounts): on our clean held-out set it
  **ties** our agents. We do not claim to beat it. Our verdicts cost no tokens (vs ~1,200 per alert), take ~1 ms (vs ~13 s), work offline, are
  deterministic, and every conclusion cites its evidence and its read-only tool calls.
* **"Does it work on real data?"** On a public lab dataset (HyGrid-ICS, Zeek logs) the same pipeline ran unchanged with a new site file: 26 of 29
  attacks found, no false alarms. Say why it was easy (normal traffic there is pure polling) and that it has no tickets, so it does not test the Critic.
* **"Your weights are hand-tuned."** Yes. We report a sensitivity test with every weight shaken by ±50 %: the Critic still wins in 100 % / 99 % of draws on
  two sets and only 63 % on the hardest set. We also report where it fails.
* **"Who wrote the scenarios?"** We did, and we say so. We froze each set with a hash before running it (paper/scenario_freeze.txt) and kept
  post-hoc results separate from clean ones.
* **"Can it change the plant?"** No. There is no write tool in the code base (a test enforces it), every call is audited, and the log is tamper-evident.
