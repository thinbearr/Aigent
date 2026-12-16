"""Score engine versions on every benchmark set with identical commands, then write results-merge/comparison.md.

    python scripts/merge_matrix.py                      # run everything (about a minute) and write the report
    python scripts/merge_matrix.py --report-only        # rebuild the report from stored results

Systems A (rules), C (agents, no Critic) and D (agents + Critic) are scored on stored cases; nothing is regenerated, so numbers are comparable
with the recorded results-* folders. Status of each cell (clean vs development set) is written into the report: do not quote a development cell.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "results-merge"
ENGINES = ["v2", "v2a", "v6", "v7"]
S5 = "1 2 3 4 5"
SETS = {                                        # name: (cases dir, --set value, seeds, what it is)
    "1": ("results/cases", "main", S5, "set 1: the original development set (32 families)"),
    "H": ("results-h/v1/cases", "h", S5, "set H (24 families), v1/v2's development set"),
    "H2": ("results-h2/v2/cases", "h2", S5, "set H2 (16), clean for v2; v3's development set"),
    "H3": ("results-h3/cases", "h3", S5, "set H3 (critic-v6 branch), v4/v5's development set"),
    "H4": ("results-h4/cases", "h4", S5, "set H4 (critic-v6 branch), v5's development set"),
    "H5": ("results-h5/cases", "h5", S5, "set H5 (critic-v6 branch), the clean test of v5"),
    "FZ1": ("results-fz1/cases", "fz1", "1", "fuzz set FZ1 (300 policy-generated cases), v6's development set"),
    "FZ2": ("results-fz2/cases", "fz2", "1", "fuzz set FZ2 (300 policy-generated cases), the clean test of v6"),
    "HD": ("results-hd/cases", "hd", S5, "set HD (detector alerts, our branch), written to exercise the alert fix"),
}
# CLEAN[engine] = sets that engine was NOT developed on (frozen before it, or written by someone who did not tune it). Everything else is post hoc.
CLEAN = {
    "v2": {"H2", "H3", "H4", "H5", "FZ1", "FZ2", "HD"},
    "v2a": {"H2", "H3", "H4", "H5", "FZ1", "FZ2"},
    "v6": {"H5", "FZ2", "HD"},
    "v7": {"H5", "FZ2"},
}


def run_one(job):
    s, e = job
    cases, sv, seeds, _ = SETS[s]
    out = OUT / s / e
    cmd = [sys.executable, "-m", "cyberarena.cli", "bench", "--out", str(out), "--cases", str(ROOT / cases), "--set", sv, "--engine", e,
           "--seeds", *seeds.split(), "--systems", "A", "C", "D"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return s, e, r.returncode, (r.stderr or r.stdout)[-300:]


def metrics(rows, sk):
    from cyberarena.bench import stats
    rs = [r for r in rows if sk in r["results"]]
    return stats.metrics((r["attack"], r["results"][sk]["incident"]) for r in rs)


def report():
    from cyberarena.bench import stats
    pc = lambda x: "-" if x is None else f"{100 * x:.0f}"
    L = ["# Engine comparison after merging critic-v6 (written by scripts/merge_matrix.py)", "",
         "Cells are D (agents + Critic): accuracy / recall / false alarms, %. **Bold = clean for that engine** (the set was not used to develop it); plain = development set, post hoc, do not quote.",
         "v2 = the published baseline; v2a = v2 + detector-alert reading (hybrid/UI branch); v6 = the critic-v6 branch's best Critic; v7 = v6 + detector-alert reading.", "",
         "| set | n | " + " | ".join(ENGINES) + " | C (no Critic) v7 | A (rules) |", "|---|---|" + "---|" * (len(ENGINES) + 2)]
    pooled = {e: [] for e in ENGINES}
    for s in SETS:
        cells, n = [], ""
        rows7 = None
        for e in ENGINES:
            p = OUT / s / e / "cases.json"
            if not p.exists():
                cells.append("n/a"); continue
            rows = json.loads(p.read_text(encoding="utf8"))
            m = metrics(rows, "D"); n = m["n"]
            txt = f"{pc(m['accuracy'])} / {pc(m['recall'])} / {pc(m['fpr'])}"
            cells.append(f"**{txt}**" if s in CLEAN[e] else txt)
            if s in CLEAN[e]:
                pooled[e] += [(r["attack"], r["results"]["D"]["incident"]) for r in rows]
            if e == "v7":
                rows7 = rows
        if rows7:
            mc, ma = metrics(rows7, "C"), metrics(rows7, "A")
            extra = [f"{pc(mc['accuracy'])} / {pc(mc['recall'])} / {pc(mc['fpr'])}", f"{pc(ma['accuracy'])} / {pc(ma['recall'])} / {pc(ma['fpr'])}"]
        else:
            extra = ["n/a", "n/a"]
        L.append(f"| {s} | {n} | " + " | ".join(cells) + " | " + " | ".join(extra) + " |")
    L += ["", "## Pooled over each engine's own clean sets", "", "| engine | clean sets | cases | accuracy (95% CI) | recall | false alarms |", "|---|---|---|---|---|---|"]
    for e in ENGINES:
        m = stats.metrics(pooled[e]) if pooled[e] else None
        if m:
            L.append(f"| {e} | {', '.join(sorted(CLEAN[e]))} | {m['n']} | {stats.ci_text(m['accuracy'], m['accuracy_ci'])} | {pc(m['recall'])}% | {pc(m['fpr'])}% |")
    L += ["", "Pooled rows use DIFFERENT sets per engine (each engine's own clean sets), so they are not a like-for-like comparison. Use the per-set table for that."]
    (OUT / "comparison.md").write_text("\n".join(L), encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if not a.report_only:
        jobs = [(s, e) for s in SETS for e in ENGINES]
        with ThreadPoolExecutor(6) as ex:
            for s, e, rc, tail in ex.map(run_one, jobs):
                if rc:
                    print(f"FAILED {s} {e}: {tail}")
    report()
