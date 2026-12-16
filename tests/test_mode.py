import os

from cyberarena.hybrid import llmcall, mode
from cyberarena.hybrid.config import HybridConfig


def test_off_means_no_ai_even_with_a_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test"); monkeypatch.setenv("HYBRID_LLM", "on")
    assert mode.get() == "hybrid" and llmcall.available(HybridConfig.from_env(), "reader")
    mode.set("off")
    assert mode.get() == "off" and not llmcall.available(HybridConfig.from_env(), "reader") and not mode.describe()["will_call_ai"]
    mode.set("hybrid")
    assert mode.get() == "hybrid"


def test_bad_mode_rejected():
    import pytest
    with pytest.raises(ValueError):
        mode.set("sometimes")
