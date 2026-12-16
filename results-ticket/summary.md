# Ticket reader: scores (scripts/ticket_eval.py)

Engine v7, system D. Set MT and the corpora were written by the project's authors to exercise the reader (not blind); the template corpus shares templates with MT (not independent). The hold-out texts use different wording.

## Extraction (exact = every parameter and value right; wrong = any wrong value applied; widen = a LARGER-than-true or unmentioned value applied; abstain = a true value existed but none was applied), %

| model | text set | n | exact | wrong value applied | widened | abstained | tokens/ticket | s/ticket |
|---|---|---|---|---|---|---|---|---|
| gpt-4.1-mini | holdout (hand-written, 25) | 25 | 100 | 0 | 0 | 0 | 489 | 2.12 |
| gpt-4.1-mini | templates (120) | 120 | 100 | 0 | 0 | 0 | 483 | 1.59 |
| gpt-4.1-mini | MT tickets (40) | 40 | 100 | 0 | 0 | 0 | 537 | 1.86 |
| gpt-4.1 | holdout (hand-written, 25) | 25 | 88 | 0 | 0 | 4 | 493 | 1.64 |
| gpt-4.1 | templates (120) | 120 | 100 | 0 | 0 | 0 | 486 | 1.46 |
| gpt-4.1 | MT tickets (40) | 40 | 100 | 0 | 0 | 0 | 541 | 1.62 |
| gpt-5.4 | holdout (hand-written, 25) | 25 | 88 | 4 | 4 | 8 | 571 | 4.76 |
| gpt-5.4 | templates (120) | 120 | 99 | 1 | 1 | 0 | 564 | 4.73 |
| gpt-5.4 | MT tickets (40) | 40 | 100 | 0 | 0 | 0 | 626 | 6.66 |
| oracle | holdout (hand-written, 25) | 25 | 100 | 0 | 0 | 0 | 0 | 0.00 |
| oracle | templates (120) | 120 | 100 | 0 | 0 | 0 | 0 | 0.00 |
| oracle | MT tickets (40) | 40 | 100 | 0 | 0 | 0 | 0 | 0.00 |

## Verdicts on set MT (40 cases: 20 attack, 20 benign), accuracy / recall / false alarms, %

| reader | accuracy | recall | false alarms | MT tickets read exactly |
|---|---|---|---|---|
| none (today's engine) | 50 | 0 | 0 | n/a |
| gpt-4.1-mini | 100 | 100 | 0 | 100 |
| gpt-4.1 | 100 | 100 | 0 | 100 |
| gpt-5.4 | 100 | 100 | 0 | 100 |
| oracle (perfect reader: the ceiling) | 100 | 100 | 0 | 100 |