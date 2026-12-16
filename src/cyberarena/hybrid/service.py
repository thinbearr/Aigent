"""Entry points for the hybrid engine: run one alert through the graph, resume a paused case, describe the graph, report status."""
from __future__ import annotations

import importlib.metadata as md
import threading
import time
import uuid

from ..core import investigate
from . import adjudicator, graph as graphmod
from .config import HybridConfig

_GRAPH = None
_GLOCK = threading.Lock()


def get_graph():
    global _GRAPH
    with _GLOCK:
        if _GRAPH is None:
            _GRAPH = graphmod.build()
        return _GRAPH


def _meta(state: dict, seconds: float) -> dict:
    llm = state.get("llm") or {}
    return dict(mode=state.get("mode"), route=state.get("route"), llm_used=bool(llm.get("called") or llm.get("cached")), llm=llm or None,
                trace=state.get("trace", []), seconds=round(seconds, 3))


def run_case(site, tickets, window: dict, *, index: int = 1, mode: str = "hybrid", critic: bool = True, review: bool = False,
             trail=None, cfg: HybridConfig | None = None, budget: dict | None = None) -> dict:
    """Investigate one alert window. Returns the shared result shape plus `hybrid` (route, LLM call, per-node timings) and `thread_id`/`status`."""
    cfg = cfg or HybridConfig.from_env()
    key = uuid.uuid4().hex
    run = investigate.Run(f"{index:03d}", window["events"], window["alert"], site, tickets, critic=critic, delay=0, trail=trail)
    graphmod.register(key, run=run, window=window, cfg=cfg, index=index, budget=budget if budget is not None else {"calls": 0})
    t0 = time.perf_counter()
    try:
        state = get_graph().invoke({"key": key, "mode": mode, "review": review, "trace": []}, config={"configurable": {"thread_id": key}})
    finally:
        with graphmod._REG_LOCK:
            graphmod.REGISTRY.pop(key, None)
    result = dict(state["result"])
    result["hybrid"] = _meta(state, time.perf_counter() - t0)
    result["thread_id"] = key
    result["status"] = "awaiting_human_review" if state.get("__interrupt__") else "complete"
    return result


def resume(thread_id: str, decision: str, note: str = "") -> dict:
    """Resume a case paused for human review. decision: approve | reopen."""
    if decision not in ("approve", "reopen"):
        raise ValueError("decision must be 'approve' or 'reopen'")
    from langgraph.types import Command
    g = get_graph()
    cfg = {"configurable": {"thread_id": thread_id}}
    if not g.get_state(cfg).values:
        raise KeyError("unknown or finished case")
    state = g.invoke(Command(resume=dict(decision=decision, note=note[:500], at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))), config=cfg)
    result = dict(state["result"])
    result["hybrid"] = _meta(state, sum(t["seconds"] for t in state.get("trace", [])))
    result["thread_id"] = thread_id
    result["review"] = state.get("review_decision")
    result["status"] = "approved" if decision == "approve" else "reopened"
    return result


def system_H(site, tickets, events, alert):
    """Benchmark system H (hybrid), same signature as systems A-E in core/systems.py."""
    from ..core import engine
    window = dict(alert=alert, events=events, hits=1)
    t0 = time.perf_counter()
    r = run_case(site, tickets, window, mode="hybrid", critic=True)
    h = r["hybrid"]
    return dict(incident=r["incident"], confidence=r["confidence"], tool_calls=r["tool_calls"], prelim=r["first_read"]["confidence"],
                overturned=r["overturned"], evidence=[dict(code=e["code"], weight=e["weight"]) for e in r["evidence"]], mitre=[m["id"] for m in r["mitre"]],
                seconds=time.perf_counter() - t0, llm_calls=1 if h["llm_used"] and not (h["llm"] or {}).get("cached") else 0,
                tokens=(h["llm"] or {}).get("tokens_in", 0) + (h["llm"] or {}).get("tokens_out", 0), escalated=bool((h["route"] or {}).get("use_llm")))


def status() -> dict:
    cfg = HybridConfig.from_env()
    try:
        ver = {p: md.version(p) for p in ("langgraph", "langchain-openai", "openai")}
    except md.PackageNotFoundError:
        ver = {}
    return dict(llm_available=adjudicator.available(cfg), provider="openai", model=cfg.model, key_configured=cfg.key_present(), llm_enabled=cfg.enabled,
                band=[cfg.band_lo, cfg.band_hi], max_adjust=cfg.max_adjust, redaction=cfg.redact, call_cap_per_request=cfg.max_calls,
                circuit_open=adjudicator.breaker_open(), stats=dict(adjudicator.STATS), versions=ver,
                guardrails=["LLM adds one bounded, logged evidence item; verdict still comes from the evidence model",
                            "called only when the engine is unsure", "may raise suspicion freely; may not clear an alert while hard evidence is present",
                            "must cite existing evidence ids", "fails safe to the deterministic verdict"])


def graph_mermaid() -> str:
    return get_graph().get_graph().draw_mermaid()
