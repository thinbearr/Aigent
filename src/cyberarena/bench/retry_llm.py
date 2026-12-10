"""Re-run single-LLM verdicts that failed for infrastructure reasons (rate limits, timeouts), not because of the model's answer.

A failed API call is not a model decision, so counting it as "no alert" would bias the baseline. This re-runs only those cells,
slowly, rewrites the tables, and records how many were retried in run_info.json. Replies the model did give but that had no usable
JSON verdict are NOT retried: those are the model's output and stay counted as "no alert".

    python -m cyberarena.bench.retry_llm results-llm/h2=results-h2/v2/cases results-llm/h=results-h/v1/cases results-llm/main=results/cases
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from ..core import engine, llm, site as sitemod, systems, version
from . import report, runner

INFRA = ("HTTP Error 429", "HTTP Error 5", "timed out", "Connection", "URLError", "Remote end closed")


def retry(out_dir: Path, cases_dir: Path, pause: float = 8.0) -> int:
    rows = json.loads((out_dir / "cases.json").read_text(encoding="utf8"))
    info = json.loads((out_dir / "run_info.json").read_text(encoding="utf8"))
    version.set_engine(info.get("engine", "v2"))
    llm.set_narration(False)
    site = sitemod.load(runner.KAVERI_SITE)
    fixed = 0
    for r in rows:
        for k in ("B", "E"):
            res = r["results"].get(k)
            if not res or "error" not in res or not any(s in res["error"] for s in INFRA):
                continue
            events, tickets = runner.load_case(cases_dir / f"seed-{r['seed']}" / r["family"], site)
            for attempt in range(5):
                time.sleep(pause * (attempt + 1))
                try:
                    r["results"][k] = dict(systems.SYSTEMS[k]["fn"](site, tickets, events, engine.build_alert(events)), retried=True)
                    fixed += 1
                    break
                except Exception as exc:
                    r["results"][k] = dict(error=f"{type(exc).__name__}: {exc}"[:200], incident=False, tool_calls=0, seconds=0.0, tokens=0, llm_calls=0)
                    if not any(s in str(exc) for s in INFRA):
                        break           # the model answered, just not usably: keep that as its answer
            print(f"  {out_dir.name} seed {r['seed']} {r['family']} {k}: {'ok' if 'error' not in r['results'][k] else r['results'][k]['error'][:60]}")
    extra = dict(info.get("extra", {}))
    left = sum(1 for r in rows for k in ("B", "E") if "error" in r["results"].get(k, {}) and any(s in r["results"][k]["error"] for s in INFRA))
    keep = {k: v for k, v in info.items() if k not in ("when", "command", "python", "platform", "packages", "cyberarena", "engine", "seeds", "systems", "llm", "file_sha256")}
    keep.update(llm_infra_retries=fixed, llm_infra_failures_left=left)
    report.write_all(rows, out_dir, info.get("command", "") + " (+ retry_llm)", info["seeds"], info["systems"], keep)
    return fixed


def main(argv=None):
    for spec in argv or sys.argv[1:]:
        out, cases = spec.split("=", 1)
        n = retry(Path(out), Path(cases))
        print(f"{out}: {n} infrastructure failures re-run")


if __name__ == "__main__":
    main()
