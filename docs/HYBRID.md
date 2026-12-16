# Hybrid triage: deterministic engine + a bounded LLM second opinion (LangGraph)

Status: **built, tested, opt-in, experimental.** On the benchmark sets it did **not** improve accuracy over the deterministic engine (see "Measured results"). Use it to demonstrate
the architecture and to run the next experiment; do not cite it as an improvement.

## Architecture

```mermaid
flowchart LR
  A[alert window] --> P[prepare] --> B[blue<br/>evidence] --> C[critic<br/>checks] --> R{route}
  R -- "engine confident (fast path, no network)" --> F[forensics]
  R -- "unsure + LLM available + hybrid mode" --> L[adjudicate<br/>LLM second opinion] --> F
  F --> RP[report] --> V{{human review<br/>interrupt}} --> E((end))
  RP -. "review off" .-> E
```

* **LangGraph** (`hybrid/graph.py`) orchestrates the *existing* engine stages (`core/investigate.py`, unchanged) as nodes. The state is JSON-friendly; the live `Run` object sits in a
  registry keyed by the LangGraph thread id, so any checkpointer (in-memory by default; SQLite/Postgres possible) works.
* **Routing is a pure function of the evidence** (`hybrid/policy.py`), never a model's choice. The LLM is called only when the engine is unsure: confidence inside [0.40, 0.70], a lone
  detector alert, or a ticket that covers the change but states no value the engine could check.
* **The adjudicator** (`hybrid/adjudicator.py`) sends a small JSON document (evidence items, tickets, account roles, the engine's confidence) to OpenAI through `langchain-openai`
  with a Pydantic structured-output schema: `{verdict: incident|benign|uncertain, strength: low|medium|high, cited_evidence, rationale, missing_checks}`.
* **Human review** is a LangGraph `interrupt`: with `review: true` the case pauses after the report; `POST /agent/hybrid/decision` resumes it with approve or reopen.
* **Deterministic mode runs the same graph without the LLM branch** and is verified identical to `engine.investigate_case` (verdict, confidence and evidence).

## Guardrails (each one is a unit test, `tests/test_hybrid.py`)

1. The deterministic engine decides. The LLM adds ONE evidence item, weight +-0.5 / 1.0 / 1.5 (cap `HYBRID_MAX_ADJUST`), to the same evidence book and threshold.
2. May raise suspicion freely; may **not clear** an alert while hard evidence of abuse is present (`scope_exceeded`, `ticket_signature_invalid`, `ticket_self_approved`, `user_unauthorized`, ...).
3. Must cite evidence ids that exist; otherwise the answer is ignored.
4. Log text is treated as hostile data (prompt-injection): schema-constrained output, citation requirement and the weight cap mean an obeyed injection cannot force a verdict.
5. Fails safe: no key, timeout, malformed output, open circuit breaker (3 failures, 60 s), or the per-request call cap (25) all leave the deterministic verdict untouched.
6. Identical redacted inputs are served from an in-memory cache (free, deterministic, not counted against the call cap).

## Data leaving the machine

Only with `mode: hybrid` and only for escalated alerts. The payload is structured evidence, **never raw logs**; with `HYBRID_REDACT=standard` (default) IP addresses and user names are replaced by
placeholders (`external-ip-1`, `user-2`), keeping only what the model needs (internal vs external, account role). `strict` also masks host names and ticket ids; `off` sends them as is.
Internal/external is decided from the site's own `internal_cidrs`. Provider calls leave `localhost`: for sites where data must not leave, set `HYBRID_LLM=off` or point `LLM_BASE_URL`-style
code at a local model. The API key is read from the git-ignored `.env`, handed only to the agent process by `demo up`, and never returned by any endpoint.

## Configuration (environment or `.env`)

| Variable | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | none | enables the LLM; without it hybrid mode silently equals deterministic |
| `HYBRID_MODEL` | `gpt-4.1-mini` | any chat model your key can use |
| `HYBRID_LLM` | `on` | `off` = never call the LLM |
| `HYBRID_BAND_LO` / `HYBRID_BAND_HI` | 0.40 / 0.70 | "engine is unsure" band |
| `HYBRID_MAX_ADJUST` | 1.5 | largest evidence weight the LLM may add |
| `HYBRID_TIMEOUT_S`, `HYBRID_MAX_CALLS` | 15, 25 | per call timeout; calls per triage request |
| `HYBRID_REDACT` | `standard` | `off`, `standard`, `strict` |

## Use it

```bash
pip install -e ".[hybrid]"                       # langgraph, langchain-openai
cyberarena demo up                               # loads .env; agent console -> Triage -> Engine: Hybrid
curl localhost:8200/agent/hybrid/status          # model, band, guardrails, counters (no secrets)
curl localhost:8200/agent/hybrid/graph           # the graph as Mermaid
python scripts/hybrid_collect.py --set H2 --out results-hybrid/setH2.json     # real calls on a whole set (cached)
python scripts/hybrid_analyze.py results-hybrid/setH2.json                    # compare policies offline, no calls
```

## Measured results (gpt-4.1-mini, 440 real calls; full tables in `results-hybrid/analysis.md`)

Accuracy / recall / false alarms, %, primary policy H1 (pre-registered in `paper/scenario_freeze.txt`, addendum 14):

| Set | Status for this test | D deterministic | H1 hybrid | LLM called on |
|---|---|---|---|---|
| set 1 | post hoc (engine developed here) | 99 / 99 / 0 | 94 / 100 / 11 | 43 % |
| set H | post hoc for v3 | 100 / 100 / 0 | 100 / 100 / 0 | 25 % |
| **set H2** | **clean** | **75 / 75 / 25** | **71 / 80 / 38** | 51 % |
| set HD (was H3) | targeted at the alert fix (engine v2a) | 100 / 100 / 0 | 88 / 100 / 25 | 38 % |

Latency: about 1.0 s per alert on average at a 36 % call rate (one call is 3 to 5 s, ~1,000 tokens) against ~0.01 s deterministic.

What the LLM is good and bad at (H2, descriptive): it **fixes** a ticket-context error the engine makes (H2A04: documentation ticket stretched to a PLC change, engine 0/5, LLM 5/5) and
**breaks** a case it lacks policy for (H2B03: a routine operator setpoint nudge needing no ticket, engine 5/5, LLM 0/5). It tends to over-suspect and raises false alarms.

**Next experiment (needs a NEW held-out set, because H2 has been seen):** put the site's policy into the prompt (who may change what without a ticket, `trivial` thresholds), compare a stronger
model, and restrict escalation to the one place it helped (tickets whose text the engine cannot check). Report against the same deterministic baseline.

## After the merge with critic-v6 (engine v7), exploratory

With the stronger Critic the deterministic engine leaves even less room. Same pre-registered policy H1 and prompt, 240 further real calls on sets H2, H3, H4 (development sets for v7, so post hoc; `results-hybrid/v7/`):
pooled accuracy / recall / false alarms: deterministic 92 / 100 / 17, hybrid 88 / 100 / 24, LLM alone 79 / 86 / 28. The hybrid again does not help and raises false alarms. The clean sets H5 and FZ2 have no headroom (the
deterministic engine is already 100 %). The guardrail list of "hard evidence" was extended with the five new Critic evidence codes so the LLM cannot clear what the new Critic flags.
