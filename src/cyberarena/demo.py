"""One-command demo for Windows, macOS and Linux (no Docker, no bash).

    cyberarena demo up       start plant, agent and both consoles; Ctrl+C stops everything
    cyberarena demo check    pre-flight: end-to-end run against the running services (plant -> Red -> Blue/Critic)

`check` is meant to be run ten minutes before an audience arrives. It prints PASS/FAIL per step and exits non-zero
on any failure, so a broken demo is found before anyone is watching.
"""
from __future__ import annotations

import functools
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

print = functools.partial(print, flush=True)      # output shows up immediately even when redirected
ROOT = Path(__file__).resolve().parents[2]
# Everything is addressed as localhost. The servers themselves bind the IPv4 loopback (127.0.0.1) only: not reachable from other machines.
URLS = dict(plant="http://localhost:8000", dev="http://localhost:8100", agent="http://localhost:8200",
            plant_ui="http://localhost:5191", agent_ui="http://localhost:5192")
DEV_TOKEN = os.getenv("DEV_TOKEN", "arena-dev-token")


def _http(method, url, body=None, headers=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"content-type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if raw and r.headers.get("content-type", "").startswith("application/json") else raw.decode(errors="replace")


def _wait(url, seconds=60):
    t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            urllib.request.urlopen(url, timeout=3)
            return True
        except urllib.error.HTTPError:
            return True                      # the server answered, even if with 4xx
        except Exception:
            time.sleep(1)
    return False


def up(a):
    npm = shutil.which("npm") or shutil.which("npm.cmd")
    exe = [sys.executable, "-m", "cyberarena.cli"]
    env = dict(os.environ, PLANT_URL=URLS["plant"], CYBERARENA_RANGE_DB=str(ROOT / "demo-range.db"))
    env.setdefault("LIVE_MONITOR", "on")                 # the agent watches the plant's log stream all the time (quiet while it is normal)
    env.setdefault("NOISE_MIN", "3"); env.setdefault("NOISE_MAX", "7")      # a livelier routine log stream for the demo (normal logins, polls, orders)
    env.setdefault("N8N_WEBHOOK_SECRET", "cyberarena-local-demo")         # shared with the n8n workflow; change it for anything real
    env.setdefault("CYBERARENA_ENGINE", "v7")        # the website and agent run the merged engine (v6 Critic + alert reading); the library default stays v2
    print(f"  engine: {env['CYBERARENA_ENGINE']}")
    port = int(getattr(a, "openplc_port", 1503))
    env.update(OPENPLC_HOST="127.0.0.1", OPENPLC_PORT=str(port))          # always set, so the UI can switch controllers while running
    want = getattr(a, "plc", "auto")
    if want == "auto":
        import socket
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.6).close()
            want = "openplc"
        except OSError:
            want = "builtin"
    if want == "openplc":
        env.update(PLC_BACKEND="openplc")
        print(f"  controller: REAL OpenPLC runtime at 127.0.0.1:{port} (the bridge plays the field I/O)")
    else:
        print("  controller: built-in Python PLC (start OpenPLC with scripts/openplc_testbed.sh up, then switch in the UI)")
    procs = []

    def spawn(name, cmd, cwd=ROOT):
        print(f"  starting {name}: {' '.join(cmd)}")
        # least privilege: only the agent service gets the LLM key; the plant and the consoles never see it
        penv = env if name.startswith("agent (") else {k: v for k, v in env.items() if k != "OPENAI_API_KEY"}
        p = subprocess.Popen(cmd, cwd=cwd, env=penv, creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        procs.append((name, p))

    print("CyberArena demo")
    spawn("plant (simulated range)", exe + ["range", "serve"])
    spawn("agent (investigation service)", exe + ["agent", "serve"])
    try:                                                  # keep the website's results page current: rebuild it from the run folders on every start
        from .bench import summary
        summary.write(ROOT)
        print("  results page refreshed from the run folders.")
        subprocess.run([sys.executable, str(ROOT / "scripts" / "export_twin_data.py")], check=True, capture_output=True, timeout=120, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
        print("  digital twin refreshed with the current engine.")
    except Exception as exc:
        print(f"  (results page / digital twin not refreshed: {type(exc).__name__}: {exc})")
    if npm and not a.no_ui:
        for ui in ("web-plant", "web-agent"):
            if not (ROOT / ui / "dist" / "index.html").exists():
                print(f"  building {ui} (first run only)...")
                subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=ROOT / ui, check=True)
                subprocess.run([npm, "run", "build"], cwd=ROOT / ui, check=True)
            spawn(ui, [npm, "run", "preview"], cwd=ROOT / ui)
    elif not npm:
        print("  npm not found: consoles skipped (APIs still run).")
    ok = _wait(URLS["plant"] + "/api/health") and _wait(URLS["agent"] + "/agent/health")
    print()
    print("  Plant console (SAP-style, range control): " + URLS["plant_ui"])
    print("  Agent console (Red attacks, Blue/Critic investigate): " + URLS["agent_ui"])
    print("  APIs: plant " + URLS["plant"] + "  ·  agent " + URLS["agent"] + "/docs")
    print("  " + ("READY. Run `cyberarena demo check` in another terminal." if ok else "WARNING: a backend did not come up; see its output above."))
    print("  Ctrl+C stops everything.")
    try:
        while all(p.poll() is None for _, p in procs):
            time.sleep(1)
        for name, p in procs:
            if p.poll() is not None:
                print(f"  {name} exited with code {p.returncode}")
    except KeyboardInterrupt:
        pass
    finally:
        for _, p in procs:
            if p.poll() is None:
                try:
                    p.send_signal(signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT)
                except Exception:
                    pass
        time.sleep(1.5)
        for _, p in procs:
            if p.poll() is None:
                p.kill()
    return 0


def check(a):
    results = []

    def step(name, fn):
        t0 = time.time()
        try:
            detail = fn()
            results.append((name, True, time.time() - t0, detail))
            print(f"  PASS  {name}  ({time.time() - t0:.1f}s)  {detail}")
        except Exception as e:
            results.append((name, False, time.time() - t0, str(e)))
            print(f"  FAIL  {name}  ({time.time() - t0:.1f}s)  {type(e).__name__}: {e}")

    def live(action):                         # the pre-flight runs a real attack: keep it from paging the owner (best effort)
        try:
            _http("POST", URLS["agent"] + f"/agent/live/{action}", {})
        except Exception:
            pass

    print("CyberArena demo pre-flight")
    live("stop")
    step("plant API answers", lambda: _http("GET", URLS["plant"] + "/api/health"))
    step("developer/range API answers", lambda: list(_http("GET", URLS["dev"] + "/dev/status", headers={"x-dev-token": DEV_TOKEN}).keys())[:4])
    step("reset range to baseline", lambda: _http("POST", URLS["dev"] + "/dev/reset", headers={"x-dev-token": DEV_TOKEN}).get("ok"))
    step("open every breach point", lambda: bool(_http("POST", URLS["dev"] + "/dev/preset", {"preset": "all_vulnerable"}, headers={"x-dev-token": DEV_TOKEN})))
    step("agent answers", lambda: _http("GET", URLS["agent"] + "/agent/health")["status"])
    step("agent connects to plant", lambda: _http("POST", URLS["agent"] + "/agent/connect", {"url": a.agent_plant_url or URLS["plant"]})["kind"])

    def red():
        r = _http("POST", URLS["agent"] + "/agent/redteam", {"mode": "sweep"}, timeout=300)
        if not isinstance(r, dict):
            raise RuntimeError("unexpected reply from the Red agent")
        s = r.get("summary")
        return s if isinstance(s, str) else f"reply keys: {', '.join(list(r)[:6])}"
    step("Red agent attacks the plant", red)

    def blue():
        r = _http("POST", URLS["agent"] + "/agent/investigate", {"critic": True}, timeout=300)
        return f"incident={r.get('incident')}, {len(r.get('alerts') or [])} alert(s), {r.get('evidence_examined')} events examined"
    step("Blue/Critic/Forensics investigate", blue)
    for ui in ("plant_ui", "agent_ui"):
        if not a.no_ui:
            step(f"{ui.replace('_', ' ')} serves", lambda u=ui: f"{len(_http('GET', URLS[u]))} bytes")
    step("leave the plant normal and the monitor watching", lambda: (_http("POST", URLS["dev"] + "/dev/reset", headers={"x-dev-token": DEV_TOKEN}), _http("POST", URLS["dev"] + "/dev/preset", {"preset": "all_vulnerable"}, headers={"x-dev-token": DEV_TOKEN}), live("start"))[0].get("ok"))
    bad = [r for r in results if not r[1]]
    print()
    print("  ALL CHECKS PASSED" if not bad else f"  {len(bad)} CHECK(S) FAILED: fix before the demo")
    return 1 if bad else 0


def main(a):
    return up(a) if a.action == "up" else check(a)
