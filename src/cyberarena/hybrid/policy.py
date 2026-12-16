"""When to call the LLM, and how far its answer may move the verdict. Pure functions: no I/O, fully unit-tested.

Design rules (the reason the hybrid is safe to demo to an industrial audience):
  1. The deterministic engine decides. The LLM only ever ADDS one bounded, logged piece of evidence; the verdict still comes from the same
     weighted evidence model and threshold, so every conclusion remains traceable.
  2. The LLM is called only when the engine is unsure (confidence inside a band, or a gap the rules cannot close). The common case never pays for it.
  3. Asymmetric trust: the LLM may always RAISE suspicion, but it may not CLEAR an alert while hard evidence of abuse is present.
  4. The LLM must cite evidence that exists; an answer with no valid citation is ignored.
"""
from __future__ import annotations

STRENGTH = {"low": 0.5, "medium": 1.0, "high": 1.5}

# evidence the Critic or Blue derived from checks that a language model must not argue away
HARD_EVIDENCE = frozenset({
    "scope_exceeded", "ticket_signature_invalid", "ticket_self_approved", "ticketed_change_external_origin", "ticket_not_holder",
    "user_unauthorized", "safety_bypass", "plc_logic_change", "default_credentials_login", "credential_file_access",
    # added with critic-v6 (engine v4 to v7): the Critic found the ticket does not cover what happened
    "ticket_beyond_limits", "ticket_partial_cover", "unusual_source_host", "safety_bypass_unauthorised", "role_is_not_a_ticket",
})


def should_escalate(items: list[dict], confidence: float, cfg, *, ticket_has_text: bool = False) -> tuple[bool, list[str]]:
    """Return (escalate, reasons). `items` are the evidence-book items; `confidence` the engine's current confidence of an incident."""
    reasons: list[str] = []
    codes = {i["code"] for i in items}
    if cfg.band_lo <= confidence <= cfg.band_hi:
        reasons.append("uncertain_band")
    if codes and codes <= {"ids_alert"}:
        reasons.append("lone_detector_alert")
    if ("maintenance_match" in codes and not ({"scope_within", "scope_exceeded"} & codes) and ticket_has_text and confidence <= cfg.band_hi):
        reasons.append("unjudged_ticket_scope")        # a ticket covers the change but its text states no value the engine could check
    return bool(reasons), reasons


def apply_guardrails(verdict: str, strength: str, cited: list[str], items: list[dict], cfg) -> tuple[float, list[str]]:
    """Turn the LLM's structured answer into the evidence weight that is actually added (0.0 = ignored), with the reasons."""
    notes: list[str] = []
    ids = {i["id"] for i in items}
    valid = [c for c in cited if c in ids]
    if verdict == "uncertain" or strength not in STRENGTH:
        return 0.0, ["LLM was uncertain: no weight added"]
    if not valid:
        return 0.0, ["no valid evidence citation: answer ignored"]
    if len(valid) < len(cited):
        notes.append(f"{len(cited) - len(valid)} citation(s) did not exist and were dropped")
    w = min(STRENGTH[strength], cfg.max_adjust)
    if verdict == "benign":
        hard = sorted({i["code"] for i in items} & HARD_EVIDENCE)
        if hard:
            return 0.0, notes + [f"clearing blocked: hard evidence present ({', '.join(hard)})"]
        w = -w
    return w, notes
