"""Is the 'a person should look at this' flag useful? Offline, from stored v7 results (no LLM, nothing about any verdict changes).

For each set: how often a case is flagged, how many of the engine's errors are flagged (capture), and what share of flagged cases are errors (precision).
A flag helps an analyst if it concentrates errors (capture high at a low flag rate); it cannot hurt accuracy, because it never changes a verdict.
"""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from cyberarena.hybrid import review
from cyberarena.hybrid.config import HybridConfig

SETS = {"1": "results/cases", "H": "results-h/v1/cases", "H2": "results-h2/v2/cases", "H3": "results-h3/cases", "H4": "results-h4/cases", "H5": "results-h5/cases", "FZ2": "results-fz2/cases", "HD": "results-hd/cases", "MT": "results-mt/cases"}
DEV = {"1", "H", "H2", "H3", "H4"}          # development sets for v7: post hoc
cfg = HybridConfig()
L = ["# Review flag: usefulness of the BANNER (scripts/review_eval.py; stored v7 results, offline)", "", "Banner reasons: the engine cannot check the ticket, or the only evidence is one detector alert. Confidence in the middle is a quiet note only (measured over 1,020 cases: 276 flagged, 11 errors = 4.0 %, the base error rate; the ticket reason: 45 flagged, 20 errors = 44 %).", "", "Flag reasons come from the engine's own evidence and confidence; the flag never changes a verdict. * = development set for v7 (post hoc).", "",
     "| set | cases | engine errors | flagged | flag rate | errors flagged (capture) | flagged that are errors (precision) |", "|---|---|---|---|---|---|---|"]
tot = dict(n=0, err=0, flag=0, cap=0)
for s, d in SETS.items():
    p = ROOT / "results-merge" / s / "v7" / "cases.json"
    if not p.exists():
        continue
    rows = json.loads(p.read_text(encoding="utf8"))
    n = err = flag = cap = 0
    for r in rows:
        D = r["results"]["D"]
        case = ROOT / d / f"seed-{r['seed']}" / r["family"]
        has_text = False
        if (case / "tickets.csv").exists():
            has_text = any((x.get("description") or "").strip() and x.get("status", "approved") in ("approved", "in_progress", "closed") for x in csv.DictReader((case / "tickets.csv").open(encoding="utf8")))
        f = review.flag([dict(code=e["code"], weight=e["weight"], source="x") for e in D.get("evidence", [])], D["confidence"], cfg, ticket_has_text=has_text)["advised"]      # banner reasons only
        wrong = D["incident"] != r["attack"]
        n += 1; err += wrong; flag += f; cap += f and wrong
    tot["n"] += n if s not in DEV else 0; tot["err"] += err if s not in DEV else 0; tot["flag"] += flag if s not in DEV else 0; tot["cap"] += cap if s not in DEV else 0
    L.append(f"| {s}{'*' if s in DEV else ''} | {n} | {err} | {flag} | {100 * flag / n:.0f}% | {cap}/{err} | {cap}/{flag} |")
L.append(f"| **non-development sets pooled** | {tot['n']} | {tot['err']} | {tot['flag']} | {100 * tot['flag'] / max(1, tot['n']):.0f}% | {tot['cap']}/{tot['err']} | {tot['cap']}/{max(1, tot['flag'])} |")
(ROOT / "results-assist" / "review_flag.md").write_text("\n".join(L), encoding="utf8")
print("\n".join(L))
