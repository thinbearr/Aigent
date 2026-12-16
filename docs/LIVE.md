# Live monitoring and owner alerts

The agent now watches the plant's log stream all the time. While things are normal it does nothing. When something looks worth checking it investigates by itself, with the same engine as everywhere else, and tells the owner through **n8n**.
Open the website's **Live** page (http://localhost:5192/#/live). Everything is read-only and local.

## What happens, step by step
1. **Watch.** Every 2 seconds the monitor reads any new log lines from the plant (routine logins, polls and orders scroll past; the demo makes the stream livelier). It starts *from now*: history that was already in the log is not re-checked.
2. **Trigger.** A log line is a trigger if the detection rules would flag it (a controller or setpoint change, a safety-system change, an outside login, a scan, a detector alert...) or if it is a process alarm (a value crossing its alarm limit). Most triggers are approved maintenance.
3. **Settle.** It waits 6 seconds after the last trigger of a burst, so one incident becomes one investigation, not ten.
4. **Investigate.** It builds a window (up to 5 minutes of context before the first trigger, never reaching back into events an earlier investigation already covered), reads the current work orders (the AI turns free-text ones into limits if a key is set), and runs Blue, the Critic and Forensics. Same engine as the website's other pages (the demo runs v7).
5. **Decide who to tell.** Possible attack: tell the owner. Cleared approved change: investigated and shown on the page, but **not** sent unless you tick "Also tell me about approved changes that were cleared". A banner-worthy flag ("the engine cannot check the work order"): tell the owner, "needs a human look".
6. **Notify.** A signed message goes to n8n; n8n emails or messages the owner and confirms back, and the page shows "confirmed by n8n" and the message the owner received.
7. **Don't flood.** An identical verdict on the same asset with the same kind of change inside 60 seconds is shown but not sent twice; at most 6 messages a minute.

Measured on the live plant (monitor left to notice by itself, five scenarios): approved changes were investigated and cleared quietly in about 8 s; attacks were detected and sent in 8 to 12 s. See "Verification" below.

## Try it
```bash
cyberarena demo up                       # the monitor starts with it; open the Live page
python scripts/fake_n8n.py               # a stand-in for n8n (no Docker), prints the owner's message and confirms back
```
On the Live page choose something under "Make something happen" and press the button. The plant changes directly; the monitor is not told. Normal work stays quiet. An attack appears under "What the agent found by itself" within about 10 seconds, with the plain-English summary and Ask why, and the owner's message appears under "What the owner received".
`cyberarena demo check` pauses the monitor around its own pre-flight attack, so it does not page anyone, and leaves the plant normal.

## The real n8n (optional; tested 2026-12-17 against n8n 3.6.5 on Docker Desktop, Windows)
Run end to end against a real n8n: a signed test message and a real detected incident (scenario 5, "Attack from the office all the way down") both reached the MailHog inbox as emails, n8n called back and the Live page showed "confirmed by n8n"; a cleared approved change was correctly not sent; unsigned, stale (1 hour old) and tampered messages were rejected by the workflow (`tests/test_n8n_real.py`, skipped automatically when n8n is not running). `scripts/fake_n8n.py` remains the no-Docker stand-in. To use the real thing:
```bash
docker compose -f docker-compose.n8n.yml up -d       # n8n on localhost:5678 and a local mail inbox (MailHog) on localhost:8025; downloads the images
scripts/n8n_setup.sh                                  # imports the mail credential and the workflow, activates it
```
Then press "Send a test message" on the Live page and read it at http://localhost:8025. The workflow: webhook (raw body) -> verify the HMAC signature and write the message -> email the owner -> tell CyberArena it arrived -> answer the webhook. Add Slack, Telegram or WhatsApp nodes next to the email node to reach the owner elsewhere.
If a future n8n version differs from what it expects (node versions change), build the same five-step workflow by hand from `n8n/cyberarena-alerts.workflow.json`; the Code node is the only part that matters.
Found while testing on 3.6.5 and fixed in `scripts/n8n_setup.sh`: `/healthz` answers before n8n's database migrations finish, so the script waits on `/healthz/readiness` (importing earlier crashed with a migration error); `update:workflow --active` is deprecated, so it uses `publish:workflow` and falls back to the old command; Git Bash on Windows rewrote `/files/...` paths (`MSYS_NO_PATHCONV=1`). n8n logs a deprecation note for `WEBHOOK_URL` (it still works). Run `python -m pytest tests/test_n8n_real.py` with the containers up to repeat the check.
The acknowledgement step calls back to the agent at `host.docker.internal:8200`; that works on Docker Desktop (Mac, Windows) and needs a host-gateway setup on Linux. It is optional: without it alerts still reach the owner, only the "confirmed by n8n" chip is missing.

