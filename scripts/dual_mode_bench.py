"""Benchmark the two modes of the LangGraph engine against the baselines a practitioner would actually compare with.

    CYBERARENA_ENGINE=v7 python scripts/dual_mode_bench.py [--llm-baseline] [--sets H5 FZ2 HD MT] [--seed 1]

Systems (all on identical stored cases, 1 seed unless told otherwise; ground truth is read only after every system has answered):
  A      rule-based detector alone (what a SIEM / IDS rule set gives you)
  C      multi-agent investigation without the Critic (evidence only)
  D      agents + Critic, plain engine call (the reference)
  G-off  the same investigation through the LangGraph graph with the AI switched off (dual mode: off)
  G-hyb  the LangGraph graph with the AI helper on (dual mode: hybrid; the AI reads free-text tickets, flags cases; the engine still decides)
  E      one LLM given the same records, no agents (the "just ask ChatGPT" baseline); only with --llm-baseline (uses your API key; tokens are counted)
Metrics: accuracy, precision, recall, F1, false-alarm rate, Matthews correlation (MCC), alert reduction vs the rule detector, seconds per alert,
tokens; 95% Wilson intervals; exact McNemar tests between systems. Written to results-dual/.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)
for _l in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:        # the key stays in this process only
    if "=" in _l and not _l.startswith("#"):
        k, v = _l.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))

from cyberarena.bench import runner, stats                                    # noqa: E402
from cyberarena.core import engine, investigate, llm, site as sitemod, systems, version   # noqa: E402

SETS = {"H5": "results-h5/cases", "FZ2": "results-fz2/cases", "HD": "results-hd/cases", "MT": "results-mt/cases", "H3": "results-h3/cases", "1": "results/cases"}
CLEAN = {"H5", "FZ2"}           # frozen before the v7 engine ran on them (see results-merge/comparison.md); the rest are development / purpose-built sets


def sys_g(mode):
    def fn(site, tickets, events, alert):
        from cyberarena.hybrid import investigate_run
        t0 = time.perf_counter()
        run = investigate_run(site, tickets, events, alert=alert, critic=True, run_id="B", mode=mode)
        return dict(incident=bool(run.verdict), confidence=run.report["confidence"], tool_calls=run.tool_calls, seconds=time.perf_counter() - t0)
    return fn


def sys_g_hybrid(site, tickets, events, alert):
    from cyberarena.hybrid import service
    t0 = time.perf_counter()
    r = service.run_case(site, tickets, dict(alert=alert, events=events, hits=1), mode="hybrid", critic=True)
    h = r["hybrid"]
    tok = sum(x.get("tokens_in", 0) + x.get("tokens_out", 0) for x in [(h.get("llm") or {})])
    return dict(incident=r["incident"], confidence=r["confidence"], tool_calls=r["tool_calls"], seconds=time.perf_counter() - t0,
                review=bool((r.get("review") or {}).get("advised")), tokens=tok)


def mcc(m):
    tp, fp, tn, fn = m["tp"], m["fp"], m["tn"], m["fn"]
    d = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return None if d == 0 else (tp * tn - fp * fn) / d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="+", default=["H5", "FZ2", "HD", "MT"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--llm-baseline", action="store_true")
    ap.add_argument("--out", default="results-dual")
    a = ap.parse_args()
    site = sitemod.load(runner.KAVERI_SITE)
    llm.set_narration(False)
    keys = ["A", "C", "D", "G-off", "G-hyb"] + (["E"] if a.llm_baseline else [])
    if a.llm_baseline and not os.environ.get("OPENAI_API_KEY"):
        sys.exit("--llm-baseline needs OPENAI_API_KEY in .env")
    if a.llm_baseline:                                                      # one LLM baseline, same cheap model as the AI helper
        os.environ.update(LLM_BASE_URL="https://api.openai.com/v1", LLM_API_KEY=os.environ["OPENAI_API_KEY"], LLM_MODEL=os.environ.get("HYBRID_MODEL", "gpt-4.1-mini"))
    fns = {"A": systems.SYSTEMS["A"]["fn"], "C": systems.SYSTEMS["C"]["fn"], "D": systems.SYSTEMS["D"]["fn"], "G-off": sys_g("deterministic"), "G-hyb": sys_g_hybrid, "E": systems.SYSTEMS["E"]["fn"]}
    from cyberarena.hybrid import mode as modeswitch
    out = dict(engine=version.engine(), seed=a.seed, sets={}, started=time.strftime("%Y-%m-%d %H:%M"))
    for name in a.sets:
        cases = ROOT / SETS[name] / f"seed-{a.seed}"
        rows = []
        for cd in sorted(cases.iterdir()):
            if not (cd / "truth.json").exists():
                continue
            events, tickets = runner.load_case(cd, site)
            alert = engine.build_alert(events)
            res = {}
            for k in keys:
                u0, t0 = llm.usage(), time.perf_counter()
                try:
                    modeswitch.set("off" if k == "G-off" else "hybrid")
                    res[k] = fns[k](site, tickets, events, alert)
                except Exception as exc:
                    res[k] = dict(error=f"{type(exc).__name__}: {exc}"[:160], incident=False)
                res[k].setdefault("seconds", time.perf_counter() - t0)
                u1 = llm.usage()
                if k == "E":
                    res[k]["tokens"] = (u1["prompt_tokens"] - u0["prompt_tokens"]) + (u1["completion_tokens"] - u0["completion_tokens"])
            truth = json.loads((cd / "truth.json").read_text(encoding="utf8"))
            rows.append(dict(family=truth["family"], attack=truth["attack"], results=res))
        modeswitch.set("hybrid")
        table = {}
        for k in keys:
            rr = [dict(attack=r["attack"], incident=r["results"][k]["incident"], correct=r["results"][k]["incident"] == r["attack"]) for r in rows]
            m = stats.metrics([(x["attack"], x["incident"]) for x in rr])
            m["mcc"] = mcc(m)
            m["seconds_mean"] = sum(r["results"][k]["seconds"] for r in rows) / max(1, len(rows))
            m["tokens"] = sum(r["results"][k].get("tokens", 0) for r in rows)
            m["errors"] = sum(1 for r in rows if "error" in r["results"][k])
            m["review_flags"] = sum(1 for r in rows if r["results"][k].get("review"))
            table[k] = m
        fpa = table["A"]["fp"]
        for k in keys:
            table[k]["alert_reduction"] = None if not fpa else (fpa - table[k]["fp"]) / fpa
        tests = {}
        for x, y in (("D", "A"), ("G-off", "D"), ("G-hyb", "D"), ("G-hyb", "G-off")) + ((("E", "D"),) if a.llm_baseline else ()):
            ca = [r["results"][x]["incident"] == r["attack"] for r in rows]; cb = [r["results"][y]["incident"] == r["attack"] for r in rows]
            tests[f"{x} vs {y}"] = stats.mcnemar_exact(ca, cb)
        out["sets"][name] = dict(n=len(rows), attacks=sum(r["attack"] for r in rows), status="clean (frozen before v7)" if name in CLEAN else "development / purpose-built: do not quote as generalisation",
                                 table=table, tests=tests, rows=rows)
        print(f"{name}: {len(rows)} cases done", flush=True)
    d = ROOT / a.out; d.mkdir(exist_ok=True)
    (d / "results.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf8")
    write_report(out, keys, d / "report.md")
    print("wrote", d / "report.md")


NAMES = {"A": "Rule-based detector", "C": "Agents, no Critic", "D": "Agents + Critic (plain engine)", "G-off": "LangGraph, AI off", "G-hyb": "LangGraph, AI helper on", "E": "Single LLM + same records"}


def write_report(out, keys, path):
    p = lambda x: "–" if x is None else f"{round(100 * x)}%"
    L = [f"# Dual-mode benchmark (engine {out['engine']}, seed {out['seed']}, {out['started']})", "",
         "Same stored cases for every system; ground truth read after all systems answered. Wilson 95% intervals in brackets. Small n: read the intervals, not the point values.", ""]
    for name, s in out["sets"].items():
        L += [f"## Set {name}: {s['n']} cases, {s['attacks']} attacks. Status: {s['status']}", "",
              "| System | Accuracy | Precision | Recall | False alarms | F1 | MCC | Alerts cut vs rules | s/alert | tokens | errors |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for k in keys:
            m = s["table"][k]
            ci = lambda v, c: f"{p(v)} [{p(c[0])}–{p(c[1])}]" if c else p(v)
            L.append(f"| {NAMES[k]} | {ci(m['accuracy'], m['accuracy_ci'])} | {p(m['precision'])} | {ci(m['recall'], m['recall_ci'])} | {ci(m['fpr'], m['fpr_ci'])} | {p(m['f1'])} | "
                     f"{'–' if m['mcc'] is None else f'{m['mcc']:.2f}'} | {p(m['alert_reduction'])} | {m['seconds_mean']:.2f} | {m['tokens']} | {m['errors']} |")
        L += ["", "Exact McNemar (discordant pairs, two-sided p): " + "; ".join(f"{k}: {v}" for k, v in s["tests"].items()), ""]
    path.write_text("\n".join(L), encoding="utf8")


if __name__ == "__main__":
    main()
