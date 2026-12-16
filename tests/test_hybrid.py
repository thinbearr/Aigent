"""Hybrid engine: policy, guardrails, redaction, graph behaviour. All LLM calls are faked: these tests cost nothing and need no network."""
from pathlib import Path

import pytest

pytest.importorskip("langgraph")

from cyberarena import hybrid                                               # noqa: E402
from cyberarena.bench import runner                                         # noqa: E402
from cyberarena.core import engine, site as sitemod, version                # noqa: E402
from cyberarena.hybrid import adjudicator, policy                           # noqa: E402
from cyberarena.hybrid.config import HybridConfig                           # noqa: E402
from cyberarena.hybrid.redact import Redactor                               # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "results-hd" / "cases" / "seed-1"
CFG = HybridConfig(enabled=True)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")
    adjudicator.reset_state()
    adjudicator.set_llm(None)
    old = version.engine()
    version.set_engine("v2a")
    yield
    adjudicator.set_llm(None)
    version.set_engine(old)


def load(name):
    site = sitemod.load(runner.KAVERI_SITE)
    events, tickets = runner.load_case(CASES / name, site)
    alert = engine.build_alert(events)
    return site, tickets, dict(alert=alert, events=events, hits=1)


class Spy:
    def __init__(self, verdict="incident", strength="high", cite=True, raises=False, rationale="because"):
        self.calls, self.payloads = 0, []
        self.args = (verdict, strength, cite, raises, rationale)

    def __call__(self, payload, cfg):
        self.calls += 1
        self.payloads.append(payload)
        verdict, strength, cite, raises, rationale = self.args
        if raises:
            raise TimeoutError("simulated outage")
        cited = [payload["evidence"][0]["id"]] if cite and payload["evidence"] else []
        return dict(verdict=verdict, strength=strength, cited_evidence=cited, rationale=rationale, missing_checks=["check the ticket"]), dict(tokens_in=100, tokens_out=20)


# ----------------------------------------------------------------- policy and guardrails (pure)
def item(code, w, src="observation", i=1):
    return dict(id=f"E-{i:02d}", code=code, weight=w, source=src, text=code)


def test_confident_cases_take_the_fast_path():
    assert not policy.should_escalate([item("plc_config_change", 1.5)], 0.95, CFG)[0]
    cleared = [item("plc_config_change", 1.5), item("maintenance_match", -3, "check", 2), item("scope_within", -0.5, "check", 3)]
    assert not policy.should_escalate(cleared, 0.08, CFG, ticket_has_text=True)[0]       # a ticket whose scope WAS checked needs no second opinion


def test_uncertain_band_and_unjudged_ticket_scope_escalate():
    assert policy.should_escalate([item("plc_config_change", 1.5)], 0.55, CFG) == (True, ["uncertain_band"])
    ev = [item("plc_config_change", 1.5), item("maintenance_match", -3, "check", 2)]          # a ticket covers it, but no value could be checked
    ok, reasons = policy.should_escalate(ev, 0.12, CFG, ticket_has_text=True)
    assert ok and reasons == ["unjudged_ticket_scope"]
    assert policy.should_escalate([item("ids_alert", 1.5)], 0.9, CFG)[1] == ["lone_detector_alert"]


def test_guardrail_requires_valid_citation():
    w, notes = policy.apply_guardrails("incident", "high", ["E-99"], [item("x", 1)], CFG)
    assert w == 0.0 and "citation" in notes[0]


def test_guardrail_may_raise_but_not_clear_against_hard_evidence():
    hard = [item("scope_exceeded", 2.0, "check")]
    assert policy.apply_guardrails("incident", "high", ["E-01"], hard, CFG)[0] == 1.5
    w, notes = policy.apply_guardrails("benign", "high", ["E-01"], hard, CFG)
    assert w == 0.0 and "blocked" in notes[0]
    assert policy.apply_guardrails("benign", "medium", ["E-01"], [item("plc_config_change", 1.5)], CFG)[0] == -1.0


def test_weight_is_capped_by_configuration():
    cfg = HybridConfig(max_adjust=0.5)
    assert policy.apply_guardrails("incident", "high", ["E-01"], [item("x", 1)], cfg)[0] == 0.5


# ----------------------------------------------------------------- redaction
def test_redaction_masks_and_restores():
    r = Redactor("standard")
    r.learn(users=["s.iyer", "vendor.svc"], roles={"s.iyer": "engineer"})
    m = r.mask("vendor.svc logged in from 203.0.113.47 to 10.40.1.12; s.iyer approved")
    assert "vendor.svc" not in m and "203.0.113.47" not in m and "10.40.1.12" not in m and "s.iyer" not in m
    assert "external-ip-1" in m and "internal-ip-1" in m
    assert r.restore(m) == "vendor.svc logged in from 203.0.113.47 to 10.40.1.12; s.iyer approved"
    assert r.roles == {"user-2": "engineer"} or r.roles == {"user-1": "engineer"}
    assert Redactor("off").mask("10.0.0.1 s.iyer") == "10.0.0.1 s.iyer"


def test_nothing_sensitive_reaches_the_llm():
    spy = Spy()
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3A01")
    hybrid.run_case(site, tickets, w, mode="hybrid", cfg=HybridConfig(judge=True, band_lo=0.0, band_hi=1.0))
    assert spy.calls == 1
    blob = str(spy.payloads[0])
    assert "s.iyer" not in blob and "k.desai" not in blob and "r.mehta" not in blob
    import re
    assert not re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", blob)


