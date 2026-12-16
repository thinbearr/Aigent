"""The optional n8n files are well-formed, wired end to end, loopback-only, and match what the notifier sends. (The real n8n is exercised by tests/test_n8n_real.py when it is running.)"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_workflow_is_connected_from_the_webhook_to_the_answer():
    wf = json.loads((ROOT / "n8n/cyberarena-alerts.workflow.json").read_text())[0]
    names = {n["name"] for n in wf["nodes"]}
    chain, cur = ["CyberArena webhook"], "CyberArena webhook"
    while cur in wf["connections"]:
        cur = wf["connections"][cur]["main"][0][0]["node"]
        assert cur in names
        chain.append(cur)
    assert chain[0] == "CyberArena webhook" and chain[-1] == "Answer the webhook" and len(chain) == 5
    hook = next(n for n in wf["nodes"] if n["type"] == "n8n-nodes-base.webhook")
    assert hook["parameters"]["httpMethod"] == "POST" and hook["parameters"]["options"]["rawBody"] is True          # the signature covers the exact bytes
    assert hook["parameters"]["path"] == "cyberarena-alert" and "cyberarena-alert" in __import__("cyberarena.live.notify", fromlist=["x"]).NotifyConfig.url


def test_workflow_code_checks_the_same_signature_the_notifier_makes():
    code = next(n for n in json.loads((ROOT / "n8n/cyberarena-alerts.workflow.json").read_text())[0]["nodes"] if n["type"] == "n8n-nodes-base.code")["parameters"]["jsCode"]
    for must in ("createHmac('sha256'", "x-cyberarena-signature", "x-cyberarena-timestamp", "ts + '.' + raw", "'sha256=' +", "timingSafeEqual", "< 300"):
        assert must in code, must


def test_compose_publishes_only_on_loopback_and_shares_the_demo_secret():
    d = yaml.safe_load((ROOT / "docker-compose.n8n.yml").read_text())
    assert all(p.startswith("127.0.0.1:") for s in d["services"].values() for p in s.get("ports", []))
    assert "crypto" in d["services"]["n8n"]["environment"]["NODE_FUNCTION_ALLOW_BUILTIN"]
    assert "cyberarena-local-demo" in d["services"]["n8n"]["environment"]["CYBERARENA_SECRET"]


def test_the_credential_points_at_the_mailhog_service():
    c = json.loads((ROOT / "n8n/mailhog.credentials.json").read_text())[0]
    wf = json.loads((ROOT / "n8n/cyberarena-alerts.workflow.json").read_text())[0]
    email = next(n for n in wf["nodes"] if n["type"] == "n8n-nodes-base.emailSend")
    assert c["data"]["host"] == "mailhog" and c["id"] == email["credentials"]["smtp"]["id"]
