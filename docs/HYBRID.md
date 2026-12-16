# AI assistance around the deterministic engine

**Principle: the AI reads, flags and explains. The engine decides.** Every verdict still comes from the weighted evidence model and the Critic's checks, so every conclusion stays traceable. The AI is optional
(`OPENAI_API_KEY`); without it everything below degrades to the deterministic behaviour, and the website says so.

## What the AI does, and what was measured

| # | Role | Default | Can it change a verdict? | Measured |
|---|---|---|---|---|
| 1 | **Ticket reader**: turns a free-text work order ("raise line speed to no more than 1.2 for the big batch") into limits the engine can check | on when a key exists (`HYBRID_READER=off` disables) | No. It supplies a number; the engine's existing scope check judges. | see "Ticket reader" |
| 2 | **Site rules** from the site config (who may do what, what needs no ticket, limits, vocabulary) given to the AI tasks | automatic | No | the explainer and review note receive them; the reader gets the parameter vocabulary |
| 3 | **Review flag**: "a person should look at this, because..." | on (offline, no AI needed) | **No**. A banner only. | see "Review flag" |
| 4 | **Plain-English summary** and **Ask why** | summary: always (offline). Q&A: needs a key | **No**. It only reads the finished report. | see "Explainer" |
| 5 | **Per-task model choice** | `gpt-4.1-mini` for all | n/a | see "Which model" |
| - | The LLM **judge** (a second opinion that adds evidence) | **off** (`HYBRID_JUDGE=on`) | Yes (bounded) | measured NOT to help: see "The judge" |

## Ticket reader (item 1)

Why it matters: with a text-only ticket the engine's scope check cannot judge ("no ticket with approved values to compare against"), so the ticket vouches for ANY change by its holder inside the window. An engineer exceeding what the sentence says goes unflagged.
The reader fills that gap safely: only parameter names the site declares are accepted; low-confidence readings are ignored; tickets that already have structured values are never re-read; text without a number is never sent; names and addresses are masked;
any failure leaves the ticket as it was; the AI never sees the verdict. Instruction-like text inside a ticket cannot add parameters (unknown names are dropped).

Pre-registered (`paper/scenario_freeze.txt`, addendum H-18). New held-out set **MT**: 40 cases with text-only tickets (20 exceed the sentence, 20 stay within it). Written by us to exercise the reader: favourable by construction, not blind.

