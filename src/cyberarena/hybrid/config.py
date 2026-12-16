"""Hybrid-engine settings, all from environment variables (see docs/HYBRID.md). The API key is read, never stored or returned."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _f(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


@dataclass(frozen=True)
class HybridConfig:
    model: str = "gpt-4.1-mini"        # fast, non-reasoning, supports structured output; override with HYBRID_MODEL
    band_lo: float = 0.40              # the engine is "unsure" when its confidence of an incident is inside [band_lo, band_hi]
    band_hi: float = 0.70
    max_adjust: float = 1.5            # largest evidence weight the LLM may add (the engine's own checks use up to +-3)
    timeout_s: float = 15.0
    max_calls: int = 25                # LLM calls per triage request (cost cap)
    redact: str = "standard"           # off | standard (IPs, user names) | strict (also hosts and ticket ids)
    breaker_failures: int = 3          # consecutive failures that open the circuit breaker
    breaker_cooldown_s: float = 60.0
    enabled: bool = True               # HYBRID_LLM=off switches the LLM off entirely

    @classmethod
    def from_env(cls) -> "HybridConfig":
        return cls(model=os.environ.get("HYBRID_MODEL", cls.model), band_lo=_f("HYBRID_BAND_LO", cls.band_lo), band_hi=_f("HYBRID_BAND_HI", cls.band_hi),
                   max_adjust=_f("HYBRID_MAX_ADJUST", cls.max_adjust), timeout_s=_f("HYBRID_TIMEOUT_S", cls.timeout_s),
                   max_calls=int(_f("HYBRID_MAX_CALLS", cls.max_calls)), redact=os.environ.get("HYBRID_REDACT", cls.redact).lower(),
                   enabled=os.environ.get("HYBRID_LLM", "on").lower() != "off")

    def key_present(self) -> bool:
        return bool(os.environ.get("OPENAI_API_KEY"))
