"""The agent service's FastAPI app (its own container, port 8200).

Two target modes, auto-detected on connect:
  • plant  — the ICS range: pulls structured evidence from the plant's /evidence API.
  • http   — ANY backend you own: the Red agent runs a non-destructive web-security scan
             (webscan.py) and Blue/Critic/Forensics investigate the findings (web_investigate.py).
Both modes emit the same result shape, so the report, analyst chat and UI are shared.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from . import analyst, demo_svc, gpt_report, hybrid_svc, live_svc, investigate_svc, plant_client, redteam, replay_svc, triage_svc, web_investigate, webscan

@asynccontextmanager
async def _lifespan(_app):
    live_svc.autostart()                      # LIVE_MONITOR=on: start watching the plant's log stream
    yield
    if live_svc._MON is not None:
        live_svc._MON.stop()


app = FastAPI(title="CyberArena · Investigation Agent", version="2.0.0", lifespan=_lifespan,
              description="Autonomous Red + Blue/Critic/Forensics security investigation. Point it at the ICS "
                          "plant or at any HTTP backend you own; it reasons over the evidence it gathers.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(triage_svc.router)
app.include_router(replay_svc.router)
app.include_router(hybrid_svc.router)
app.include_router(demo_svc.router)
app.include_router(live_svc.router)

# One round's memory. `kind` is the connected target type; `scan` holds the last web scan.
_ROUND: dict = {"baseline_event_id": 0, "red": None, "investigation": None, "scan": None}
_TARGET: dict = {"kind": None}   # None | "plant" | "http"


class InvestigateIn(BaseModel):
    critic: bool = True
    since_id: int = 0
    full_log: bool = False


@app.get("/agent/catalog")
def catalog():
    """The full catalogue of weakness classes the web scanner checks for (for the Threats page)."""
    return webscan.catalog()


@app.get("/agent/health")
def health():
    return {"status": "ok", "service": "agent", "target_url": plant_client.plant_url(),
            "connected": plant_client.is_connected(), "kind": _TARGET["kind"],
            "gpt_report": gpt_report.available()}


# ---------------------------------------------------------------- connect / status
def _plant_snapshot() -> dict:
    try:
        h = plant_client.plant_health()
        sources = plant_client.fetch_sources()
    except plant_client.PlantUnavailable as e:
        plant_client.set_connected(False)
        return {"connected": False, "plant_url": plant_client.plant_url(), "error": str(e)}
    plant_client.set_connected(True)
    try:
        ticket_count = len(plant_client.fetch_tickets())
    except plant_client.PlantUnavailable:
        ticket_count = None
    return {"connected": True, "kind": "plant", "plant_url": plant_client.plant_url(), "target_url": plant_client.plant_url(),
            "event_count": h.get("event_count"), "by_source": sources, "tickets": ticket_count}


def _http_snapshot() -> dict:
    p = webscan.probe(plant_client.plant_url())
    plant_client.set_connected(bool(p.get("reachable")))
    return {"connected": bool(p.get("reachable")), "kind": "http", "plant_url": plant_client.plant_url(),
            "target_url": plant_client.plant_url(), "recon": p,
            "error": None if p.get("reachable") else (p.get("error") or "could not reach that backend")}


def _snapshot() -> dict:
    return _plant_snapshot() if _TARGET["kind"] == "plant" else _http_snapshot()


class ConnectIn(BaseModel):
    url: str | None = None


@app.post("/agent/connect")
def connect(body: ConnectIn):
    """Point the agent at a target and verify it. Auto-detects an ICS plant (has /evidence API)
    versus a generic HTTP backend, and scopes the scanner to that one host."""
    if body.url:
        plant_client.set_plant_url(webscan.norm_base(body.url))
    # Detect: does this look like the ICS plant evidence API?
    try:
        plant_client.plant_health()
        _TARGET["kind"] = "plant"
    except Exception:
        _TARGET["kind"] = "http"
    _ROUND.update(baseline_event_id=0, red=None, investigation=None, scan=None)
    return _snapshot()


@app.post("/agent/disconnect")
def disconnect():
    plant_client.set_connected(False)
    _TARGET["kind"] = None
    _ROUND.update(red=None, investigation=None, scan=None)
    return {"connected": False, "plant_url": plant_client.plant_url()}


@app.get("/agent/plant")
def plant_link():
    """Target status for the UI. Returns connected:false until the operator connects."""
    if not plant_client.is_connected() or _TARGET["kind"] is None:
        return {"connected": False, "kind": None, "plant_url": plant_client.plant_url(), "idle": True}
    return _snapshot()


# ---------------------------------------------------------------- red / scan
class RedteamIn(BaseModel):
    mode: str = "sweep"   # plant: sweep|adaptive · http: sweep(safe-active)|passive


@app.post("/agent/redteam")
def redteam_attack(body: RedteamIn | None = None):
    """Red agent. Plant → MITRE ICS playbook. HTTP → non-destructive web-security scan."""
    mode = (body.mode if body else "sweep") or "sweep"
    if _TARGET["kind"] == "http":
        res = webscan.scan(plant_client.plant_url(), mode=mode)
        _ROUND["scan"] = res
    else:
        try:
            res = redteam.run_pentest(mode=mode)
        except plant_client.PlantUnavailable as e:
            raise HTTPException(502, str(e))
        _ROUND["baseline_event_id"] = int(res.get("baseline_event_id", 0) or 0)
    _ROUND["red"] = res
    _ROUND["investigation"] = None
    return res


@app.post("/agent/investigate")
def investigate(body: InvestigateIn):
    if _TARGET["kind"] == "http":
        if not _ROUND.get("scan"):
            raise HTTPException(409, "Run the scan first, then investigate the findings.")
        res = web_investigate.investigate(_ROUND["scan"], critic=body.critic)
    else:
        since = body.since_id
        if since == 0 and not body.full_log:
            since = _ROUND["baseline_event_id"]
        try:
            res = investigate_svc.investigate(since_id=since, critic=body.critic)
        except plant_client.PlantUnavailable as e:
            raise HTTPException(502, str(e))
    _ROUND["investigation"] = res
    return res


# ---------------------------------------------------------------- report / chat / export
class ReportIn(BaseModel):
    red: dict | None = None
    investigation: dict | None = None


@app.post("/agent/report")
def report(body: ReportIn):
    red = body.red if body.red is not None else _ROUND["red"]
    inv = body.investigation if body.investigation is not None else _ROUND["investigation"]
    if red is None and inv is None:
        raise HTTPException(409, "No round to report on yet — run the Red agent and the investigation first.")
    out = gpt_report.generate(red or {}, inv or {})
    if not out.get("ok"):
        raise HTTPException(502, out.get("error", "report generation failed"))
    return out


@app.get("/agent/export")
def export():
    """Download the whole round (scan/attack + investigation + findings) as one JSON bundle."""
    if _ROUND["red"] is None and _ROUND["investigation"] is None:
        raise HTTPException(409, "Nothing to export yet.")
    return {"kind": _TARGET["kind"], "target_url": plant_client.plant_url(),
            "red": _ROUND["red"], "investigation": _ROUND["investigation"]}


# ---------------------------------------------------------------- tamper-evident audit log
@app.get("/agent/audit")
def audit_status():
    """Verify the whole investigation log (chain, checkpoints). Signatures are checked against the service's own
    public key here; an independent check should use `cyberarena audit verify --pin` with a pin kept elsewhere."""
    trail = investigate_svc.audit_trail()
    if trail is None:
        return {"enabled": False}
    pk = getattr(trail.log.signer, "public_key", None)
    r = trail.log.verify(public_key=pk)
    return {"enabled": True, "dir": str(trail.log.dir), "signed": pk is not None, **r.as_dict()}


@app.get("/agent/audit/case/{case}")
def audit_case(case: str):
    trail = investigate_svc.audit_trail()
    if trail is None:
        raise HTTPException(404, "the audit log is disabled (CYBERARENA_AUDIT=off)")
    from cyberarena.integrity.log import AuditIntegrityError
    try:
        entries = trail.log.explain(case)
    except AuditIntegrityError as e:
        raise HTTPException(409, f"the audit log failed verification: {e}")
    if not entries:
        raise HTTPException(404, f"no entries for {case}")
    return {"case": case, "entries": entries}


@app.post("/agent/audit/head")
def audit_head():
    """Sign the current end of the log and return it as a pin. Store the pin OUTSIDE this machine."""
    trail = investigate_svc.audit_trail()
    if trail is None:
        raise HTTPException(404, "the audit log is disabled (CYBERARENA_AUDIT=off)")
    return trail.log.head()


class ChatIn(BaseModel):
    messages: list[dict] = []


@app.post("/agent/chat")
def chat(body: ChatIn):
    red = _ROUND["red"]
    inv = _ROUND["investigation"]
    if red is None and inv is None:
        raise HTTPException(409, "Run an investigation first, then ask the analyst about it.")
    if not gpt_report.available():
        raise HTTPException(400, "No OPENAI_API_KEY set — add it to .env to enable the analyst chat.")
    reply = analyst.answer(red, inv, body.messages or [])
    if reply is None:
        raise HTTPException(502, "The analyst could not respond. Check the OpenAI key / connectivity.")
    return {"reply": reply}


def serve():
    import os
    import uvicorn
    uvicorn.run(app, host=os.getenv("AGENT_HOST", "127.0.0.1"), port=int(os.getenv("AGENT_PORT", "8200")),
                log_level="warning")
