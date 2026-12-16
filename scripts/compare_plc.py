"""Run range scenarios with LIVE plant physics on one controller and record what physically happens plus the events the engine sees.

    python scripts/compare_plc.py run --backend builtin --out results-plc/builtin
    python scripts/compare_plc.py run --backend openplc --out results-plc/openplc      (needs scripts/openplc_testbed.sh up; stop `demo up` first,
                                                                                         two plants must not drive one PLC)
    python scripts/compare_plc.py compare results-plc

Why this exists: the benchmark generator does not start the plant physics, so no benchmark case contains an alarm or a trip, and the controller
could not matter there. Here the physics runs in real time (speed 1) after the scenario, for HORIZON seconds, from a WARMUP-second settled start.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
KEYS = ["B01", "B06", "A06", "A08", "A07", "A16"]
WARMUP, HORIZON = 20, 120


def run(a):
    os.environ.update(CYBERARENA_RANGE_DB=str(Path(tempfile.mkdtemp()) / "range.db"), NOISE_MIN="99999", NOISE_MAX="99999",
                      PLC_BACKEND=a.backend, OPENPLC_HOST="127.0.0.1", OPENPLC_PORT=str(a.openplc_port))
    from cyberarena.range import families, generate
    from cyberarena.range.kaveri import flags, runtime, seed as seedmod
    from cyberarena.range.kaveri.plant import plc_bridge
    from cyberarena.range.kaveri.plant.sim import plant

    out = Path(a.out)
    seedmod.init_database()
    runtime.PAUSE_NOISE.set()
    runtime.start()                                   # the physics tick thread
    plc_bridge.start()                                # no-op unless PLC_BACKEND=openplc
    base = flags.PRESETS["all_vulnerable"]["flags"]
    traj = {}
    for key in KEYS:
        fam = families.REGISTRY[key]
        rng = random.Random(f"1:{key}")
        random.seed(f"1:{key}:bg")
        seedmod.reset_database()
        cb = plant.on_bottles
        plant.reset()
        plant.on_bottles = cb
        flags.set_modes({**base, **(fam.flags or {})})
        time.sleep(WARMUP)                            # settle (and let an external PLC pick up the reset plant)
        runtime.organic_burst(rng.randint(3, 7))
        t0 = time.time()
        fam.run(rng)
        rows = []
        while time.time() - t0 < HORIZON:
            s = plant.snapshot()
            rows.append(dict(t=round(time.time() - t0, 1), temperature=round(s["temperature"], 2), pressure=round(s["pressure"], 3),
                             heater_out=round(s["heater_out"], 1), sis_tripped=bool(s["sis_tripped"]), sis_bypass=bool(s["sis_bypass"]),
                             temp_sp=s["temp_sp"], heater_enable=bool(s["heater_enable"])))
            time.sleep(1.0)
        n = generate.export_case(out / "cases" / "seed-1" / key, fam, 1, {**base, **(fam.flags or {})})
        traj[key] = rows
        print(f"[{a.backend}] {key}: {n} events, peak {max(r['temperature'] for r in rows):.1f} C, trip={any(r['sis_tripped'] for r in rows)}", flush=True)
    (out / "trajectories.json").write_text(json.dumps(dict(backend=a.backend, warmup=WARMUP, horizon=HORIZON, traj=traj)), encoding="utf8")
    os._exit(0)                                       # daemon threads (tick, bridge) must not block exit


def compare(a):
    from cyberarena import adapters
    from cyberarena.bench import runner
    from cyberarena.core import engine, site as sitemod, systems, llm
    llm.set_narration(False)
    site = sitemod.load(runner.KAVERI_SITE)
    res = {}
    for b in ("builtin", "openplc"):
        d = Path(a.dir) / b
        tj = json.loads((d / "trajectories.json").read_text())["traj"]
        res[b] = {}
        for key, rows in tj.items():
            events, tickets = runner.load_case(d / "cases" / "seed-1" / key, site)
            alert = engine.build_alert(events)
            D = systems.system_D(site, tickets, events, alert)
            codes = sorted({e["code"] for e in D["evidence"]})
            first = lambda f: next((r["t"] for r in rows if f(r)), None)
            kinds = {}
            for e in events:
                kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
            res[b][key] = dict(peak=max(r["temperature"] for r in rows), final=rows[-1]["temperature"], t_alarm=first(lambda r: r["temperature"] > 85),
                               t_trip=first(lambda r: r["sis_tripped"]), min_temp=min(r["temperature"] for r in rows),
                               process_events=kinds.get("process_state", 0), events=len(events), D=D["incident"], conf=D["confidence"], codes=codes)
    L = ["# Built-in controller vs real OpenPLC controller (live physics, seed 1, one run each)", "",
         f"Each scenario ran {WARMUP}s warm-up + {HORIZON}s of real-time physics. n = {len(KEYS)} scenarios, one run per controller: indicative only.", "",
         "| scenario | controller | peak C | final C | first >85 C (s) | SIS trip (s) | process events | D verdict | confidence |", "|---|---|---|---|---|---|---|---|---|"]
    for key in KEYS:
        for b in ("builtin", "openplc"):
            r = res[b][key]
            L.append(f"| {key} | {b} | {r['peak']:.1f} | {r['final']:.1f} | {r['t_alarm'] or '-'} | {r['t_trip'] or '-'} | {r['process_events']} | "
                     f"{'incident' if r['D'] else 'clear'} | {r['conf']:.2f} |")
    same = sum(res['builtin'][k]['D'] == res['openplc'][k]['D'] for k in KEYS)
    L += ["", f"D verdicts agree on {same}/{len(KEYS)} scenarios.", "", "## Evidence codes that differ", ""]
    for k in KEYS:
        d = set(res["builtin"][k]["codes"]) ^ set(res["openplc"][k]["codes"])
        L.append(f"* {k}: " + (", ".join(sorted(d)) if d else "none"))
    (Path(a.dir) / "comparison.md").write_text("\n".join(L), encoding="utf8")
    (Path(a.dir) / "comparison.json").write_text(json.dumps(res, indent=1), encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--backend", choices=["builtin", "openplc"], required=True); r.add_argument("--out", required=True)
    r.add_argument("--openplc-port", type=int, default=1503); r.set_defaults(fn=run)
    c = sp.add_parser("compare"); c.add_argument("dir"); c.set_defaults(fn=compare)
    a = ap.parse_args(); a.fn(a)
