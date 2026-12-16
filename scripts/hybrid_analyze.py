"""Compare escalation policies OFFLINE on the LLM answers collected by hybrid_collect.py (no API calls).

    python scripts/hybrid_analyze.py results-hybrid/set1.json [more.json ...]

Each policy decides, per case, whether the LLM would have been asked; if so the stored answer goes through the same guardrails as production and is
added to the engine's score exactly as the graph does. Reports accuracy / recall / false alarms against ground truth, how often the LLM is called
and the resulting mean latency. Ground truth is used only here, to score.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cyberarena.bench import stats                                  # noqa: E402
from cyberarena.core import evidence                                # noqa: E402
from cyberarena.hybrid import policy                                # noqa: E402
from cyberarena.hybrid.config import HybridConfig                   # noqa: E402

BASE = HybridConfig()


def conf_of(items, extra=0.0):
    return 1 / (1 + math.exp(-((evidence.BIAS + sum(i["weight"] for i in items) + extra) / evidence.TEMP)))


def decide(row, escalate: bool, cfg=BASE, raise_only=False):
    items = row["det"]["evidence"]
    if not escalate or row["llm"]["error"] or row["llm"]["skipped"] or not row["llm"]["verdict"]:
        return row["det"]["incident"], 0
    w, _ = policy.apply_guardrails(row["llm"]["verdict"], row["llm"]["strength"], row["llm"]["cited"] or [], items, cfg)
    if raise_only and w < 0:
        w = 0.0
    return conf_of(items, w) >= evidence.THRESHOLD, 1


def policies():
    def band(lo, hi):
        return lambda r: lo <= r["det"]["confidence"] <= hi
    P = {
        "D  deterministic (no LLM)": (lambda r: False, False),
        "L  LLM verdict alone (every case)": None,
        "H* hybrid, LLM on every case": (lambda r: True, False),
        "H1 default policy (band .40-.70 + ticket/alert gaps)": (lambda r: r["policy"]["escalate"], False),
        "H2 band .40-.70 only": (band(.40, .70), False),
        "H3 band .35-.75": (band(.35, .75), False),
        "H4 band .45-.65": (band(.45, .65), False),
        "H5 confidence < .70 (anything not clearly an incident)": (lambda r: r["det"]["confidence"] < .70, False),
        "H6 cleared alerts only (verdict = no incident)": (lambda r: not r["det"]["incident"], False),
        "H7 H1, LLM may only RAISE suspicion": (lambda r: r["policy"]["escalate"], True),
        "H8 cleared alerts only, LLM may only RAISE": (lambda r: not r["det"]["incident"], True),
    }
    return P


def evaluate(rows, name, spec):
    if spec is None:                                                     # LLM alone: its verdict is the answer; uncertain falls back to the engine
        pred = [(r["llm"]["verdict"] == "incident") if r["llm"]["verdict"] in ("incident", "benign") else r["det"]["incident"] for r in rows]
        calls = len(rows)
    else:
        fn, raise_only = spec
        res = [decide(r, fn(r), raise_only=raise_only) for r in rows]
        pred, calls = [p for p, _ in res], sum(c for _, c in res)
    m = stats.metrics((r["attack"], p) for r, p in zip(rows, pred))
    ls = [r["llm"]["seconds"] or 0 for r in rows if r["llm"]["seconds"]]
    lat = (sum(r["det"]["seconds"] for r in rows) + (calls / max(1, len(rows))) * len(rows) * (sum(ls) / max(1, len(ls)))) / len(rows)
    return m, calls, lat


def main():
    rows = []
    for p in sys.argv[1:]:
        d = json.loads(Path(p).read_text(encoding="utf8"))
        rows += d["rows"]
        model = d["model"]
    sets = sorted({r["set"] for r in rows})
    ok = sum(1 for r in rows if r["llm"]["verdict"])
    print(f"model {model}; sets {sets}; {len(rows)} cases, {ok} with an LLM answer\n")
    print(f"{'policy':58s} {'acc':>5s} {'recall':>7s} {'FPR':>5s} {'LLM calls':>10s} {'mean s/alert':>13s}")
    for name, spec in policies().items():
        m, calls, lat = evaluate(rows, name, spec)
        print(f"{name:58s} {stats.pct(m['accuracy']):>5s} {stats.pct(m['recall']):>7s} {stats.pct(m['fpr']):>5s} {f'{calls} ({100*calls/len(rows):.0f}%)':>10s} {lat:>12.2f}s")


if __name__ == "__main__":
    main()
