"""Benchmark bundles: the one format every external source is converted into.

A bundle is a folder:

    bundle.yaml       name, source, licence, provenance, and which parts are synthetic (required)
    site.yaml         the site config for that plant / testbed (assets, zones, roles, accounts, limits)
    events.jsonl      canonical records, one per line (same fields as the CSV/JSON adapter: ts, host, event_type, ...)
    tickets.csv       optional change tickets (if absent, the Critic has no tickets to check)
    episodes.json     ground truth: [{"id", "start", "end", "label": "attack"|"benign", "name", "techniques": [...], "notes"}]

Each episode becomes one benchmark case: the events whose timestamps fall inside [start, end]. A connector's only job is to
produce this folder; the engine and the benchmark never change per source. `cyberarena bench --bundle <folder>` runs every
system on it with the same statistics as the range.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from . import adapters
from .core import engine, site as sitemod
from .core.schema import parse_ts
from .core.tickets import TicketStore

REQUIRED = ("bundle.yaml", "site.yaml", "events.jsonl", "episodes.json")


def validate(path: str | Path) -> list[str]:
    p = Path(path)
    problems = [f"missing {f}" for f in REQUIRED if not (p / f).exists()]
    if problems:
        return problems
    meta = yaml.safe_load((p / "bundle.yaml").read_text(encoding="utf8")) or {}
    for k in ("name", "source", "licence"):
        if not meta.get(k):
            problems.append(f"bundle.yaml needs '{k}'")
    eps = json.loads((p / "episodes.json").read_text(encoding="utf8"))
    ids = set()
    for i, e in enumerate(eps):
        for k in ("id", "start", "end", "label"):
            if k not in e:
                problems.append(f"episode {i} needs '{k}'")
        if e.get("label") not in ("attack", "benign"):
            problems.append(f"episode {e.get('id', i)}: label must be attack or benign")
        if e.get("id") in ids:
            problems.append(f"duplicate episode id {e.get('id')}")
        ids.add(e.get("id"))
        try:
            if parse_ts(e["start"]) > parse_ts(e["end"]):
                problems.append(f"episode {e['id']}: start is after end")
        except Exception:
            problems.append(f"episode {e.get('id', i)}: unreadable start/end")
    try:
        sitemod.load(p / "site.yaml")
    except Exception as exc:
        problems.append(f"site.yaml: {exc}")
    return problems


def load(path: str | Path):
    p = Path(path)
    meta = yaml.safe_load((p / "bundle.yaml").read_text(encoding="utf8"))
    site = sitemod.load(p / "site.yaml")
    raws = adapters.load_events(p / "events.jsonl")
    tickets = adapters.load_tickets(p / "tickets.csv") if (p / "tickets.csv").exists() else TicketStore()
    episodes = json.loads((p / "episodes.json").read_text(encoding="utf8"))
    return meta, site, raws, tickets, episodes


def cases(path: str | Path):
    """Yield one benchmark case per episode: (episode, normalised events, tickets, site)."""
    meta, site, raws, tickets, episodes = load(path)
    for ep in episodes:
        t0, t1 = parse_ts(ep["start"]), parse_ts(ep["end"])
        window = [r for r in raws if t0 <= r.ts <= t1]
        yield ep, engine.normalise(site, window), tickets, site, meta
