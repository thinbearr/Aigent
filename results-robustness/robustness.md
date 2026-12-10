# Robustness experiments

Engine v2; 360 cases (set 1, held-out sets H and H2, seeds [1, 2, 3, 4, 5]).

## 1. Weight sensitivity (100 draws, every weight x U[0.5, 1.5], threshold U[0.5, 0.7])

| Set | System | accuracy median | 5th-95th percentile | false-alarm median | recall median | draws where D > C |
|---|---|---|---|---|---|---|
| 1 | C | 72% | 58%-78% | 28% | 79% |  |
| 1 | D | 91% | 77%-97% | 6% | 91% | 100% |
| H | C | 73% | 62%-79% | 45% | 92% |  |
| H | D | 96% | 83%-100% | 0% | 92% | 99% |
| H2 | C | 64% | 46%-81% | 25% | 75% |  |
| H2 | D | 69% | 61%-81% | 25% | 75% | 63% |

## 2. Ticket quality (D, all cases pooled; repeated 3x at intermediate rates)

Reference: C (no Critic, ignores tickets) accuracy 77%, false alarms 37%, recall 92% (all sets).

| Degradation | rate | D accuracy (all) | D recall (all) | D false alarms (all) | set 1: acc / FA | set H: acc / FA | set H2: acc / FA |
|---|---|---|---|---|---|---|---|
| drop_values | 0.00 | 94% | 94% | 6% | 99% / 0% | 100% / 0% | 75% / 25% |
| drop_values | 0.25 | 94% | 93% | 5% | 99% / 0% | 99% / 1% | 76% / 22% |
| drop_values | 0.50 | 93% | 91% | 5% | 98% / 0% | 97% / 4% | 77% / 16% |
| drop_values | 0.75 | 91% | 86% | 4% | 96% / 0% | 97% / 0% | 73% / 17% |
| drop_values | 1.00 | 91% | 84% | 3% | 95% / 0% | 96% / 0% | 75% / 12% |
| drop_ticket | 0.00 | 94% | 94% | 6% | 99% / 0% | 100% / 0% | 75% / 25% |
| drop_ticket | 0.25 | 90% | 95% | 15% | 95% / 8% | 91% / 17% | 77% / 27% |
| drop_ticket | 0.50 | 87% | 97% | 24% | 90% / 18% | 86% / 29% | 81% / 26% |
| drop_ticket | 0.75 | 82% | 98% | 34% | 85% / 29% | 80% / 40% | 80% / 35% |
| drop_ticket | 1.00 | 78% | 99% | 43% | 81% / 38% | 73% / 53% | 81% / 38% |
| late | 0.00 | 94% | 94% | 6% | 99% / 0% | 100% / 0% | 75% / 25% |
| late | 0.25 | 91% | 96% | 13% | 95% / 8% | 95% / 10% | 78% / 28% |
| late | 0.50 | 85% | 97% | 26% | 89% / 20% | 85% / 30% | 78% / 32% |
| late | 0.75 | 81% | 98% | 36% | 85% / 30% | 78% / 43% | 78% / 37% |
| late | 1.00 | 78% | 99% | 43% | 81% / 38% | 73% / 53% | 81% / 38% |
| wrong_assignee | 0.00 | 94% | 94% | 6% | 99% / 0% | 100% / 0% | 75% / 25% |
| wrong_assignee | 0.25 | 91% | 94% | 11% | 96% / 6% | 95% / 8% | 75% / 28% |
| wrong_assignee | 0.50 | 89% | 93% | 16% | 96% / 8% | 88% / 19% | 76% / 28% |
| wrong_assignee | 0.75 | 87% | 94% | 20% | 94% / 12% | 87% / 21% | 74% / 34% |
| wrong_assignee | 1.00 | 84% | 94% | 26% | 90% / 19% | 82% / 28% | 75% / 38% |
| blanket | 0.00 | 94% | 94% | 6% | 99% / 0% | 100% / 0% | 75% / 25% |
| blanket | 0.25 | 92% | 90% | 6% | 97% / 0% | 100% / 0% | 70% / 25% |
| blanket | 0.50 | 90% | 86% | 6% | 95% / 0% | 100% / 0% | 66% / 25% |
| blanket | 0.75 | 88% | 81% | 6% | 93% / 0% | 100% / 0% | 58% / 25% |
| blanket | 1.00 | 86% | 78% | 6% | 91% / 0% | 100% / 0% | 55% / 25% |

## 3. Forged tickets (D, all cases pooled)

| Condition | attack cases with a forged ticket | D recall (all) | D false alarms (all) | set 1 recall | set H recall | set H2 recall |
|---|---|---|---|---|---|---|
| no forgery, no signatures | 0 | 94% | 6% | 99% | 100% | 75% |
| forged ticket, no signatures | 175 | 33% | 6% | 24% | 58% | 12% |
| forged unsigned ticket, policy require | 175 | 94% | 6% | 99% | 100% | 75% |
| forged ticket signed with attacker's key, policy warn | 175 | 94% | 6% | 100% | 100% | 75% |
| forged ticket signed with a STOLEN issuer key, policy require | 175 | 33% | 6% | 24% | 58% | 12% |
