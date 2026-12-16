"""Collect the LLM adjudicator's answer for EVERY case of a benchmark set (real OpenAI calls, cached), so escalation policies can be compared offline.

    python scripts/hybrid_collect.py --set 1 --out results-hybrid/set1.json

For each case it stores the deterministic verdict and evidence, the policy's would-be routing, and the LLM's answer. Nothing about ground truth is sent to the
LLM (the payload is the redacted evidence only). Cost is printed at the end as token counts; prices are not assumed.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
SETS = {"1": ROOT / "results/cases", "H": ROOT / "results-h/v1/cases", "H2": ROOT / "results-h2/v2/cases", "HD": ROOT / "results-hd/cases",
        "H3": ROOT / "results-h3/cases", "H4": ROOT / "results-h4/cases"}   # H3, H4: critic-v6 branch sets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=list(SETS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--engine", default="v2a", help="engine version the deterministic part runs under (v2a = the version the first collection used)")
    a = ap.parse_args()

    from cyberarena import envfile, hybrid
    from cyberarena.bench import runner
    from cyberarena.core import engine, llm, site as sitemod, version
    from cyberarena.hybrid import policy
    from cyberarena.hybrid.config import HybridConfig
    envfile.load()
    llm.set_narration(False)
    version.set_engine(a.engine)
    site = sitemod.load(runner.KAVERI_SITE)
    default_cfg = HybridConfig.from_env()
    all_cfg = HybridConfig(band_lo=0.0, band_hi=1.0, max_calls=10 ** 6, redact=default_cfg.redact, model=default_cfg.model)    # ask the LLM about every case
    cases = sorted(p for seed in sorted(SETS[a.set].glob("seed-*")) for p in seed.iterdir() if (p / "truth.json").exists())

    def one(p: Path):
        truth = json.loads((p / "truth.json").read_text(encoding="utf8"))
        events, tickets = runner.load_case(p, site)
        w = dict(alert=engine.build_alert(events), events=events, hits=1)
        det = hybrid.run_case(site, tickets, w, mode="deterministic")
        has_text = any(t.valid and t.description for t in tickets.tickets)
        esc, reasons = policy.should_escalate(det["evidence"], det["confidence"], default_cfg, ticket_has_text=has_text)
        t0 = time.perf_counter()
        r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=all_cfg)
        llm_ans = (r["hybrid"]["llm"] or {})
        return dict(set=a.set, family=truth["family"], seed=truth["seed"], attack=truth["attack"], hard=truth["hard"],
                    det=dict(incident=det["incident"], confidence=det["confidence"], seconds=det["hybrid"]["seconds"],
                             evidence=[dict(id=e["id"], code=e["code"], weight=e["weight"], source=e["source"]) for e in det["evidence"]]),
                    policy=dict(escalate=esc, reasons=reasons, ticket_has_text=has_text),
                    llm=dict(verdict=llm_ans.get("verdict"), strength=llm_ans.get("strength"), cited=llm_ans.get("cited"), weight=llm_ans.get("weight"),
                             notes=llm_ans.get("notes"), rationale=llm_ans.get("rationale"), error=llm_ans.get("error"), skipped=llm_ans.get("skipped"),
                             seconds=llm_ans.get("seconds"), tokens_in=llm_ans.get("tokens_in"), tokens_out=llm_ans.get("tokens_out"), cached=llm_ans.get("cached")),
                    hybrid_all=dict(incident=r["incident"], confidence=r["confidence"], seconds=round(time.perf_counter() - t0, 3)))

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, cases))
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(model=default_cfg.model, redaction=default_cfg.redact, set=a.set, wall_seconds=round(time.time() - t0, 1), rows=rows)), encoding="utf8")
    errs = sum(1 for r in rows if r["llm"]["error"] or r["llm"]["skipped"])
    print(f"{a.set}: {len(rows)} cases in {time.time() - t0:.0f}s, LLM errors/skips {errs}, tokens in {sum(r['llm']['tokens_in'] or 0 for r in rows)} out {sum(r['llm']['tokens_out'] or 0 for r in rows)}")


if __name__ == "__main__":
    main()
