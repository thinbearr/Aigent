"""Export real benchmark verdicts + log events (seed 1, Set 1) for the digital-twin demo page (twin/index.html)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cyberarena.range import families as fam
from cyberarena.bench import runner
from cyberarena.core import engine, site as sitemod, systems, version

root = Path(__file__).resolve().parent.parent
rows = {r["family"]: r for r in json.loads((root / "results/cases.json").read_text()) if r["seed"] == 1}
out = []
for k, f in fam.REGISTRY.items():
    r = rows[k]
    d = root / "results/cases" / "seed-1" / k
    evs = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines() if l.strip()]
    t0 = evs[0]["ts"]
    from datetime import datetime
    p = lambda s: datetime.fromisoformat(s)
    keep = []
    for e in evs:
        det = e.get("detail") or {}
        if det.get("note") == "routine":
            continue
        keep.append(dict(dt=round((p(e["ts"]) - p(t0)).total_seconds(), 1), host=e["host"], type=e["event_type"], actor=e.get("actor"),
                         src=e.get("src_ip"), outcome=e.get("outcome"), sev=e.get("severity"),
                         info={kk: vv for kk, vv in det.items() if kk != "note" and isinstance(vv, (str, int, float, bool))}))
    # verdicts are recomputed with the CURRENT engine (CYBERARENA_ENGINE, v7 in the demo); the LangGraph run has the AI off, so no API calls
    SITE = globals().setdefault("SITE", sitemod.load(runner.KAVERI_SITE))
    events, tickets = runner.load_case(d, SITE)
    alert = engine.build_alert(events)
    from cyberarena.hybrid import investigate_run
    run = investigate_run(SITE, tickets, events, alert=alert, critic=True, run_id="T", mode="deterministic")
    res = dict(A=systems.SYSTEMS["A"]["fn"](SITE, tickets, events, alert), C=systems.SYSTEMS["C"]["fn"](SITE, tickets, events, alert),
               D=dict(incident=bool(run.verdict), confidence=run.report["confidence"], prelim=next((x["data"]["prelim"] for x in run.steps if x["data"].get("prelim") is not None), None),
                      overturned=any(x["data"].get("overturned") for x in run.steps if x["kind"] == "challenge"),
                      evidence=[dict(code=i["code"], weight=i["weight"]) for i in run.book.items], mitre=[m["id"] for m in run.report["mitre"]]))
    out.append(dict(key=k, name=f.name, attack=f.attack, hard=f.hard, desc=f.description, tech=list(f.techniques), alert=r["alert"],
                    events=keep[:16], n_events=r["events"],
                    A=dict(incident=res["A"]["incident"]),
                    C=dict(incident=res["C"]["incident"], conf=res["C"]["confidence"]),
                    D=dict(incident=res["D"]["incident"], conf=res["D"]["confidence"], prelim=res["D"].get("prelim"),
                           overturned=res["D"].get("overturned"), evidence=res["D"]["evidence"], mitre=res["D"].get("mitre", []))))
(root / "scripts" / "twin" / "data.json").write_text(json.dumps(out), encoding="utf8")
print(len(out), "families,", (root / "scripts/twin/data.json").stat().st_size, "bytes")
for o in out[:3]: print(o["key"], o["A"], o["C"], o["D"]["incident"], o["D"]["conf"], len(o["events"]))

# build the page that the agent console serves at /twin/index.html
tpl = (root / "scripts/twin/template.html").read_text(encoding="utf8")
(root / "web-agent/public/twin/index.html").write_text(tpl.replace("/*DATA*/[]", (root / "scripts/twin/data.json").read_text()).replace("/*TOKENS*/", (root / "design/tokens.css").read_text(encoding="utf8")), encoding="utf8")
print("wrote web-agent/public/twin/index.html, engine", version.engine())
dist = root / "web-agent/dist/twin"
if dist.parent.exists():
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text((root / "web-agent/public/twin/index.html").read_text(encoding="utf8"), encoding="utf8")