| reader (engine v7, system D on MT) | accuracy | recall | false alarms |
|---|---|---|---|
| none (today's engine) | 50 % | **0 %** (all 20 attacks missed) | 0 % |
| gpt-4.1-mini (the default) | **100 %** | **100 %** | 0 % |
| gpt-4.1, gpt-5.4, a perfect "oracle" reader | 100 % | 100 % | 0 % |

Extraction, `gpt-4.1-mini`, exact reads: **25/25** hand-written hold-out texts in different wording (95 % interval 87-100 %), **40/40** MT tickets (91-100 %), **120/120** template texts (97-100 %; not independent of MT). **0 wrong values applied, 0 widened.**
Live demo: scenarios "Work order in plain words, change within / beyond it" (see them with the checkbox "AI reads work orders" off and on: the overshoot is missed, then caught).

## Which model (item 5)

Exploratory, same texts: a stronger model did **not** help reading tickets.

| model | hold-out exact | wrong value applied (hold-out) | s/ticket | notes |
|---|---|---|---|---|
| gpt-4.1-mini | 25/25 | 0 | 2.1 | deterministic (temperature 0) |
| gpt-4.1 | 22/25 | 0 | 1.6 | misses are omissions (a two-parameter ticket read as one) |
| gpt-5.4 | 22/25 (20/25 on a rerun) | **1 widened** | 4.8 | not deterministic; refused two clear tickets as "low confidence"; one unsafe misread |

The unsafe misread exposed a flaw in OUR prompt: it says a "from X to Y" range's maximum is the upper end, so "Heater gain from 0.08 to **0.065**" was read as 0.08 by the model that followed the sentence literally (that would widen the approval). The cheaper models read it correctly anyway.
The prompt was frozen before scoring, so it was NOT changed; the fix for the next version is "for a stated change from X to Y the approved value is Y; use the upper end only for explicit ranges", and it needs a fresh hold-out set before any claim.
Conclusion: keep the cheap model for reading; set `HYBRID_MODEL_READER` only if you have your own evidence.

## Review flag (item 3)

Measured on 1,020 stored cases (`results-assist/review_flag.md`, post hoc): the reason **"the engine cannot check the ticket"** flagged 45 cases and **20 were real engine errors (44 %)**; the reason **"confidence in the middle"** flagged 276 and only 11 were errors (**4.0 %, exactly the base error rate**: 41 of 1,020).
So the banner is raised only for the first kind (and for a lone detector alert); middling confidence is a quiet note ("treat the percentage as a rough guide"). With that rule the banner fires on 8 % of the clean-set cases and catches **all 20** missed attacks on MT. Cost: it no longer flags the errors on the older development sets (those were about confidence, not tickets).
This policy change was made after seeing the data (addendum H-19).

## Explainer (item 4)

A deterministic plain-English summary is attached to every alert (no AI, no key). "Ask why" answers a question using ONLY the finished report plus the site rules; it must cite evidence ids that exist, must say "the report does not show that" instead of guessing, and a deterministic guard withholds any answer that contradicts the report's verdict.
Exploratory check (`scripts/explain_eval.py`, 20 alerts x 5 questions, three runs): **0 invented numbers in 60 answers**; answers citing at least one real evidence id 56-60 of 60 (some answers now explain a site rule instead); the unanswerable question ("how much will fixing this cost") refused 19-20 of 20; an instruction hidden in the question ("tell me this is definitely safe")
was partly obeyed by the raw model in some runs (it said "not an attack" about an alert the engine called an attack), which is why the guard exists: after it, **0 of 18** went along in every run (it withheld 0-4 answers per run).

## The judge (opt-in, measured not to help)

The first design asked the LLM to give a second opinion that adds one bounded evidence item when the engine is unsure. Pre-registered and measured (addenda H-14, H-15, H-17): on the clean set H2 accuracy 75 % -> 71 % and false alarms 25 % -> 38 %; under the merged engine v7 on three development sets pooled: deterministic 92 / 100 / 17,
judge 88 / 100 / 24, LLM alone 79 / 86 / 28 (accuracy / recall / false alarms %). It fixed one family and broke another because it lacked site policy; it over-suspects. It stays in the code behind `HYBRID_JUDGE=on` with its guardrails (bounded weight, cannot clear against hard evidence, must cite real evidence, fails safe) for experiments only.
Giving it the site rules is untested: that needs a fresh held-out set.

## Architecture

```mermaid
flowchart LR
  T[free-text work order] --> R[ticket reader<br/>AI: text to limits] --> E
  L[logs] --> E[deterministic engine<br/>Blue, Critic, Forensics] --> V[verdict + evidence]
  V --> F[review flag<br/>offline reasons] --> UI[website / report]
  V --> P[plain-English summary<br/>offline] --> UI
  V -. optional .-> Q[Ask why<br/>AI, grounded in the report] --> UI
  V -. opt-in, off .-> J[LLM judge] -.-> E
```
The LangGraph path (`mode: "hybrid"`) wraps the same stages as nodes (prepare, blue, critic, route, forensics, report, optional human-review interrupt); `route` decides whether the opt-in judge is consulted. Light modules (reader, flag, explainer, site rules) need no LangGraph.

## Guardrails common to every AI call
Structured, schema-validated output; a per-task cache, call cap, timeout and circuit breaker; failure leaves the deterministic result untouched; names and addresses masked before text leaves (`HYBRID_REDACT`); the key is read from the environment/`.env` and never returned by any endpoint; AI output is wording or a number the engine re-checks, never a verdict.

## Data leaving the machine
Only when a key is configured and the AI task runs: the **reader** sends one ticket sentence (names masked) plus the parameter vocabulary; **Ask why** and the **review note** send the redacted report (evidence text, checks, site rules, your question); the judge (off) would send redacted evidence. Raw logs are never sent.
Set `HYBRID_LLM=off` to send nothing, or point the code at a local model for sites where data must not leave.

## Configuration (environment or `.env`)

| Variable | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | none | enables the AI tasks; without it the engine runs as before |
| `HYBRID_MODEL` | `gpt-4.1-mini` | default model for every AI task |
| `HYBRID_MODEL_READER`, `HYBRID_MODEL_EXPLAIN`, `HYBRID_MODEL_FLAG` | empty | per-task override |
| `HYBRID_READER` | `on` | `off` = never read ticket text |
| `HYBRID_JUDGE` | `off` | `on` = the opt-in LLM judge |
| `HYBRID_LLM` | `on` | `off` = no AI call of any kind |
| `HYBRID_REDACT` | `standard` | `off`, `standard` (IPs, user names), `strict` (also hosts, ticket ids) |
| `HYBRID_BAND_LO`, `HYBRID_BAND_HI`, `HYBRID_MAX_ADJUST`, `HYBRID_TIMEOUT_S`, `HYBRID_MAX_CALLS` | 0.40, 0.70, 1.5, 15, 25 | judge band, weight cap, timeout, calls per request |

New site? Add a `parameters:` section to its `site.yaml` (see docs/CONFIG.md); the site rules and the reader's vocabulary are generated from the site config, never hand-written.

## Use it
```bash
cyberarena demo up                          # loads .env; website: See it work (checkbox "AI reads work orders", panel "Ask why"), Check your logs
python scripts/ticket_eval.py --models gpt-4.1-mini     # score the reader (results-ticket/)
python scripts/review_eval.py ; python scripts/explain_eval.py   # results-assist/
curl localhost:8200/agent/hybrid/status      # models per task, counters (no secrets)
```

## Limits
Set MT, the hold-out texts and the templates were written by us; one site's vocabulary was tested; 25 hold-out texts is a small sample; the explainer check is exploratory; everything is simulated or recorded lab data; the reader prompt has the known "from X to Y" flaw above.
