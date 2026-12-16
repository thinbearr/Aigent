"""Triage your own data: upload exported logs (+ a tickets sheet, + optionally a site config) and get one verdict per alert.

This is the same engine as `cyberarena triage`, exposed over HTTP for the agent console. It is read-only and keeps nothing:
uploads are written to a temporary folder, processed, and deleted. Files travel as base64 inside JSON (no extra dependency).
"""
from __future__ import annotations

import base64
import binascii
import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import adapters
from ..core import engine, report, site as sitemod, version
from ..core.tickets import TicketStore
from ..core.result_shape import shape as _result

ROOT = Path(__file__).resolve().parents[3]
SAMPLE = dict(events=ROOT / "examples" / "events.csv", tickets=ROOT / "examples" / "tickets.csv", site=ROOT / "config" / "site.example.yaml")
MAX_BYTES = 20 * 1024 * 1024
MAX_ALERTS = 40

router = APIRouter()


class FileIn(BaseModel):
    name: str
    b64: str


class TriageIn(BaseModel):
    events: FileIn | None = None
    tickets: FileIn | None = None
    site: FileIn | None = None
    sample: bool = False
    gap: int = 300
    critic: bool = True
    mode: str = "deterministic"      # deterministic | hybrid (LangGraph path; the AI judge stays off unless HYBRID_JUDGE=on)
    read_tickets: bool = False       # let the AI read free-text work orders into limits the engine can check (needs OPENAI_API_KEY)
    review: bool = False             # hybrid mode only: pause each case for a human decision (see /agent/hybrid/decision)


def _save(f: FileIn, folder: Path) -> Path:
    try:
        raw = base64.b64decode(f.b64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, f"{f.name}: not valid base64")
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, f"{f.name} is larger than {MAX_BYTES // 1024 // 1024} MB")
    p = folder / Path(f.name).name            # never trust a path from the client
    p.write_bytes(raw)
    return p


@router.get("/agent/engine")
def engine_info():
    return dict(engine=version.engine(), read_only=True, sample_available=all(p.exists() for p in SAMPLE.values()))


@router.post("/agent/triage")
def triage(body: TriageIn):
    with tempfile.TemporaryDirectory(prefix="cyberarena-triage-") as tmp:
        folder = Path(tmp)
        if body.sample:
            ev_p, tk_p, st_p = SAMPLE["events"], SAMPLE["tickets"], SAMPLE["site"]
        else:
            if not body.events:
                raise HTTPException(400, "Upload an events file (CSV, JSON, JSONL or syslog).")
            ev_p = _save(body.events, folder)
            tk_p = _save(body.tickets, folder) if body.tickets else None
            st_p = _save(body.site, folder) if body.site else SAMPLE["site"]
        try:
            site = sitemod.load(st_p)
            raws = adapters.load_events(ev_p)
            tickets = adapters.load_tickets(tk_p) if tk_p else TicketStore()
            events = engine.normalise(site, raws)
        except Exception as exc:          # a malformed upload is the caller's problem, not a server fault
            raise HTTPException(400, f"Could not read the files: {type(exc).__name__}: {exc}"[:400])
        wins = engine.alert_windows(events, gap_s=max(1, body.gap))
        out = dict(engine=version.engine(), records=len(raws), events=len(events), tickets=len(tickets.tickets), site=Path(st_p).name,
                   sample=body.sample, alerts_total=len(wins), truncated=len(wins) > MAX_ALERTS, alerts=[])
        if body.mode not in ("deterministic", "hybrid"):
            raise HTTPException(400, "mode must be 'deterministic' or 'hybrid'")
        out["mode"] = body.mode
        budget = {"calls": 0}
        from ..hybrid import assist, ticket_reader
        from ..hybrid.config import HybridConfig
        cfg = HybridConfig.from_env()
        reading = ticket_reader.enrich_tickets(site, tickets, cfg, budget) if (body.read_tickets or body.mode == "hybrid") else []
        out["ticket_reading"] = [r for r in reading if r["applied"] or r["error"] or (r["skipped"] and r["skipped"] not in ("already has structured values", "no number in the text", "no text"))]
        has_text = any(t.valid and t.description for t in tickets.tickets)
        unread = bool(reading) and any(not r["applied"] and r["skipped"] != "already has structured values" and ticket_reader._has_number(r["text"]) for r in reading)
        from ..hybrid import mode as modeswitch
        eff = "hybrid" if (body.mode == "hybrid" and modeswitch.get() == "hybrid") else "deterministic"       # the dual-mode switch can force the AI off
        out["mode_effective"] = eff
        for i, w in enumerate(wins[:MAX_ALERTS], 1):
            if body.mode == "hybrid":
                from .. import hybrid
                out["alerts"].append(hybrid.run_case(site, tickets, w, index=i, mode=eff, critic=body.critic, review=body.review, budget=budget, read_tickets=False))
            else:
                from ..hybrid import investigate_run                # same LangGraph graph, AI nodes skipped
                run = investigate_run(site, tickets, w["events"], critic=body.critic, alert=w["alert"], run_id=f"{i:03d}", mode="deterministic")
                out["alerts"].append(_result(run, i, w))
            assist.attach(out["alerts"][-1], cfg, ticket_has_text=has_text, ticket_unread=unread)
        if body.mode == "hybrid":
            hs = [a["hybrid"] for a in out["alerts"]]
            out["hybrid_summary"] = dict(alerts=len(hs), escalated=sum(1 for h in hs if (h["route"] or {}).get("escalate")),
                                         llm_calls=sum(1 for h in hs if h["llm_used"] and not (h["llm"] or {}).get("cached")),
                                         tokens=sum((h["llm"] or {}).get("tokens_in", 0) + (h["llm"] or {}).get("tokens_out", 0) for h in hs),
                                         seconds=round(sum(h["seconds"] for h in hs), 3))
        return out
