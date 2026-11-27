"""Tests for the universal backend scanner and its web investigation."""
from __future__ import annotations

from cyberarena.agentsvc import web_investigate, webscan


def test_norm_base():
    assert webscan.norm_base("127.0.0.1:7788/") == "http://127.0.0.1:7788"
    assert webscan.norm_base("https://api.x.com/v1/") == "https://api.x.com/v1"
    assert webscan.norm_base("http://h/a/") == "http://h/a"


def test_scope_guard_blocks_other_hosts():
    ctx = webscan.Ctx("http://127.0.0.1:7788")
    r = ctx.fetch("http://evil.example/steal")
    assert "out-of-scope" in (r["error"] or "")
    assert ctx.n == 0  # blocked before any network call


def test_is_localhost():
    assert webscan.is_localhost("http://localhost:3000")
    assert webscan.is_localhost("http://127.0.0.1:8000")
    assert not webscan.is_localhost("https://api.example.com")


def test_catalog_complete():
    for code, c in webscan.CATALOG.items():
        for field in ("title", "severity", "layer", "cwe", "plain", "means", "fix"):
            assert c.get(field), f"{code} missing {field}"
        assert c["severity"] in webscan.SEV_WEIGHT


def test_risk_scoring():
    findings = [{"severity": "critical", "weight": 3.0}, {"severity": "high", "weight": 2.2}]
    risk = webscan._risk(findings)
    assert risk["label"] == "critical"
    assert risk["by_severity"]["critical"] == 1 and risk["by_severity"]["high"] == 1
    assert 0 <= risk["score"] <= 100
    assert webscan._risk([])["label"] == "clean"


def _synthetic_scan():
    f1 = webscan._finding("W04", "/.env", "/.env returned secrets")
    f2 = webscan._finding("W01", "/", "missing CSP")
    return {
        "attempts": [], "techniques_tried": 20, "breached_flaws": ["W04", "W01"], "held_flaws": [],
        "footholds": [], "baseline_event_id": 0, "mode": "sweep", "target_kind": "http",
        "target_url": "http://127.0.0.1:7788", "recon": {"is_localhost": True, "https": False},
        "findings": [f1, f2], "risk": webscan._risk([f1, f2]), "audit": [], "requests": 20,
        "summary": "found 2",
    }


def test_web_investigate_shape():
    inv = web_investigate.investigate(_synthetic_scan(), critic=True)
    assert inv["target_kind"] == "http"
    assert inv["incident"] is True            # W04 critical -> incident
    assert {f["code"] for f in inv["flaws"]} == {"W04", "W01"}
    a = inv["alerts"][0]
    # every field the UI renders must be present
    for key in ("alert", "asset", "confidence", "summary", "evidence", "alternatives",
                "timeline", "mitre", "actions", "checklist", "steps", "audit", "attack_path"):
        assert key in a, f"alert missing {key}"
    assert 0 <= a["confidence"] <= 1
    assert any(m["id"].startswith("A") for m in a["mitre"])   # OWASP categories
    assert a["steps"] and a["steps"][0]["agent"] == "Orchestrator"


def test_critic_rejects_local_only_findings():
    f_http = webscan._finding("W13", "/", "plain http")   # no-TLS, but on localhost
    scan = _synthetic_scan()
    scan["findings"] = [f_http]
    inv = web_investigate.investigate(scan, critic=True)
    # On a localhost target the Critic should reject the "no HTTPS" finding as expected-in-dev
    assert "W13" not in {f["code"] for f in inv["flaws"]}
    assert any("W13" in alt["label"] for alt in inv["alerts"][0]["alternatives"])
