"""Score the ticket reader: (1) how well it reads free-text tickets, per model; (2) what that does to the engine's verdicts on set MT.

    python scripts/ticket_eval.py --models gpt-4.1-mini gpt-4.1 gpt-5.4 --out results-ticket

Extraction is scored on: the hand-written hold-out texts (25, wording unlike the templates), the template corpus (120), and the 40 tickets inside set MT.
Safety metric: a WRONG value applied, and in particular a LARGER-than-true value (it would widen what the ticket approves). Verdicts: agents + Critic (system D, engine v7)
with no reader, with each model as reader, and with a perfect "oracle" reader (the ceiling). Ground truth is used only here, to score.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gpt-4.1-mini"])
    ap.add_argument("--out", default="results-ticket")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()

    from cyberarena import envfile
    from cyberarena.bench import runner, stats
    from cyberarena.core import engine, llm, site as sitemod, systems, version
    from cyberarena.core.schema import Ticket
    from cyberarena.core.tickets import TicketStore
    from cyberarena.hybrid import llmcall, ticket_reader
    from cyberarena.hybrid.config import HybridConfig
    from cyberarena.range import families_mt
    envfile.load(); llm.set_narration(False); version.set_engine("v7")
    site = sitemod.load(runner.KAVERI_SITE)
    now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)

    holdout = json.loads((ROOT / "scripts/ticket_corpus/holdout.json").read_text(encoding="utf8"))
    template = [dict(text=c["text"], truth=c["truth"], kind=c["kind"]) for c in families_mt.corpus(120)]
    cases = sorted(p for s in sorted((ROOT / "results-mt/cases").glob("seed-*")) for p in s.iterdir() if (p / "truth.json").exists())
    mt_truth = {p: json.loads((p / "truth.json").read_text(encoding="utf8")) for p in cases}
    corpora = {"holdout (hand-written, 25)": holdout, "templates (120)": template}
    oracle = {c["text"]: c["truth"] for cs in corpora.values() for c in cs} | {t["ticket_text"]: t["ticket_truth"] for t in mt_truth.values()}

    def oracle_fn(payload, system, cfg, model):
        tr = oracle.get(next((t for t in oracle if payload["ticket_text"] == t or payload["ticket_text"].replace("user-", "") == t), None), {})
        return dict(values=[dict(parameter=k, maximum=v) for k, v in tr.items()], confidence="high", note="oracle"), dict(tokens_in=0, tokens_out=0)

    def read_text(text, cfg):
        ts = TicketStore([Ticket(id="T", asset="plc-01", assigned_to="s.iyer", start=now, end=now + timedelta(hours=2), change_type="parameter", description=text)])
        rep = ticket_reader.enrich_tickets(site, ts, cfg)[0]
        return ts.tickets[0].approved, rep

    def score_extraction(cs, cfg):
        with ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(lambda c: read_text(c["text"], cfg), cs))
        n = len(cs); exact = wrong = widen = abstain = 0; tok = 0; sec = 0.0
        for c, (got, rep) in zip(cs, res):
            tr = c["truth"]
            same = {k: round(v, 6) for k, v in got.items()} == {k: round(float(v), 6) for k, v in tr.items()}
            exact += same
            bad = [k for k, v in got.items() if k not in tr or abs(v - float(tr[k])) > 1e-6]
            wrong += bool(bad)
            widen += any(k in tr and v > float(tr[k]) + 1e-6 or k not in tr for k, v in got.items() if k in bad)
            abstain += bool(tr) and not got
            tok += rep.get("tokens", 0) or 0; sec += rep.get("seconds", 0) or 0
        return dict(n=n, exact=exact / n, wrong=wrong / n, widen=widen / n, abstain=abstain / n, tokens_per=tok / n, seconds_per=sec / n)

    def verdicts(cfg, reader: bool):
        def one(p):
            events, tickets = runner.load_case(p, site)
            rep = ticket_reader.enrich_tickets(site, tickets, cfg) if reader else []
            alert = engine.build_alert(events)
            r = systems.system_D(site, tickets, events, alert)
            t = mt_truth[p]
            mine = [x for x in rep if x["text"] == t["ticket_text"][:200]]
            got = mine[0]["applied"] if mine else {}
            return (t["attack"], r["incident"]), got == {k: float(v) for k, v in t["ticket_truth"].items()}
        with ThreadPoolExecutor(a.workers) as ex:
            out = list(ex.map(one, cases))
        m = stats.metrics([o[0] for o in out])
        return dict(accuracy=m["accuracy"], recall=m["recall"], fpr=m["fpr"], n=m["n"], extracted=sum(o[1] for o in out) / len(out))

    results = {}
    base_cfg = HybridConfig.from_env()
    for model in a.models + ["oracle"]:
        cfg = HybridConfig(model=base_cfg.model, model_reader=model if model != "oracle" else base_cfg.model, redact=base_cfg.redact, max_calls=10 ** 6)
        llmcall.reset_state()
        if model == "oracle":
            llmcall.set_llm("reader", oracle_fn)
        t0 = time.time()
        r = {name: score_extraction(cs, cfg) for name, cs in corpora.items()}
        r["MT tickets (40)"] = score_extraction([dict(text=t["ticket_text"], truth=t["ticket_truth"]) for t in mt_truth.values()], cfg)
        r["verdicts D+reader on MT"] = verdicts(cfg, True)
        results[model] = r
        llmcall.set_llm("reader", None)
        print(f"{model}: done in {time.time() - t0:.0f}s", flush=True)
    base = verdicts(base_cfg, False)

    pc = lambda x: f"{100 * x:.0f}"
    L = ["# Ticket reader: scores (scripts/ticket_eval.py)", "", "Engine v7, system D. Set MT and the corpora were written by the project's authors to exercise the reader (not blind); the template corpus shares templates with MT (not independent). The hold-out texts use different wording.", "",
         "## Extraction (exact = every parameter and value right; wrong = any wrong value applied; widen = a LARGER-than-true or unmentioned value applied; abstain = a true value existed but none was applied), %", "",
         "| model | text set | n | exact | wrong value applied | widened | abstained | tokens/ticket | s/ticket |", "|---|---|---|---|---|---|---|---|---|"]
    for model, r in results.items():
        for name in ("holdout (hand-written, 25)", "templates (120)", "MT tickets (40)"):
            x = r[name]
            L.append(f"| {model} | {name} | {x['n']} | {pc(x['exact'])} | {pc(x['wrong'])} | {pc(x['widen'])} | {pc(x['abstain'])} | {x['tokens_per']:.0f} | {x['seconds_per']:.2f} |")
    L += ["", "## Verdicts on set MT (40 cases: 20 attack, 20 benign), accuracy / recall / false alarms, %", "", "| reader | accuracy | recall | false alarms | MT tickets read exactly |", "|---|---|---|---|---|",
          f"| none (today's engine) | {pc(base['accuracy'])} | {pc(base['recall'])} | {pc(base['fpr'])} | n/a |"]
    for model, r in results.items():
        v = r["verdicts D+reader on MT"]
        L.append(f"| {model}{' (perfect reader: the ceiling)' if model == 'oracle' else ''} | {pc(v['accuracy'])} | {pc(v['recall'])} | {pc(v['fpr'])} | {pc(v['extracted'])} |")
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    (out / "summary.md").write_text("\n".join(L), encoding="utf8"); (out / "results.json").write_text(json.dumps(dict(base=base, results=results), indent=1), encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
