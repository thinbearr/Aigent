"""HTTP surface of the hybrid engine: status (no secrets), the graph as a diagram, and the human-review decision.

Triage itself goes through POST /agent/triage with {"mode": "hybrid"}; this router only exposes what surrounds it.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


def _hybrid():
    try:
        from .. import hybrid
        return hybrid
    except ImportError as exc:        # LangGraph / langchain-openai not installed: the deterministic engine still works
        raise HTTPException(503, f"Hybrid dependencies are not installed ({exc.name}). Install with: pip install 'cyberarena[hybrid]'")


@router.get("/agent/hybrid/mode")
def get_mode():
    from ..hybrid import mode
    return mode.describe()


@router.post("/agent/hybrid/mode")
def set_mode(body: dict):
    from ..hybrid import mode
    try:
        mode.set(str(body.get("mode", "")))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return mode.describe()


@router.get("/agent/hybrid/status")
def hybrid_status():
    return _hybrid().status()


@router.get("/agent/hybrid/graph")
def hybrid_graph():
    return dict(mermaid=_hybrid().graph_mermaid())


class Decision(BaseModel):
    thread_id: str
    decision: str            # approve | reopen
    note: str = ""


@router.post("/agent/hybrid/decision")
def hybrid_decision(body: Decision):
    h = _hybrid()
    try:
        return h.resume(body.thread_id, body.decision, body.note)
    except KeyError:
        raise HTTPException(404, "No case is waiting for review under that thread id.")
    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ---------------------------------------------------------------- plain-English explanation and "why did you decide that?"
import json as _json

_SITE = {}


def _site():
    if "s" not in _SITE:
        from ..core import site as sitemod
        from .investigate_svc import SITE_YAML
        _SITE["s"] = sitemod.load(str(SITE_YAML))
    return _SITE["s"]


class ExplainIn(BaseModel):
    alert: dict                      # one finished alert exactly as the triage / demo endpoints returned it
    question: str = ""
    ai: bool = True                  # False: only the offline plain-English summary


@router.post("/agent/explain")
def explain_endpoint(body: ExplainIn):
    """A plain-English summary (always, offline) and, if a question is asked and an LLM is configured, a grounded answer. Never changes a verdict."""
    from ..hybrid import explain, review
    from ..hybrid.config import HybridConfig
    if len(_json.dumps(body.alert)) > 200_000:
        raise HTTPException(413, "That alert is too large to explain.")
    if not isinstance(body.alert.get("evidence"), list):
        raise HTTPException(400, "Send one alert with its evidence list.")
    cfg = HybridConfig.from_env()
    out = explain.ask(body.alert, body.question, cfg, _site()) if body.ai and body.question.strip() else dict(plain=explain.plain_summary(body.alert), question=body.question, answer=None,
                                                                                                             cited=[], used_llm=False, error=None, skipped=None, model=None, grounded=False)
    rv = body.alert.get("review") or {}
    if body.ai and rv.get("advised") and not rv.get("note"):
        out["review"] = review.add_note(rv, body.alert.get("evidence", []), body.alert.get("classification", ""), cfg, _site())
    return out
