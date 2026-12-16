# Limitations (read before citing any number)

## What has and has not been shown

| claim | status (phase 3, 2026-12-10) |
|---|---|
| The engine triages alerts from CSV/JSON/syslog logs plus a tickets sheet, read-only | **Works** on the examples and tests in this repo (77 tests). Not run on any real plant data. |
| The Critic removes false alarms from approved maintenance | **Measured on held-out simulated sets**: false alarms 37 % → 15 % vs the same agents without it (200 clean cases, p = 0.0001 per case; not significant at family level). |
| The Critic improves overall accuracy | **Not shown.** 80 % vs 76 % on clean held-out cases, not significant. It trades recall (90 % → 75 %) for precision. |
| The Critic generalises to unseen scenarios | **Mixed.** Clean results: set H 83 % (v1), set H2 75 % (v2), where C scored 81 % on H2. Each engine fix perfected the set it came from; the next set found new gaps. |
| Agents beat a strong single LLM given the same records | **Not shown: a tie.** On clean set H2 (32 cases), D and E (gpt-oss-120b with the same tickets/accounts) are tied, p = 1.0. Sets 1 and H did not complete on the free tier. |
| Works on independent public data | **Pipeline yes, Critic untested.** HyGrid-ICS: 26/29 attacks, 0/14 false alarms for A, C and D alike, because normal traffic there is pure polling; no tickets exist. |
| Works on a live plant | **Not shown. No live-plant validation exists.** Status: ready for a pilot. |
| The process-anomaly layer works on public data | **Weak**: one HAI file, all 5 attack segments found, 1-2 % point precision. HAI cannot test the Critic. |
| Signed tickets defeat forged tickets | **Measured on the range**: recall 33 % with a forged ticket → 94 % with signatures required; a stolen issuer key defeats it. |
| Docker | **Verified**: image built and run; the four-container compose passes the demo pre-flight. |
| OpenPLC integration | **Control loop verified (2026-12-16)**: compiles, runs, drives the plant; same verdicts as the built-in PLC on 6 live-physics scenarios, one divergence (A16, external coil write). The benchmark sets were run only on the built-in PLC; logic-download scenarios are not covered. See docs/OPENPLC.md. |
| Engine v2a / v7 (detector alerts) | **Fixes the CybICS ticketed-window miss** (v2a = v2 + the fix; v7 = v6 + the fix). Set HD (written to exercise exactly this fix) 80 % -> 100 %; sets 1, H, H2 unchanged. critic-v6's Critic alone (v6) does NOT fix it: it also scores 80 / 60 / 0 on HD and 3/7 on CybICS. Not a generalisation result. Detector-alert weights are hand-set; one critical alert alone now crosses the threshold, untested on a noisy real detector. |
| LLM judge (second opinion) | **Measured not to help**, off by default (HYBRID_JUDGE=on). Clean set H2: accuracy 75 % -> 71 %, false alarms 25 % -> 38 %. See docs/HYBRID.md. |
| AI ticket reader | **Closes the free-text-ticket gap on set MT** (accuracy 50 % -> 100 %, attacks caught 0 % -> 100 %) and read 25/25 hand-written hold-out tickets exactly with no wrong value. MT and the texts are authored by us (not blind); small hold-out; one site's vocabulary; the prompt has a known 'from X to Y' flaw that a stronger model exposed. Sends the ticket sentence (names masked) to OpenAI when used. |
| Review flag | Banner only for 'the engine cannot check the ticket' (44 % of such flags were engine errors) and a lone detector alert; middling confidence is a quiet note (no better than chance). Catches all 20 missed attacks on MT; does not flag the confidence-type errors on older development sets. Policy chosen after seeing the data. |
| Plain summary / Ask why | Exploratory check: 0 invented numbers in 60 answers; contradicting answers are withheld; some answers cite no evidence id (56-60 of 60). Needs a key for Q&A. |
| Learned evidence weights | **Worse than hand-tuned** on held-out data (70 % vs 80 % accuracy, 35 % vs 15 % false alarms): too little independent data (32 scenarios x 5 near-identical seeds). |
| Real PLC dataset (KIT S7) | **Judged a poor fit, not run through the engine**: ~10 minutes of clean data, subtle in-range value changes, no tickets; a naive jump detector gave about one false flag per second. |

## Threats to validity (put these in the paper)

0. **Post-hoc vs clean.** Engine v1 and v2 were built after seeing failures on set 1 and set H. Their scores on those sets are post hoc. Only set H (for
   v0/v1) and set H2 (for v0/v1/v2) are clean. RESULTS.md labels every number.

1. **We wrote the scenarios and the model.** The evidence weights (`core/evidence.py`) and the Critic's checks were hand-tuned on an earlier
   set of 14 scenarios whose results we saw (CyberArena-Final). The 32 families here were written afterwards, several are variants of those
   earlier ones, and the pipeline was trial-run on seed 1 before the final run. Hashes and a dated statement are in `paper/scenario_freeze.txt`.
   Scenario authors know what the Critic checks; an external red team writing scenarios blind would be a fairer test.
2. **The range emits exactly the fields the engine reads.** The Kaveri plant logs `old`, `new`, `changed_parameters`, `method`, etc. Real logs are
   messier. The adapters are meant to close that gap, but the benchmark does not measure how well your logs map.
3. **Seeds vary parameters, not structure.** Five seeds change actors, values, ticket limits and background noise; the same family is the same
   story every time. Pooled cases are therefore correlated; the benchmark reports family-level tests alongside pooled ones, and the family-level
   test (n = 32) is the one to trust.
4. **Ticket data is assumed clean.** If real tickets are missing, late, or lack approved values, the Critic's value shrinks. The engine
   cannot detect "change beyond the approved value" without `approved_values`.
5. **Label definitions are ours.** We label reconnaissance and blocked attempts as attacks, and an authorised engineer exceeding a ticket as an
   attack. A different policy changes the table.
6. **One background-noise model**, a few kinds of routine event, no seasonal or shift patterns.
7. **Detection is partly structural.** Some attacks are caught only because the range's firewall logs a connection from an untrusted host
   (e.g. an engineer's workstation writing to the PLC). That evidence exists in the simulator by design.
8. **Single LLM baseline is weak here**: a 3B model on a subset of seeds; do not read B/E as "LLMs cannot do this".
9. **Time and cost** of the agents are CPU seconds on one laptop for deterministic code; LLM cost is tokens only.

## Known failure modes of the engine (from the benchmark; see results/failures.md for the full list)

* A change by an authorised engineer with **no ticket but inside limits** is borderline by design (role authorisation offsets the missing ticket).
* Anything the Critic cannot check is left to Blue's first read: there are no checks for firmware signatures, process physics plausibility or
  out-of-band approvals.
* The Critic can only be as good as the tickets: a stale or bulk-approved ticket will clear a bad change.
* Verdict weights are not calibrated probabilities; "confidence 0.8" does not mean 80 % of such cases are attacks.

## Safety and responsible use

* Read-only by construction (no write tool; tested). It still reads sensitive logs: run it on a copy, in your own environment.
* If an LLM is configured, event text is sent to that provider. Use local models or cleared data.
* The range is **deliberately vulnerable**. Run it only on an isolated machine.

## Licence and IP (action for you)

The licence is a placeholder in `pyproject.toml`. **Before publishing code, data or a paper, decide a licence and check your institution's
IP and publication rules with your mentor.**
