"""The LangGraph state machine around the existing engine.

    prepare -> blue -> critic -> route --(engine unsure & LLM available & hybrid mode)--> adjudicate --\
                                    \\--(otherwise: the fast path, no LLM, no network)----------------> forensics -> report -> [review] -> END

Every node wraps an existing, tested engine stage (core/investigate.py is not modified). Non-serialisable objects (the Run) live in a registry keyed
by thread id; the graph state carries only JSON-friendly data, so any LangGraph checkpointer works. `review` is a human-in-the-loop interrupt: the
graph pauses at the end and resumes when a person approves or reopens the case.
"""
from __future__ import annotations

import operator
import threading
import time
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ..core import investigate
from . import adjudicator, policy
from ..core.result_shape import shape

REGISTRY: dict[str, dict] = {}
_REG_LOCK = threading.Lock()


class State(TypedDict, total=False):
    key: str                                   # registry key = LangGraph thread id
    mode: str                                  # deterministic | hybrid
    review: bool
    route: dict
    llm: dict
    trace: Annotated[list, operator.add]       # one entry per node: name, seconds, detail
    result: dict
    review_decision: dict


def register(key: str, **entry):
    with _REG_LOCK:
        REGISTRY[key] = entry


def _ctx(state) -> dict:
    return REGISTRY[state["key"]]


def node(name):
    def deco(fn):
        def wrapped(state):
            t0 = time.perf_counter()
            upd = fn(state) or {}
            detail = upd.pop("_detail", {})
            upd["trace"] = [dict(node=name, seconds=round(time.perf_counter() - t0, 4), **detail)]
            return upd
        wrapped.__name__ = name
        return wrapped
    return deco


# ---------------------------------------------------------------- nodes
@node("prepare")
def n_prepare(state):
    run = _ctx(state)["run"]
    run.phase("alert")
    run.emit("System", "alert", run.alert["text"], asset=run.alert["asset"], t=run.alert["t"],
             why="Detection rules raise this alert. Everything after it is the investigation they do not do.")
    run.emit("Orchestrator", "message", "Objective: determine whether this alert is a real compromise. Plan: Blue investigates, "
             + ("the Critic challenges, " if run.critic else "(Critic disabled), ")
             + ("an LLM second opinion only if the engine is unsure, " if state.get("mode") == "hybrid" else "")
             + "Forensics reconstructs, a human reviews.", why="The Orchestrator plans and delegates. It has no direct access to the plant.")


@node("blue")
def n_blue(state):
    run = _ctx(state)["run"]
    investigate.blue_investigate(run)
    return {"_detail": dict(evidence=len(run.book.items), confidence=round(run.book.confidence, 3))}


@node("critic")
def n_critic(state):
    run = _ctx(state)["run"]
    if run.critic:
        investigate.critic_stage(run)
    else:
        run.emit("Orchestrator", "message", "Critic disabled: accepting Blue's preliminary verdict as final.",
                 why="This is System C of the evaluation (multi-agent without a Critic).")
    return {"_detail": dict(evidence=len(run.book.items), confidence=round(run.book.confidence, 3))}


@node("route")
def n_route(state):
    ctx = _ctx(state)
    run, cfg = ctx["run"], ctx["cfg"]
    has_text = any(t.valid and t.description for t in run.tickets.tickets)
    escalate, reasons = policy.should_escalate(run.book.items, run.book.confidence, cfg, ticket_has_text=has_text)
    judge_on = bool(getattr(cfg, "judge", False))
    use = escalate and state.get("mode") == "hybrid" and judge_on and adjudicator.available(cfg)
    why = ("deterministic mode: the LLM is never called" if state.get("mode") != "hybrid" else
           "the engine is confident: fast path, no LLM call" if not escalate else
           "the engine is unsure and the AI judge is on: asking for a second opinion" if use else
           "the engine is unsure: flagged for a person to look at; the verdict is not changed" if (escalate and not judge_on) else
           "the engine is unsure but no LLM is available: deterministic verdict stands")
    run.emit("Orchestrator", "message", f"Routing: {why}.", why="Routing is a pure function of the evidence, not a model's decision.")
    return {"route": dict(escalate=escalate, use_llm=use, reasons=reasons, confidence=round(run.book.confidence, 3), why=why),
            "_detail": dict(escalate=escalate, use_llm=use, reasons=reasons)}


def after_route(state) -> str:
    return "adjudicate" if state["route"]["use_llm"] else "forensics"


@node("adjudicate")
def n_adjudicate(state):
    ctx = _ctx(state)
    run, cfg = ctx["run"], ctx["cfg"]
    before = run.book.confidence
    res = adjudicator.adjudicate(run, state["route"]["reasons"], cfg, ctx["budget"])
    if res["weight"]:
        sign = "+" if res["weight"] > 0 else ""
        run.add_evidence("LLM Adjudicator", "llm_adjudication", res["weight"],
                         f"LLM second opinion ({res['verdict']}, {res['strength']}): {res['rationale']}", source="llm",
                         detail=f"model {res['model']}; cited {', '.join(res['cited'])}; weight {sign}{res['weight']}")
    elif res["called"] or res["cached"] or res["error"] or res["skipped"]:
        why = res["error"] or res["skipped"] or ("; ".join(res["notes"]) or "no weight added")
        run.emit("LLM Adjudicator", "message", f"Second opinion not applied: {why}.", why="The deterministic verdict stands unless the LLM's answer passes every guardrail.")
    res["confidence_before"], res["confidence_after"] = round(before, 3), round(run.book.confidence, 3)
    return {"llm": res, "_detail": dict(called=res["called"], cached=res["cached"], weight=res["weight"], error=bool(res["error"]), skipped=res["skipped"])}


@node("forensics")
def n_forensics(state):
    investigate.forensics_stage(_ctx(state)["run"])


@node("report")
def n_report(state):
    ctx = _ctx(state)
    run = ctx["run"]
    investigate.build_report(run)
    if run.trail is not None:
        run.trail.close_case(run)
    run.status = "awaiting_review"
    result = shape(run, ctx["index"], ctx["window"])
    with _REG_LOCK:
        REGISTRY.pop(state["key"], None)
    return {"result": result}


def after_report(state) -> str:
    return "review" if state.get("review") else END


@node("review")
def n_review(state):
    decision = interrupt(dict(case=state["result"]["id"], question="Approve this verdict or reopen the case?", verdict=state["result"]["classification"]))
    return {"review_decision": decision}


# ---------------------------------------------------------------- assembly
def build(checkpointer=None):
    g = StateGraph(State)
    for name, fn in (("prepare", n_prepare), ("blue", n_blue), ("critic", n_critic), ("route", n_route), ("adjudicate", n_adjudicate),
                     ("forensics", n_forensics), ("report", n_report), ("review", n_review)):
        g.add_node(name, fn)
    g.add_edge(START, "prepare")
    g.add_edge("prepare", "blue")
    g.add_edge("blue", "critic")
    g.add_edge("critic", "route")
    g.add_conditional_edges("route", after_route, {"adjudicate": "adjudicate", "forensics": "forensics"})
    g.add_edge("adjudicate", "forensics")
    g.add_edge("forensics", "report")
    g.add_conditional_edges("report", after_report, {"review": "review", END: END})
    g.add_edge("review", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())
