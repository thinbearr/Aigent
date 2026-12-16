# Engine comparison after merging critic-v6 (written by scripts/merge_matrix.py)

Cells are D (agents + Critic): accuracy / recall / false alarms, %. **Bold = clean for that engine** (the set was not used to develop it); plain = development set, post hoc, do not quote.
v2 = the published baseline; v2a = v2 + detector-alert reading (hybrid/UI branch); v6 = the critic-v6 branch's best Critic; v7 = v6 + detector-alert reading.

| set | n | v2 | v2a | v6 | v7 | C (no Critic) v7 | A (rules) |
|---|---|---|---|---|---|---|---|
| 1 | 160 | 99 / 99 / 0 | 99 / 99 / 0 | 99 / 99 / 0 | 99 / 99 / 0 | 78 / 94 / 38 | 66 / 100 / 69 |
| H | 120 | 100 / 100 / 0 | 100 / 100 / 0 | 100 / 100 / 0 | 100 / 100 / 0 | 73 / 92 / 45 | 62 / 100 / 75 |
| H2 | 80 | **75 / 75 / 25** | **75 / 75 / 25** | 94 / 100 / 12 | 94 / 100 / 12 | 81 / 88 / 25 | 62 / 100 / 75 |
| H3 | 80 | **50 / 25 / 25** | **50 / 25 / 25** | 94 / 100 / 12 | 94 / 100 / 12 | 69 / 88 / 50 | 69 / 100 / 62 |
| H4 | 80 | **62 / 50 / 25** | **62 / 50 / 25** | 88 / 100 / 25 | 88 / 100 / 25 | 75 / 88 / 38 | 62 / 100 / 75 |
| H5 | 120 | **67 / 50 / 17** | **67 / 50 / 17** | **100 / 100 / 0** | **100 / 100 / 0** | 79 / 100 / 42 | 58 / 100 / 83 |
| FZ1 | 300 | **70 / 54 / 0** | **70 / 54 / 0** | 100 / 99 / 0 | 100 / 99 / 0 | 63 / 69 / 48 | 65 / 100 / 100 |
| FZ2 | 300 | **74 / 58 / 0** | **74 / 58 / 0** | **100 / 100 / 0** | **100 / 100 / 0** | 65 / 71 / 44 | 62 / 100 / 100 |
| HD | 40 | **80 / 60 / 0** | 100 / 100 / 0 | **80 / 60 / 0** | 100 / 100 / 0 | 62 / 75 / 50 | 50 / 100 / 100 |

## Pooled over each engine's own clean sets

| engine | clean sets | cases | accuracy (95% CI) | recall | false alarms |
|---|---|---|---|---|---|
| v2 | FZ1, FZ2, H2, H3, H4, H5, HD | 1000 | 70% (67%-72%) | 54% | 10% |
| v2a | FZ1, FZ2, H2, H3, H4, H5 | 960 | 69% (66%-72%) | 54% | 10% |
| v6 | FZ2, H5, HD | 460 | 98% (97%-99%) | 97% | 0% |
| v7 | FZ2, H5 | 420 | 100% (99%-100%) | 100% | 0% |

Pooled rows use DIFFERENT sets per engine (each engine's own clean sets), so they are not a like-for-like comparison. Use the per-set table for that.