# Dual-mode benchmark (engine v7, seed 1, 2026-12-16 21:25)

Same stored cases for every system; ground truth read after all systems answered. Wilson 95% intervals in brackets. Small n: read the intervals, not the point values.

## Set H5: 24 cases, 12 attacks. Status: clean (frozen before v7)

| System | Accuracy | Precision | Recall | False alarms | F1 | MCC | Alerts cut vs rules | s/alert | tokens | errors |
|---|---|---|---|---|---|---|---|---|---|---|
| Rule-based detector | 58% [39%–76%] | 55% | 100% [76%–100%] | 83% [55%–95%] | 71% | 0.30 | 0% | 0.00 | 0 | 0 |
| Agents, no Critic | 79% [60%–91%] | 71% | 100% [76%–100%] | 42% [19%–68%] | 83% | 0.64 | 50% | 0.00 | 0 | 0 |
| Agents + Critic (plain engine) | 100% [86%–100%] | 100% | 100% [76%–100%] | 0% [0%–24%] | 100% | 1.00 | 100% | 0.00 | 0 | 0 |
| LangGraph, AI off | 100% [86%–100%] | 100% | 100% [76%–100%] | 0% [0%–24%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| LangGraph, AI helper on | 100% [86%–100%] | 100% | 100% [76%–100%] | 0% [0%–24%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| Single LLM + same records | 50% [31%–69%] | 50% | 8% [1%–35%] | 8% [1%–35%] | 14% | 0.00 | 90% | 2.36 | 25157 | 0 |

Exact McNemar (discordant pairs, two-sided p): D vs A: {'a_only': 10, 'b_only': 0, 'p': 0.001953125}; G-off vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs G-off: {'a_only': 0, 'b_only': 0, 'p': 1.0}; E vs D: {'a_only': 0, 'b_only': 12, 'p': 0.00048828125}

## Set FZ2: 300 cases, 185 attacks. Status: clean (frozen before v7)

| System | Accuracy | Precision | Recall | False alarms | F1 | MCC | Alerts cut vs rules | s/alert | tokens | errors |
|---|---|---|---|---|---|---|---|---|---|---|
| Rule-based detector | 62% [56%–67%] | 62% | 100% [98%–100%] | 100% [97%–100%] | 76% | – | 0% | 0.00 | 0 | 0 |
| Agents, no Critic | 65% [59%–70%] | 72% | 71% [64%–77%] | 44% [36%–53%] | 71% | 0.26 | 56% | 0.00 | 0 | 0 |
| Agents + Critic (plain engine) | 100% [99%–100%] | 100% | 100% [98%–100%] | 0% [0%–3%] | 100% | 1.00 | 100% | 0.00 | 0 | 0 |
| LangGraph, AI off | 100% [99%–100%] | 100% | 100% [98%–100%] | 0% [0%–3%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| LangGraph, AI helper on | 100% [99%–100%] | 100% | 100% [98%–100%] | 0% [0%–3%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| Single LLM + same records | 50% [44%–56%] | 83% | 24% [18%–30%] | 8% [4%–14%] | 37% | 0.20 | 92% | 2.24 | 312927 | 0 |

Exact McNemar (discordant pairs, two-sided p): D vs A: {'a_only': 115, 'b_only': 0, 'p': 4.81482486096809e-35}; G-off vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs G-off: {'a_only': 0, 'b_only': 0, 'p': 1.0}; E vs D: {'a_only': 0, 'b_only': 150, 'p': 1.401298464324817e-45}

## Set HD: 8 cases, 4 attacks. Status: development / purpose-built: do not quote as generalisation

| System | Accuracy | Precision | Recall | False alarms | F1 | MCC | Alerts cut vs rules | s/alert | tokens | errors |
|---|---|---|---|---|---|---|---|---|---|---|
| Rule-based detector | 50% [22%–78%] | 50% | 100% [51%–100%] | 100% [51%–100%] | 67% | – | 0% | 0.00 | 0 | 0 |
| Agents, no Critic | 62% [31%–86%] | 60% | 75% [30%–95%] | 50% [15%–85%] | 67% | 0.26 | 50% | 0.00 | 0 | 0 |
| Agents + Critic (plain engine) | 100% [68%–100%] | 100% | 100% [51%–100%] | 0% [0%–49%] | 100% | 1.00 | 100% | 0.00 | 0 | 0 |
| LangGraph, AI off | 100% [68%–100%] | 100% | 100% [51%–100%] | 0% [0%–49%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| LangGraph, AI helper on | 100% [68%–100%] | 100% | 100% [51%–100%] | 0% [0%–49%] | 100% | 1.00 | 100% | 0.01 | 0 | 0 |
| Single LLM + same records | 88% [53%–98%] | 100% | 75% [30%–95%] | 0% [0%–49%] | 86% | 0.77 | 100% | 2.27 | 8390 | 0 |

Exact McNemar (discordant pairs, two-sided p): D vs A: {'a_only': 4, 'b_only': 0, 'p': 0.125}; G-off vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs G-off: {'a_only': 0, 'b_only': 0, 'p': 1.0}; E vs D: {'a_only': 0, 'b_only': 1, 'p': 1.0}

## Set MT: 8 cases, 4 attacks. Status: development / purpose-built: do not quote as generalisation

| System | Accuracy | Precision | Recall | False alarms | F1 | MCC | Alerts cut vs rules | s/alert | tokens | errors |
|---|---|---|---|---|---|---|---|---|---|---|
| Rule-based detector | 50% [22%–78%] | 50% | 100% [51%–100%] | 100% [51%–100%] | 67% | – | 0% | 0.00 | 0 | 0 |
| Agents, no Critic | 50% [22%–78%] | – | 0% [0%–49%] | 0% [0%–49%] | – | – | 100% | 0.00 | 0 | 0 |
| Agents + Critic (plain engine) | 50% [22%–78%] | – | 0% [0%–49%] | 0% [0%–49%] | – | – | 100% | 0.00 | 0 | 0 |
| LangGraph, AI off | 50% [22%–78%] | – | 0% [0%–49%] | 0% [0%–49%] | – | – | 100% | 0.01 | 0 | 0 |
| LangGraph, AI helper on | 100% [68%–100%] | 100% | 100% [51%–100%] | 0% [0%–49%] | 100% | 1.00 | 100% | 1.97 | 0 | 0 |
| Single LLM + same records | 62% [31%–86%] | 100% | 25% [5%–70%] | 0% [0%–49%] | 40% | 0.38 | 100% | 2.15 | 8240 | 0 |

Exact McNemar (discordant pairs, two-sided p): D vs A: {'a_only': 4, 'b_only': 4, 'p': 1.0}; G-off vs D: {'a_only': 0, 'b_only': 0, 'p': 1.0}; G-hyb vs D: {'a_only': 4, 'b_only': 0, 'p': 0.125}; G-hyb vs G-off: {'a_only': 4, 'b_only': 0, 'p': 0.125}; E vs D: {'a_only': 1, 'b_only': 0, 'p': 1.0}
