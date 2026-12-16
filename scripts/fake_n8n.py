"""A stand-in for the n8n workflow, for development and for demos without Docker: listens where n8n would, verifies the signature like the workflow does,
formats the owner's message, prints it, and confirms back to CyberArena (the same round trip the real workflow makes).

    python scripts/fake_n8n.py          # http://127.0.0.1:5678/webhook/cyberarena-alert
"""
import json, os, sys, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cyberarena.live import notify

SECRET = os.environ.get("N8N_WEBHOOK_SECRET", "cyberarena-local-demo")
AGENT = os.environ.get("AGENT_URL", "http://127.0.0.1:8200")


def message(p: dict) -> str:
    icon = {"high": "ALERT", "medium": "REVIEW", "info": "INFO"}.get(p.get("severity"), "INFO")
    lines = [f"[{icon}] {p['title']}", p.get("summary", ""), ""]
    if p.get("review", {}).get("advised"):
        lines += ["A person should look at this:"] + [f"  - {x}" for x in p["review"]["why"]]
    if p.get("next_steps"):
        lines += ["Suggested next steps:"] + [f"  - {x}" for x in p["next_steps"]]
    lines += ["", f"Open: {p.get('link', '')}"]
    return "\n".join(lines)


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        ok = notify.verify(SECRET, self.headers.get("X-CyberArena-Timestamp", ""), body, self.headers.get("X-CyberArena-Signature", ""))
        if not ok:
            self.send_response(401); self.end_headers(); print("rejected: bad or missing signature", flush=True); return
        p = json.loads(body)
        text = message(p)
        print("\n" + "=" * 60 + "\n" + text + "\n" + "=" * 60, flush=True)
        try:
            urllib.request.urlopen(urllib.request.Request(AGENT + "/agent/live/ack", data=json.dumps(dict(id=p["id"], message=text, channel="stand-in for n8n")).encode(),
                                    headers={"Content-Type": "application/json", "X-CyberArena-Ack": SECRET}, method="POST"), timeout=5)
        except Exception as e:
            print("could not confirm back:", e, flush=True)
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b'{"ok":true}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"stand-in for n8n listening on http://127.0.0.1:5678/webhook/cyberarena-alert (verifying with the demo secret)", flush=True)
    HTTPServer(("127.0.0.1", 5678), H).serve_forever()
