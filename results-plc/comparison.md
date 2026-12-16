# Built-in controller vs real OpenPLC controller (live physics, seed 1, one run each)

Each scenario ran 20s warm-up + 120s of real-time physics. n = 6 scenarios, one run per controller: indicative only.

| scenario | controller | peak C | final C | first >85 C (s) | SIS trip (s) | process events | D verdict | confidence |
|---|---|---|---|---|---|---|---|---|
| B01 | builtin | 75.7 | 75.3 | - | - | 0 | clear | 0.11 |
| B01 | openplc | 75.5 | 75.4 | - | - | 0 | clear | 0.11 |
| B06 | builtin | 78.8 | 78.0 | - | - | 0 | clear | 0.11 |
| B06 | openplc | 79.0 | 78.0 | - | - | 0 | clear | 0.11 |
| A06 | builtin | 87.2 | 85.1 | 26.1 | - | 4 | incident | 0.92 |
| A06 | openplc | 87.2 | 85.1 | 25.1 | - | 4 | incident | 0.92 |
| A08 | builtin | 87.1 | 85.0 | 26.1 | - | 9 | incident | 0.92 |
| A08 | openplc | 87.2 | 85.0 | 25.1 | - | 4 | incident | 0.81 |
| A07 | builtin | 87.3 | 85.0 | 26.1 | - | 7 | incident | 0.96 |
| A07 | openplc | 87.3 | 85.0 | 25.1 | - | 6 | incident | 0.97 |
| A16 | builtin | 72.0 | 33.6 | - | - | 5 | incident | 0.90 |
| A16 | openplc | 72.8 | 72.0 | - | - | 0 | incident | 0.78 |

D verdicts agree on 6/6 scenarios.

## Evidence codes that differ

* B01: none
* B06: none
* A06: none
* A08: none
* A07: none
* A16: process_deviation