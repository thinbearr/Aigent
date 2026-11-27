"""The 'Ask the analyst' chatbot — a conversational layer over a finished investigation.

It is a context-grounded, multi-turn assistant: every answer is constrained to the facts of the
current case (what Red breached, what Blue concluded, the evidence, timeline, MITRE mapping and
recommended actions). The conversation keeps its history, so follow-up questions ("and the second
one?", "why?") work. This is the same pattern a LangChain ConversationChain implements — a system
prompt carrying the retrieved context plus the running message history — done directly against the
OpenAI chat API so it has no heavyweight dependency.

The analyst only knows what the agent itself derived. It never sees ground truth or the switchboard.
"""
from __future__ import annotations

from . import gpt_report

SYSTEM = (
    "You are the Blue-team SOC analyst for CyberArena, discussing ONE finished ICS incident "
    "investigation with a plant operator. Rules:\n"
    "- Answer ONLY from the CASE FACTS below. Do not invent flaws, assets, events, or numbers.\n"
    "- If the evidence does not support an answer, say you cannot tell from this case's evidence.\n"
    "- Be concise and plain-spoken; a plant manager with no security background should understand "
    "you. Explain jargon the first time. Cite flaw codes (e.g. B11) and evidence ids (e.g. EV-42) "
    "when they help.\n"
    "- You investigated BLIND: you never saw which weaknesses were switched on, only the evidence.\n"
    "- Keep answers short (a few sentences) unless asked to go deep."
)

SYSTEM_WEB = (
    "You are the application-security analyst for CyberArena, discussing ONE finished security "
    "assessment of a web/API backend with its owner. Rules:\n"
    "- Answer ONLY from the CASE FACTS below. Do not invent findings, endpoints or numbers.\n"
    "- If the evidence does not support an answer, say you cannot tell from this assessment.\n"
    "- Be concise and plain-spoken; a developer with little security background should understand you. "
    "Explain jargon the first time. Cite finding codes (e.g. W04) and evidence ids (e.g. F-04) and the "
    "OWASP category when they help.\n"
    "- The scan was non-destructive (read-only); be clear about what is confirmed vs. a likely risk.\n"
    "- Keep answers short (a few sentences) unless asked to go deep."
)


def _context(red: dict | None, inv: dict | None) -> str:
    red = red or {}
    inv = inv or {}
    a = gpt_report._primary_alert(inv)
    lines: list[str] = []
    lines.append(f"Verdict: {'INCIDENT' if inv.get('incident') else 'No incident (authorised activity)'} "
                 f"(confidence {a.get('confidence', 'n/a')}).")
    if a.get("summary"):
        lines.append(f"Summary: {a['summary']}")
    if red:
        lines.append(f"Red agent ({red.get('mode', 'sweep')} mode) tried {red.get('techniques_tried', '?')} "
                     f"techniques. Breached flaws: {', '.join(red.get('breached_flaws') or []) or 'none'}. "
                     f"Held (blocked): {', '.join(red.get('held_flaws') or []) or 'none'}.")
    flaws = inv.get("flaws") or []
    if flaws:
        lines.append("Flaws Blue identified from the evidence:")
        for f in flaws:
            lines.append(f"  - {f['code']} ({f.get('severity')}, {f.get('layer')}): {f.get('plain')} — "
                         f"{f.get('means')} Fix: {f.get('fix')} [events {', '.join(f.get('event_ids', [])[:4])}]")
    if a.get("attack_path"):
        lines.append("Reconstructed attack path: " + " -> ".join(a["attack_path"]))
    ev = a.get("evidence") or []
    if ev:
        lines.append("Evidence cited:")
        for e in ev[:22]:
            lines.append(f"  - [{e.get('id')}] {e.get('text')} (weight {e.get('weight')})")
    tl = a.get("timeline") or []
    if tl:
        lines.append("Timeline:")
        for t in tl[:22]:
            lines.append(f"  - {t.get('t')} · {t.get('asset')} · {t.get('text')}")
    mitre = a.get("mitre") or []
    if mitre:
        lines.append("MITRE ATT&CK for ICS: " + ", ".join(f"{m.get('id')} {m.get('name')}" for m in mitre))
    if a.get("alternatives"):
        lines.append("Alternatives the Critic tested: "
                     + "; ".join(f"{x.get('label')} -> {x.get('outcome')}" for x in a["alternatives"]))
    if a.get("actions"):
        lines.append("Recommended actions: " + "; ".join(a["actions"]))
    if a.get("impact"):
        lines.append(f"Impact: {a['impact']}")
    return "\n".join(lines)


def answer(red: dict | None, inv: dict | None, history: list[dict]) -> str | None:
    """history is the running [{role, content}] conversation. Returns the assistant's reply."""
    is_web = (inv or {}).get("target_kind") == "http" or (red or {}).get("target_kind") == "http"
    system = (SYSTEM_WEB if is_web else SYSTEM) + "\n\n=== CASE FACTS ===\n" + _context(red, inv)
    turns = [{"role": ("assistant" if m.get("role") == "assistant" else "user"),
              "content": str(m.get("content", ""))[:2000]}
             for m in (history or [])][-14:]   # keep the last few turns as memory
    if not turns:
        return None
    return gpt_report.converse([{"role": "system", "content": system}, *turns])
