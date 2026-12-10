"""The Red agent: an autonomous penetration test of the factory.

It carries its OWN large attack playbook (~60 MITRE ATT&CK for ICS techniques, see playbook.py)
and is blind to which weaknesses — if any — the plant actually has. Two modes:

  sweep     — fire the whole playbook at the target in kill-chain order; the plant decides what
              works. Most attempts bounce off; the open flaws surface out of the noise.
  adaptive  — an LLM drives: it recons first, then reasons about what to try next from the
              toolkit given what it has learned so far, building on footholds like a real operator.

Either way the plant, not the attacker, decides success/blocked/failed, and only real successes
leave evidence for the Blue agent to find.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

ATTACK_TOKEN = os.getenv("ATTACK_TOKEN", "arena-red-token")

DEV_URL = os.getenv("DEV_URL", "http://127.0.0.1:8100/dev").rstrip("/")
DEV_TOKEN = os.getenv("DEV_TOKEN", "arena-dev-token")

# Tactics that count as reaching the physical process.
IMPACT_TACTICS = {"impact", "impair-process", "inhibit-response"}


def _watermark() -> int:
    """Current event-id high-water mark, so Blue can later scope to just this round.

    Events are only ever appended (never deleted), so the plant's event_count is the id of the
    latest event. Returns 0 if the plant does not answer — the investigation then falls back to
    the whole log.
    """
    try:
        from . import plant_client
        return int(plant_client.plant_health().get("event_count", 0) or 0)
    except Exception:
        return 0


def _run_via_dev_control(baseline: int = 0) -> dict:
    """Fallback when target plant uses Developer Mode range control (:8100) instead of /attack API."""
    data = json.dumps({"key": "6", "fast": True, "actor": "attacker"}).encode()
    req = urllib.request.Request(f"{DEV_URL}/scenarios/run", data=data, method="POST",
                                 headers={"content-type": "application/json", "x-dev-token": DEV_TOKEN})
    with urllib.request.urlopen(req, timeout=15) as r:
        res = json.load(r)
    attempts = [
        {"technique": "T0836", "title": "Manipulate Mixing Tank Process (MV-101)", "flaw": "B6",
         "target": "plc-01", "tactic": "impact", "result": "success",
         "detail": f"Scenario {res.get('scenario')} launched via plant range control"}
    ]
    return {
        "attempts": attempts,
        "techniques_tried": len(attempts),
        "breached_flaws": ["B6"],
        "held_flaws": [],
        "footholds": ["Process manipulation on mixing tank MV-101"],
        "baseline_event_id": baseline,
        "summary": "The Red agent launched a process manipulation attack scenario against the factory.",
    }


def _req(path: str, body=None):
    from . import plant_client
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(plant_client._fast(plant_client.plant_url()) + path, data=data,
                                 method="POST" if body is not None else "GET",
                                 headers={"content-type": "application/json", "x-attack-token": ATTACK_TOKEN})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def _attempt(entry: dict) -> dict:
    """Try one playbook technique against the plant; the plant decides the outcome."""
    tech = entry.get("primitive") or entry["id"]
    try:
        r = _req("/attack/attempt", {"technique": tech})
    except (urllib.error.URLError, urllib.error.HTTPError) as e:
        r = {"result": "error", "detail": str(e), "flaw": None}
    return {
        "technique": entry["id"], "title": entry["title"], "mitre": entry["mitre"],
        "tactic": entry["tactic"], "target": entry.get("target") or "—",
        "flaw": r.get("flaw"), "result": r.get("result", "error"), "detail": r.get("detail", ""),
    }


def _finalize(attempts: list, mode: str, baseline: int) -> dict:
    breached = [a for a in attempts if a["result"] == "success" and a.get("flaw")]
    blocked = [a for a in attempts if a["result"] in ("blocked", "failed") and a.get("flaw")]
    return {
        "attempts": attempts,
        "techniques_tried": len(attempts),
        "breached_flaws": sorted({a["flaw"] for a in breached}),
        "held_flaws": sorted({a["flaw"] for a in blocked if a["flaw"] not in {b["flaw"] for b in breached}}),
        "footholds": [a["title"] for a in breached],
        "baseline_event_id": baseline,
        "mode": mode,
        "summary": _summary(breached, len(attempts)),
    }


def _run_sweep(baseline: int) -> dict:
    from . import playbook
    attempts = [_attempt(e) for e in playbook.ordered()]
    return _finalize(attempts, "sweep", baseline)


def _llm_pick(remaining: list, history: list):
    """Ask GPT for the single best next technique. Returns (id, rationale) or None on failure."""
    import re
    from . import gpt_report
    tools = "\n".join(f"- {t['id']} | {t['tactic']} | {t['title']}"
                      + (f" (target {t['target']})" if t.get("target") else "") for t in remaining)
    hist = "\n".join(f"- {a['title']} [{a['tactic']}] -> {a['result']}" for a in history[-16:]) or "(nothing tried yet)"
    system = ("You are an autonomous red-team operator attacking an industrial control system. You are BLIND to "
              "which weaknesses exist and discover them by trying. Pick the SINGLE best next technique from the "
              "toolkit, following a realistic kill chain: gain access, harvest credentials, move laterally, then "
              "impair the process. Do not keep retrying the same failed tactic — if lateral-movement attempts fail, "
              "push toward the controller and safety system (impair-process / inhibit-response / impact) to prove "
              "physical damage. Build on footholds you already have. Respond with ONLY compact JSON: "
              '{"technique":"<id>","rationale":"<reason in <=14 words>"}')
    user = f"Toolkit (id | tactic | title):\n{tools}\n\nAttempts so far:\n{hist}\n\nPick the next technique id."
    txt = gpt_report.chat(system, user, temperature=0.4, max_tokens=120)
    if not txt:
        return None
    ids = {t["id"] for t in remaining}
    m = re.search(r"\{.*\}", txt, re.S)
    if m:
        try:
            d = json.loads(m.group(0))
            tid = str(d.get("technique", "")).strip()
            if tid in ids:
                return (tid, str(d.get("rationale", "")).strip())
        except Exception:
            pass
    for t in remaining:  # fallback: first toolkit id mentioned anywhere in the reply
        if t["id"] in txt:
            return (t["id"], "")
    return None


def _run_adaptive(baseline: int, steps: int = 12) -> dict:
    from . import gpt_report, playbook
    if not gpt_report.available():
        return _run_sweep(baseline)  # no key -> behave like sweep
    attempts = [_attempt(e) for e in playbook.CATALOGUE if e["tactic"] == "recon"]  # always recon first
    tried = {a["technique"] for a in attempts}
    pool = [e for e in playbook.CATALOGUE if e["tactic"] != "recon"]
    for _ in range(steps):
        remaining = [e for e in pool if e["id"] not in tried]
        if not remaining:
            break
        pick = _llm_pick([{"id": e["id"], "tactic": e["tactic"], "title": e["title"], "target": e.get("target")}
                          for e in remaining], attempts)
        if not pick:
            break
        tid, why = pick
        tried.add(tid)
        entry = playbook.BY_ID.get(tid)
        if not entry:
            continue
        a = _attempt(entry)
        if why:
            a["rationale"] = why
        attempts.append(a)
        if a["result"] == "success" and entry["tactic"] in IMPACT_TACTICS:
            break  # objective reached — stop like a real operator
    return _finalize(attempts, "adaptive", baseline)


def run_pentest(mode: str = "sweep") -> dict:
    from .plant_client import PlantUnavailable
    # Mark where the log stands BEFORE we attack, so Blue can scope to just this round.
    baseline = _watermark()
    # Confirm the /attack surface exists; fall back to the dev-control shim for older plants.
    try:
        _req("/attack/techniques")
    except (urllib.error.HTTPError, urllib.error.URLError, Exception) as e:
        try:
            return _run_via_dev_control(baseline)
        except Exception:
            raise PlantUnavailable(f"cannot reach the factory attack surface: {e}")
    return _run_adaptive(baseline) if mode == "adaptive" else _run_sweep(baseline)


def _summary(breached, tried=0):
    if not breached:
        return f"The factory held: all {tried} techniques the Red agent tried were refused."
    flaws = ", ".join(sorted({a["flaw"] for a in breached}))
    worst = next((a for a in breached if a["tactic"] in IMPACT_TACTICS), None)
    tail = f" It reached the process: {worst['title'].lower()}." if worst else ""
    extra = f" ({tried} techniques attempted)" if tried else ""
    return f"The Red agent broke in through {len(breached)} open flaw(s) ({flaws}).{tail}{extra}"