## Safety design
- **Nothing leaves this machine by default**: the webhook URL must be localhost (or `host.docker.internal`) unless `N8N_ALLOW_REMOTE=1`.
- **Signed and fresh**: every message carries `X-CyberArena-Signature` = HMAC-SHA256 over `timestamp + "." + body` and a timestamp; the workflow rejects anything unsigned, tampered or older than 5 minutes. The demo secret is `cyberarena-local-demo`: **change `N8N_WEBHOOK_SECRET` for anything real.** The acknowledgement endpoint is protected by the same secret.
- **Minimal payload**: title, verdict, confidence, a plain-English summary, up to 3 reasons and next steps, a link. No raw logs, no ground truth. `N8N_PAYLOAD=full` adds the evidence lines. The summary can contain user names and addresses (it is addressed to the plant owner); if your n8n forwards to an external service, decide whether that is acceptable.
- **Read-only**: the monitor only reads logs and tickets. It never changes the plant. "Make something happen" is the demo's own control, not the monitor's.
- **Rate limit, cooldown, retry**: 6 messages a minute, 60 s duplicate cooldown, 2 retries on network or server errors (not on a 4xx).
- A run from the **See it work** page pauses alerting from here, so a demo run does not also page the owner.

## Settings (environment or `.env`)
| Variable | Default | Meaning |
|---|---|---|
| `LIVE_MONITOR` | `on` under `demo up`, otherwise off | start watching when the agent starts |
| `LIVE_POLL_S`, `LIVE_SETTLE_S` | 2, 6 | how often to look; how long a burst must be quiet |
| `LIVE_NOTIFY_CLEARED` | `off` | also tell the owner about cleared approved changes (also a checkbox on the page) |
| `N8N_WEBHOOK_URL` | `http://localhost:5678/webhook/cyberarena-alert` | where messages go |
| `N8N_WEBHOOK_SECRET` | demo secret under `demo up` | signing and acknowledgement secret |
| `N8N_COOLDOWN_S`, `N8N_MAX_PER_MINUTE` | 60, 6 | duplicate cooldown; message cap |
| `N8N_PAYLOAD`, `N8N_ALLOW_REMOTE`, `N8N_NOTIFY` | `minimal`, `0`, `on` | payload detail; allow a non-local URL; switch messages off |

API: `GET /agent/live/status`, `/feed`, `/alerts/{id}`; `POST /agent/live/start`, `/stop`, `/config`, `/test-notify`, `/trigger`, `/ack`.

## Limits
One plant; the trigger rules are the project's detection rules (not a validated production detector); the monitor adds no new accuracy claim: its verdicts are the engine's, measured elsewhere (docs/BENCHMARK.md); about 8 seconds from trigger to message by design (the settle time); the real n8n workflow was tested on one machine and one n8n version (3.6.5) with a local MailHog inbox only; no Slack, Telegram or WhatsApp node has been tried; the duplicate cooldown can hide a second, different incident on the same asset inside a minute if the evidence looks alike; everything is simulated.
