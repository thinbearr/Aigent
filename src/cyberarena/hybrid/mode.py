"""Dual mode: 'hybrid' (the AI may read tickets, flag cases and answer questions) or 'off' (no AI call is ever made).
The engine's verdicts never depend on the AI, so 'off' is the free, offline, reproducible mode. The choice lives in this process (env HYBRID_LLM),
so it applies at once to the monitor, the website and triage, and resets to the environment's value when the agent restarts."""
from __future__ import annotations

import os

MODES = ("hybrid", "off")


def get() -> str:
    return "off" if os.environ.get("HYBRID_LLM", "on").lower() == "off" else "hybrid"


def set(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    os.environ["HYBRID_LLM"] = "off" if mode == "off" else "on"
    return get()


def graph_mode() -> str:
    """What the LangGraph run is told: 'hybrid' (AI nodes may run) or 'deterministic' (same graph, AI nodes skipped)."""
    return "hybrid" if get() == "hybrid" else "deterministic"


def describe() -> dict:
    from .config import HybridConfig
    cfg = HybridConfig.from_env()
    return dict(mode=get(), key_configured=cfg.key_present(), will_call_ai=cfg.enabled and cfg.key_present(),
                note={"hybrid": "The AI reads free-text work orders, flags cases for review and answers 'Ask why'. Uses your API key (small, only when needed).",
                      "off": "No AI call is made. Verdicts are the same; free-text work orders are not read and 'Ask why' falls back to the built-in summary."}[get()])
