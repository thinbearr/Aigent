# Tamper-evident audit log (verifiable triage, part 1)

Every investigation is recorded, step by step, in an append-only log that shows any later change. The idea comes from
the team's Yugaantar DevForge (Track 4) hackathon project; `src/cyberarena/integrity/` is a fresh implementation for
CyberArena, not a copy of that code.

## What is recorded

One entry per step the investigation emits, under a case id such as `INC-001-00da02`: the alert, each tool call
(allowed or denied), each evidence item and its weight, Blue's hypotheses, the Critic's challenges and the
alternatives it tested, the Forensics timeline and graph, the verdict, and any error. When the report is ready, a
`case_closed` entry stores the report's SHA-256 and a checkpoint seals the log. The report's new **Audit seal**
section points back to that entry.

Recording never changes a verdict: a test compares verdicts with and without it, and the frozen benchmark
(`cyberarena bench --cases results/cases`) gives identical results on all 160 cases.

## How it works

* `audit.jsonl`: each entry's SHA-256 covers its content and the previous entry's hash (a hash chain), so editing,
  deleting or reordering any entry breaks the chain.
* `checkpoints.jsonl`: the current (entry number, hash) signed with **ML-DSA-65** (FIPS 204), one per closed case.
  Signing needs the optional `verify` extra (`pqcrypto==0.4.0`). Without it the chain still works, but checkpoints are
  recorded unsigned and `verify` says so.
* The signing key lives in `~/.cyberarena/keys` (or `--key-dir`), never in the log directory.
* Entries are canonical ASCII JSON written only by this module; text from logs or tickets is always a JSON string
  value, so it cannot inject a fake entry. `verify` rejects any line that is not exactly canonical.
* Writers take a thread lock and an exclusive file lock, so two investigations at once keep one unbroken chain.
* A half-written last line (a crash) makes appends fail closed until someone looks at it.

## Commands

```bash
cyberarena triage ... --out out/                    # writes out/audit/ (use --audit-dir, --key-dir, --no-audit)
cyberarena audit verify  --dir out/audit --pubkey ~/.cyberarena/keys     # exit 1 on any problem
cyberarena audit head    --dir out/audit --out /somewhere/else/pin.json  # sign the end of the log, save a pin
cyberarena audit verify  --dir out/audit --pin /somewhere/else/pin.json  # also proves nothing was cut or rewritten
cyberarena audit explain --dir out/audit                                 # list the cases
cyberarena audit explain --dir out/audit INC-001-00da02                  # every recorded step of one case
cyberarena audit check-report --dir out/audit out/alert-001.json         # was this report edited after sealing?
```

Agent service (`cyberarena agent serve`): the log goes to `CYBERARENA_AUDIT_DIR` (default `~/.cyberarena/audit`;
`CYBERARENA_AUDIT=off` disables it). `GET /agent/audit` verifies it, `GET /agent/audit/case/{case}` returns one case,
`POST /agent/audit/head` returns a pin. Each alert in `/agent/investigate` carries its `audit_seal`. The HTTP-scan
mode (`web_investigate`) is not recorded yet.

## Limits (state these in the paper)

* Whoever holds the signing key can rewrite the log and re-sign it. Only a pin kept elsewhere catches that.
* If the newest entries and their checkpoints are removed together, only a pin kept outside the directory shows it.
* The log proves what the investigation recorded and concluded, not that the evidence it was given was true. Forged
  tickets are handled by signed tickets ([TICKETS.md](TICKETS.md)).
* `GET /agent/audit` checks signatures with the service's own key, which is a convenience, not an independent check.
