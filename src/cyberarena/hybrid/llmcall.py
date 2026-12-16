"""One safe way to ask an LLM a structured question, shared by the ticket reader, the review note and the explainer.

Never raises: returns (answer | None, info). Per-task cache, circuit breaker and counters; the answer is validated by a Pydantic schema; models that take no
temperature (reasoning models) are handled. A test or another provider can replace the call with `set_llm(task, fn)` where fn(payload, system, cfg, model) -> (dict, usage).
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import OrderedDict
from typing import Callable

_LOCK = threading.Lock()
_CACHE: "OrderedDict[str, tuple[dict, dict]]" = OrderedDict()
_BREAKER: dict[str, dict] = {}
STATS: dict[str, dict] = {}
_OVERRIDE: dict[str, Callable] = {}
BREAKER_FAILURES, BREAKER_COOLDOWN = 3, 60.0


def set_llm(task: str, fn: Callable | None):
    if fn is None:
        _OVERRIDE.pop(task, None)
    else:
        _OVERRIDE[task] = fn


def reset_state():
    with _LOCK:
        _CACHE.clear(); _BREAKER.clear(); STATS.clear()


def available(cfg, task: str) -> bool:
    return cfg.enabled and (task in _OVERRIDE or cfg.key_present())


def _stats(task):
    return STATS.setdefault(task, dict(calls=0, cached=0, errors=0, tokens_in=0, tokens_out=0, seconds=0.0))


def _reasoning_model(model: str) -> bool:
    return model.startswith(("gpt-5", "o1", "o3", "o4"))


def _openai(schema, system: str, payload: dict, cfg, model: str):
    from langchain_openai import ChatOpenAI
    kw = dict(model=model, timeout=cfg.timeout_s, max_retries=1, api_key=os.environ["OPENAI_API_KEY"])
    kw.update(reasoning_effort="low") if _reasoning_model(model) else kw.update(temperature=0)
    structured = ChatOpenAI(**kw).with_structured_output(schema, include_raw=True)
    out = structured.invoke([("system", system), ("human", json.dumps(payload, ensure_ascii=False))])
    if out.get("parsing_error") or out.get("parsed") is None:
        raise ValueError(f"unparseable model output: {out.get('parsing_error')}")
    um = getattr(out["raw"], "usage_metadata", None) or {}
    return out["parsed"].model_dump(), dict(tokens_in=um.get("input_tokens", 0), tokens_out=um.get("output_tokens", 0))


def call(task: str, schema, system: str, payload: dict, cfg, model: str | None = None) -> tuple[dict | None, dict]:
    model = model or cfg.model_for(task)
    info = dict(task=task, model=model, called=False, cached=False, skipped=None, error=None, seconds=0.0, tokens_in=0, tokens_out=0)
    if not available(cfg, task):
        info["skipped"] = "llm_unavailable" if cfg.enabled else "llm_disabled"
        return None, info
    with _LOCK:
        br = _BREAKER.setdefault(task, dict(failures=0, open_until=0.0))
        if time.time() < br["open_until"]:
            info["skipped"] = "circuit_open"
            return None, info
    key = hashlib.sha256((task + model + system + json.dumps(payload, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    t0 = time.perf_counter()
    try:
        with _LOCK:
            hit = _CACHE.get(key)
            if hit:
                _CACHE.move_to_end(key)
        if hit:
            ans, usage = hit
            info["cached"] = True
            with _LOCK:
                _stats(task)["cached"] += 1
        else:
            fn = _OVERRIDE.get(task)
            ans, usage = fn(payload, system, cfg, model) if fn else _openai(schema, system, payload, cfg, model)
            if schema is not None:
                ans = schema(**ans).model_dump()                  # the same validation whether the answer came from the LLM or a test double
            with _LOCK:
                _CACHE[key] = (ans, usage)
                while len(_CACHE) > 1024:
                    _CACHE.popitem(last=False)
                br["failures"] = 0
                st = _stats(task)
                st["calls"] += 1; st["tokens_in"] += usage.get("tokens_in", 0); st["tokens_out"] += usage.get("tokens_out", 0)
            info["called"] = True
        info.update(seconds=round(time.perf_counter() - t0, 3), tokens_in=usage.get("tokens_in", 0), tokens_out=usage.get("tokens_out", 0))
        with _LOCK:
            _stats(task)["seconds"] += info["seconds"]
        return ans, info
    except Exception as exc:
        with _LOCK:
            br["failures"] += 1
            _stats(task)["errors"] += 1
            if br["failures"] >= BREAKER_FAILURES:
                br["open_until"] = time.time() + BREAKER_COOLDOWN
        info.update(seconds=round(time.perf_counter() - t0, 3), error=f"{type(exc).__name__}: {str(exc)[:200]}")
        return None, info
