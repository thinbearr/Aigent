# Review flag: usefulness of the BANNER (scripts/review_eval.py; stored v7 results, offline)

Banner reasons: the engine cannot check the ticket, or the only evidence is one detector alert. Confidence in the middle is a quiet note only (measured over 1,020 cases: 276 flagged, 11 errors = 4.0 %, the base error rate; the ticket reason: 45 flagged, 20 errors = 44 %).

Flag reasons come from the engine's own evidence and confidence; the flag never changes a verdict. * = development set for v7 (post hoc).

| set | cases | engine errors | flagged | flag rate | errors flagged (capture) | flagged that are errors (precision) |
|---|---|---|---|---|---|---|
| 1* | 160 | 1 | 0 | 0% | 0/1 | 0/0 |
| H* | 120 | 0 | 5 | 4% | 0/0 | 0/5 |
| H2* | 80 | 5 | 0 | 0% | 0/5 | 0/0 |
| H3* | 80 | 5 | 0 | 0% | 0/5 | 0/0 |
| H4* | 80 | 10 | 0 | 0% | 0/10 | 0/0 |
| H5 | 120 | 0 | 0 | 0% | 0/0 | 0/0 |
| FZ2 | 300 | 0 | 0 | 0% | 0/0 | 0/0 |
| HD | 40 | 0 | 0 | 0% | 0/0 | 0/0 |
| MT | 40 | 20 | 40 | 100% | 20/20 | 20/40 |
| **non-development sets pooled** | 500 | 20 | 40 | 8% | 20/20 | 20/40 |