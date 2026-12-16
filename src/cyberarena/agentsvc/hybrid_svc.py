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
