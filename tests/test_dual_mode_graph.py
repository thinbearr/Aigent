"""Both modes run through LangGraph; with the AI off the graph's verdicts equal the plain engine's, case for case."""
import glob
import json

import pytest

from cyberarena import adapters
from cyberarena.bench import runner
from cyberarena.core import engine, site as sitemod
from cyberarena.hybrid import investigate_run, mode

CASES = sorted(glob.glob("results/cases/seed-1/*"))[:40]


SITE = sitemod.load(runner.KAVERI_SITE)


def load(d):
    site = SITE
    raws = adapters.load_events(f"{d}/events.jsonl")
    tickets = adapters.load_tickets(f"{d}/tickets.csv")
    return site, tickets, engine.normalise(site, raws)


@pytest.mark.parametrize("d", CASES)
def test_graph_off_equals_plain_engine(d):
    site, tickets, ev = load(d)
    a = engine.investigate_case(site, tickets, ev, critic=True, run_id="X")
    b = investigate_run(site, tickets, ev, critic=True, run_id="X", mode="deterministic")
    assert (a.report["incident"], round(a.report["confidence"], 6)) == (b.report["incident"], round(b.report["confidence"], 6))
    assert [e["code"] for e in a.report["evidence"]] == [e["code"] for e in b.report["evidence"]] and b.graph_mode == "deterministic"


def test_off_switch_makes_zero_ai_calls(monkeypatch):
    from cyberarena.hybrid import llmcall
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    calls = []
    llmcall.set_llm("reader", lambda *a, **k: calls.append(1) or {})
    mode.set("off")
    try:
        site, tickets, ev = load(CASES[0])
        r = investigate_run(site, tickets, ev, run_id="X")
        assert r.graph_mode == "deterministic" and not calls
    finally:
        llmcall.set_llm("reader", None); mode.set("hybrid")