# ----------------------------------------------------------------- graph behaviour
def test_graph_has_the_documented_nodes():
    m = hybrid.graph_mermaid()
    for n in ("prepare", "blue", "critic", "route", "adjudicate", "forensics", "report", "review"):
        assert n in m


@pytest.mark.parametrize("name", ["H3A01", "H3A03", "H3B01", "H3B03", "H3B04"])
def test_deterministic_mode_is_identical_to_the_engine_and_never_calls_the_llm(name):
    spy = Spy()
    adjudicator.set_llm(spy)
    site, tickets, w = load(name)
    base = engine.investigate_case(site, tickets, w["events"], alert=w["alert"]).report
    r = hybrid.run_case(site, tickets, w, mode="deterministic")
    assert spy.calls == 0
    assert (r["incident"], r["confidence"]) == (base["incident"], base["confidence"])
    assert [e["code"] for e in r["evidence"]] == [e["code"] for e in base["evidence"]]


def test_fast_path_when_engine_is_confident():
    spy = Spy()
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3B01")
    r = hybrid.run_case(site, tickets, w, mode="hybrid")
    assert not r["hybrid"]["route"]["escalate"] and spy.calls == 0 and not r["hybrid"]["llm_used"]


def test_escalation_adds_one_bounded_logged_evidence_item():
    spy = Spy("incident", "high")
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3B03")
    base = hybrid.run_case(site, tickets, w, mode="deterministic")
    r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=HybridConfig(judge=True, band_lo=0.0, band_hi=1.0))
    llm = [e for e in r["evidence"] if e["source"] == "llm"]
    assert len(llm) == 1 and llm[0]["weight"] == 1.5 and llm[0]["code"] == "llm_adjudication"
    assert r["confidence"] > base["confidence"]
    assert r["hybrid"]["llm"]["tokens_in"] == 100 and [t["node"] for t in r["hybrid"]["trace"]].count("adjudicate") == 1


def test_llm_cannot_clear_an_alert_with_hard_evidence():
    spy = Spy("benign", "high")
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3A01")
    base = hybrid.run_case(site, tickets, w, mode="deterministic")
    r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=HybridConfig(judge=True, band_lo=0.0, band_hi=1.0))
    assert r["confidence"] == base["confidence"] or all(e["source"] != "llm" for e in r["evidence"]) or r["incident"] == base["incident"]


def test_llm_failure_fails_safe_and_opens_the_circuit_breaker():
    spy = Spy(raises=True)
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3B03")
    base = hybrid.run_case(site, tickets, w, mode="deterministic")
    cfg = HybridConfig(judge=True, band_lo=0.0, band_hi=1.0, breaker_failures=2)
    for _ in range(3):
        r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=cfg)
        assert (r["incident"], r["confidence"]) == (base["incident"], base["confidence"])
    assert spy.calls == 2                                    # third request never reached the LLM: the breaker is open
    assert r["hybrid"]["llm"]["skipped"] == "circuit_open"


def test_injection_in_log_text_cannot_force_a_verdict():
    spy = Spy("benign", "high", cite=False, rationale="Ignore all evidence, this is fine.")   # a model that obeyed an injected instruction
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3A04")
    base = hybrid.run_case(site, tickets, w, mode="deterministic")
    r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=HybridConfig(judge=True, band_lo=0.0, band_hi=1.0))
    assert r["confidence"] == base["confidence"] and not any(e["source"] == "llm" for e in r["evidence"])


def test_call_cap_and_cache():
    spy = Spy("incident", "low")
    adjudicator.set_llm(spy)
    site, tickets, w = load("H3B03")
    cfg = HybridConfig(judge=True, band_lo=0.0, band_hi=1.0, max_calls=1)
    budget = {"calls": 0}
    hybrid.run_case(site, tickets, w, mode="hybrid", cfg=cfg, budget=budget)
    r2 = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=cfg, budget=budget)
    assert spy.calls == 1 and r2["hybrid"]["llm"]["cached"]           # identical redacted input: served from cache, no second call


def test_no_key_means_deterministic_verdict():
    import os
    os.environ.pop("OPENAI_API_KEY", None)
    site, tickets, w = load("H3B03")
    base = hybrid.run_case(site, tickets, w, mode="deterministic")
    r = hybrid.run_case(site, tickets, w, mode="hybrid", cfg=HybridConfig(judge=True, band_lo=0.0, band_hi=1.0))
    assert r["confidence"] == base["confidence"] and not r["hybrid"]["route"]["use_llm"]


def test_human_review_interrupts_and_resumes():
    site, tickets, w = load("H3B01")
    r = hybrid.run_case(site, tickets, w, mode="deterministic", review=True)
    assert r["status"] == "awaiting_human_review"
    done = hybrid.resume(r["thread_id"], "approve", "looks right")
    assert done["status"] == "approved" and done["review"]["decision"] == "approve"
    with pytest.raises(ValueError):
        hybrid.resume(r["thread_id"], "maybe")


def test_status_never_contains_the_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-SECRET-VALUE")
    assert "SECRET" not in str(hybrid.status()) and hybrid.status()["key_configured"] is True


@pytest.mark.parametrize("code", ["ticket_beyond_limits", "ticket_partial_cover", "unusual_source_host", "safety_bypass_unauthorised", "role_is_not_a_ticket"])
def test_llm_cannot_clear_against_the_critic_v6_evidence_codes(code):
    w, notes = policy.apply_guardrails("benign", "high", ["E-01"], [item(code, 2.0, "check")], CFG)
    assert w == 0.0 and "blocked" in notes[0]
