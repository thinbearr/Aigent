"""Collect every benchmark run into RESULTS.md and a self-contained results page (results-dashboard/index.html).

Each number is labelled by how clean it is:
  held-out   the scenario set was frozen before this engine version was run on it, and never used to change the engine
  frozen     set 1 under engine v0: frozen before the first run, but the weights were hand-tuned on an earlier related set
  post hoc   the engine was changed after seeing failures on this very set
"""
from __future__ import annotations

import base64
import html
import re
import json
from pathlib import Path

from . import stats

RUNS = [
    # (label, set, engine, path, status)
    ("set 1 (32 families)", "1", "v0", "results", "frozen"),
    ("set 1 (32 families)", "1", "v1", "results-v1/main", "post hoc"),
    ("set 1 (32 families)", "1", "v2", "results-v2/main", "post hoc"),
    ("set H (24 families)", "H", "v0", "results-h/v0", "held-out"),
    ("set H (24 families)", "H", "v1", "results-h/v1", "held-out"),
    ("set H (24 families)", "H", "v2", "results-v2/h", "post hoc"),
    ("set H2 (16 families)", "H2", "v0", "results-h2/v0", "held-out"),
    ("set H2 (16 families)", "H2", "v1", "results-h2/v1", "held-out"),
    ("set H2 (16 families)", "H2", "v2", "results-h2/v2", "held-out"),
    # set HD (detector alerts) was written AFTER the defect behind v2a was diagnosed, to exercise it: not a clean generalisation test
    ("set HD (8 families, detector alerts)", "HD", "v2", "results-hd/v2", "targeted"),
    ("set HD (8 families, detector alerts)", "HD", "v2a", "results-hd/v2a", "targeted"),
]
CLEAN = [("H", "v1", "results-h/v1"), ("H2", "v2", "results-h2/v2")]      # each set paired with the newest engine it was frozen against


def _rows(path: Path):
    p = path / "cases.json"
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else None


def _m(rows, k):
    rs = [r for r in rows if k in r["results"]]
    return stats.metrics((r["attack"], r["results"][k]["incident"]) for r in rs) if rs else None


def _cell(m):
    return "-" if not m else f"{stats.pct(m['accuracy'])} / {stats.pct(m['recall'])} / {stats.pct(m['fpr'])}"


def main_table(root: Path):
    L = ["| Scenario set | Engine | Status | A rule-based | C agents, no Critic | D agents + Critic |", "|---|---|---|---|---|---|"]
    for label, _s, eng, path, status in RUNS:
        rows = _rows(root / path)
        if rows is None:
            continue
        L.append(f"| {label} | {eng} | {status} | {_cell(_m(rows, 'A'))} | {_cell(_m(rows, 'C'))} | {_cell(_m(rows, 'D'))} |")
    return "\n".join(L) + "\n\nEach cell: accuracy / recall / false-alarm rate. 5 seeds per family."


def clean_pooled(root: Path):
    rows = []
    for s, eng, path in CLEAN:
        r = _rows(root / path)
        if r:
            rows += [dict(x, set=s) for x in r]
    if not rows:
        return "", None
    out = {}
    for k in ("A", "C", "D"):
        out[k] = stats.metrics((r["attack"], r["results"][k]["incident"]) for r in rows)
    corr = lambda r, k: r["results"][k]["incident"] == r["attack"]
    pool = {f"{a} vs {b}": stats.mcnemar_exact([corr(r, a) for r in rows], [corr(r, b) for r in rows]) for a, b in (("D", "C"), ("D", "A"), ("C", "A"))}
    fams = {}
    for r in rows:
        fams.setdefault(r["family"], []).append(r)
    fam = {}
    for a, b in (("D", "C"), ("D", "A"), ("C", "A")):
        fa = [sum(corr(r, a) for r in v) * 2 > len(v) for v in fams.values()]
        fb = [sum(corr(r, b) for r in v) * 2 > len(v) for v in fams.values()]
        fam[f"{a} vs {b}"] = stats.mcnemar_exact(fa, fb)
    hp, hf = stats.holm({k: v["p"] for k, v in pool.items()}), stats.holm({k: v["p"] for k, v in fam.items()})
    L = [f"Pooled clean held-out results: set H under v1 + set H2 under v2 = {len(rows)} cases, {len(fams)} families.", "",
         "| System | Accuracy (95% CI) | Recall (95% CI) | False-alarm rate (95% CI) | Precision |", "|---|---|---|---|---|"]
    for k, name in (("A", "A rule-based"), ("C", "C agents, no Critic"), ("D", "D agents + Critic")):
        m = out[k]
        L.append(f"| {name} | {stats.ci_text(m['accuracy'], m['accuracy_ci'])} | {stats.ci_text(m['recall'], m['recall_ci'])} | "
                 f"{stats.ci_text(m['fpr'], m['fpr_ci'])} | {stats.pct(m['precision'])} |")
    L += ["", "| Comparison | pooled: first right only / second right only | p exact McNemar (Holm) | family level: first only / second only | p (Holm) |",
          "|---|---|---|---|---|"]
    for k in pool:
        L.append(f"| {k} | {pool[k]['a_only']} / {pool[k]['b_only']} | {pool[k]['p']:.4f} ({hp[k]:.4f}) | {fam[k]['a_only']} / {fam[k]['b_only']} | {fam[k]['p']:.4f} ({hf[k]:.4f}) |")
    # the Critic's claim is per class: fewer false alarms on benign cases, at some cost on attack cases
    L += ["", "D vs C by class (exact McNemar on paired cases of one class; family level = majority outcome per family):", "",
          "| Class | what it measures | D right only / C right only | p (cases) | families: D only / C only | p (families) |", "|---|---|---|---|---|---|"]
    for cls, label, what in ((False, "benign", "false alarms"), (True, "attack", "missed attacks")):
        rs = [r for r in rows if r["attack"] == cls]
        pc = stats.mcnemar_exact([corr(r, "D") for r in rs], [corr(r, "C") for r in rs])
        fm = {}
        for r in rs:
            fm.setdefault(r["family"], []).append(r)
        fd = [sum(corr(r, "D") for r in v) * 2 > len(v) for v in fm.values()]
        fc = [sum(corr(r, "C") for r in v) * 2 > len(v) for v in fm.values()]
        pf = stats.mcnemar_exact(fd, fc)
        L.append(f"| {label} ({len(rs)} cases, {len(fm)} families) | {what} | {pc['a_only']} / {pc['b_only']} | {pc['p']:.4f} | {pf['a_only']} / {pf['b_only']} | {pf['p']:.4f} |")
    # analyst workload, measured: what happens to the alerts the rule detector raises
    flagged = [r for r in rows if r["results"]["A"]["incident"]]
    if flagged:
        n = len(flagged)
        for k, name in (("C", "agents without Critic"), ("D", "agents with Critic")):
            esc = sum(1 for r in flagged if r["results"][k]["incident"])
            fa = sum(1 for r in flagged if r["results"][k]["incident"] and not r["attack"])
            miss = sum(1 for r in flagged if not r["results"][k]["incident"] and r["attack"])
            out[f"workload_{k}"] = dict(n=n, escalated=esc, false_escalations=fa, missed=miss)
        rule_fa = sum(1 for r in flagged if not r["attack"])
        wc, wd = out["workload_C"], out["workload_D"]
        L += ["", f"Analyst workload (measured on the same clean cases): the rule detector raised {n} alerts, {rule_fa} of them false "
                  f"({100 * rule_fa / n:.0f} %). Per 100 such alerts:", "",
              "| Triage | still sent to a human | of which false alarms | real attacks cleared (missed) |", "|---|---|---|---|",
              f"| rule detector alone | 100 | {100 * rule_fa / n:.0f} | 0 |",
              f"| C agents without Critic | {100 * wc['escalated'] / n:.0f} | {100 * wc['false_escalations'] / n:.0f} | {100 * wc['missed'] / n:.0f} |",
              f"| D agents with Critic | {100 * wd['escalated'] / n:.0f} | {100 * wd['false_escalations'] / n:.0f} | {100 * wd['missed'] / n:.0f} |"]
    return "\n".join(L), out


def llm_table(root: Path):
    L = ["| Scenario set | System | n | Accuracy (95% CI) | Recall | False-alarm rate | tokens / alert | seconds / alert |", "|---|---|---|---|---|---|---|---|"]
    any_rows = False
    info = None
    all_paired = []
    for s, path in (("set 1", "results-llm/main"), ("set H", "results-llm/h"), ("set H2", "results-llm/h2")):
        rows = _rows(root / path)
        if not rows:
            continue
        info = info or json.loads((root / path / "run_info.json").read_text(encoding="utf8"))
        any_rows = True
        paired = [r for r in rows if "B" in r["results"] and "E" in r["results"]]      # every system on exactly the same cases
        all_paired.extend(dict(r, set=s) for r in paired)
        for k in ("A", "B", "E", "C", "D"):
            rs = [r for r in paired if k in r["results"]]
            if not rs:
                continue
            m = stats.metrics((r["attack"], r["results"][k]["incident"]) for r in rs)
            tok = sum(r["results"][k].get("tokens", 0) for r in rs) / len(rs)
            sec = sum(r["results"][k].get("seconds", 0) for r in rs) / len(rs)
            err = sum(1 for r in rs if "error" in r["results"][k])
            L.append(f"| {s} | {k}{' (' + str(err) + ' failed or unparsed, counted as no alert)' if err else ''} | {m['n']} | {stats.ci_text(m['accuracy'], m['accuracy_ci'])} | {stats.pct(m['recall'])} | "
                     f"{stats.pct(m['fpr'])} | {tok:.0f} | {sec:.2f} |")
            if err:
                ok = [r for r in rs if "error" not in r["results"][k]]
                m2 = stats.metrics((r["attack"], r["results"][k]["incident"]) for r in ok)
                L.append(f"| {s} | {k} (the {err} failed calls left out) | {m2['n']} | {stats.ci_text(m2['accuracy'], m2['accuracy_ci'])} | "
                         f"{stats.pct(m2['recall'])} | {stats.pct(m2['fpr'])} | | |")
    if not any_rows:
        return "Not run yet.", None
    corr = lambda r, k: r["results"][k]["incident"] == r["attack"]
    T = ["", "Paired significance on every case where B and E ran (exact McNemar; first system right only / second right only):", "",
         "| Set | Comparison | n | first only / second only | p |", "|---|---|---|---|---|"]
    for s in ("set 1", "set H", "set H2", "all"):
        rs = [r for r in all_paired if s == "all" or r["set"] == s]
        if not rs:
            continue
        for a, b in (("D", "E"), ("D", "B"), ("E", "B"), ("E", "C")):
            t = stats.mcnemar_exact([corr(r, a) for r in rs], [corr(r, b) for r in rs])
            T.append(f"| {s} | {a} vs {b} | {len(rs)} | {t['a_only']} / {t['b_only']} | {t['p']:.4f} |")
    model = (info or {}).get("llm", {})
    head = (f"LLM: {model.get('mode')} / {model.get('model')}, temperature 0, seeds 1-2. Only set H2 completed: runs on sets 1 and H stalled on the provider's free-tier limits and were stopped. Every row is on the same paired cases. "
            "D uses engine v2, which is clean only on set H2 (post hoc on sets 1 and H). A reply without a usable JSON verdict counts as 'no alert'.")
    return head + "\n\n" + "\n".join(L) + "\n" + "\n".join(T), model


def external_table(root: Path) -> str:
    """Every external bundle that has been benchmarked (results-<name>/ written by `bench --bundle`)."""
    L = []
    for d in sorted(root.glob("results-*")):
        ri = d / "run_info.json"
        if not ri.exists():
            continue
        info = json.loads(ri.read_text(encoding="utf8"))
        if not info.get("bundle"):
            continue
        rows = _rows(d)
        meta = info.get("bundle_meta") or {}
        by = Path(info["bundle"]) / "bundle.yaml"
        if not by.is_absolute():
            by = root / by
        if by.exists():                                  # the bundle's own, current description
            import yaml
            meta = yaml.safe_load(by.read_text(encoding="utf8")) or meta
        head = [f"### {meta.get('name', d.name)} (engine {info.get('engine', '?')})", "",
                f"Source: {meta.get('source', '?')}. Licence: {meta.get('licence', '?').rstrip('.')}.", ""]
        tail = ["Limits declared in the bundle:"] + [f"* {x}" for x in meta.get("limits", [])] + [""]
        if meta.get("method"):
            tail += [f"Method: {meta['method']}.", ""]
        if rows is None:                  # cases.json is git-ignored bulk data: reuse the published table rather than crash or drop the result
            t = d / "tables.md"
            main = t.read_text(encoding="utf8").split("## Main table (all cases)", 1)[-1].split("\n## ", 1)[0].strip() if t.exists() else ""
            if main:
                L += head + [f"cases.json is not present on this machine; the table below is copied from {d.name}/tables.md.", "", main, ""] + tail
            continue
        L += head + [
              "| System | episodes | Accuracy (95% CI) | Recall | False-alarm rate |", "|---|---|---|---|---|"]
        for k in ("A", "C", "D"):
            m = _m(rows, k)
            if m:
                L.append(f"| {k} | {m['n']} | {stats.ci_text(m['accuracy'], m['accuracy_ci'])} | {stats.pct(m['recall'])} | {stats.pct(m['fpr'])} |")
        empty_b = sum(1 for r in rows if not r["attack"] and r["events"] == 0)
        empty_a = [r["name"] for r in rows if r["attack"] and r["events"] == 0]
        L += ["", f"Benign windows with no evidence at all: {empty_b} of {sum(1 for r in rows if not r['attack'])}. "
                  f"Attack windows with no evidence: {len(empty_a)} ({', '.join(empty_a) or 'none'}).", ""]
        L += tail
    return "\n".join(L) if L else "None benchmarked yet."


def _section(root: Path, rel: str, drop: int = 2) -> str:
    """Body of a generated report (its first `drop` lines, the title, are skipped), with its headings demoted one level."""
    p = root / rel
    if not p.exists():
        return f"Not generated yet ({rel})."
    lines = p.read_text(encoding="utf8").split("\n")[drop:]
    return "\n".join(("#" + l if l.startswith("## ") else l) for l in lines)


def _site_data(root: Path):
    """Machine-readable copies of the headline results for the website's charts (web-agent/public/data/*.json, and dist/ when built)."""
    out = {}
    cmp = root / "results-merge" / "comparison.md"
    if cmp.exists():
        lines = [l for l in cmp.read_text(encoding="utf8").split("\n") if l.startswith("|")]
        head = [c.strip() for c in lines[0].strip("|").split("|")]
        rows = []
        for l in lines[2:]:
            cells = [c.strip() for c in l.strip("|").split("|")]
            if len(cells) != len(head) or not cells[1].isdigit():
                break
            row = dict(set=cells[0], n=int(cells[1]), cells={})
            for h, c in zip(head[2:], cells[2:]):
                clean = c.startswith("**")
                try:
                    a, r, f = [float(x) for x in c.replace("*", "").split("/")]
                    row["cells"][h] = dict(acc=a, rec=r, fpr=f, clean=clean)
                except ValueError:
                    pass
            rows.append(row)
        out["merge"] = dict(columns=head[2:], rows=rows)
    dual = root / "results-dual" / "results.json"
    if dual.exists():
        d = json.loads(dual.read_text(encoding="utf8"))
        keep = ("n", "attacks", "status")
        out["dual"] = dict(engine=d.get("engine"), seed=d.get("seed"), started=d.get("started"),
                           sets={k: {**{x: v[x] for x in keep}, "table": {s_: {m: t.get(m) for m in ("tp", "fp", "tn", "fn", "accuracy", "precision", "recall", "fpr", "f1", "mcc", "seconds_mean", "tokens", "alert_reduction")} for s_, t in v["table"].items()}} for k, v in d["sets"].items()})
    for name, data in out.items():
        for base in (root / "web-agent" / "public" / "data", root / "web-agent" / "dist" / "data"):
            if base.parent.exists():
                base.mkdir(exist_ok=True)
                (base / f"{name}.json").write_text(json.dumps(data), encoding="utf8")



# ---- plain-language explanations. A line starting with "> " is rendered as an "In plain words" box on the page
# (and stays a readable quote in RESULTS.md). Numbers quoted here come from the frozen runs named in each section.
GLOSSARY = [
    "> **How to read this page.** Every test case is one security alert whose right answer is known: a real attack, or harmless (usually approved maintenance that only looks suspicious).",
    "> **Accuracy** = share of all alerts judged correctly. **Recall** = share of the real attacks that were caught (100% = none missed). **False-alarm rate** = share of the harmless alerts wrongly flagged as attacks (0% = never cried wolf; lower is better). **Precision** = of everything flagged, the share that was a real attack.",
    "> **Systems:** A = a rule-based detector (what a typical monitoring tool does: flag anything unusual). C = our agents without the Critic (Blue gathers evidence, no ticket checks). D = the full system: agents plus the Critic, which checks the change ticket, who acted and whether the value stayed within what was approved. B and E = a single AI model given the same records.",
    "> **Trust labels:** *held-out / clean* = the test set was written and frozen before the engine was scored on it, so the number is fair. *post hoc* = we changed the engine after seeing that set's mistakes, so the number flatters it and must not be quoted as real performance. *targeted / development* = a small set built to test one feature.",
    "> **Intervals:** '95% CI' is the range the true value probably lies in. Small test sets give wide ranges: read the range, not just the headline number. **No live-plant data was used anywhere on this page.**",
]
EX = {
 "main": "> **In plain words:** this is the whole scoreboard. Each row is one test set scored with one version of the Critic; each cell reads accuracy / recall / false alarms. Across a row, the rule-based detector (A) catches nearly every attack but false-alarms on most harmless events; agents without the Critic (C) do better; adding the Critic (D) usually cuts false alarms the most. Down a column, D rises from v0 to v2 on sets 1 and H only because we tuned the Critic after seeing those sets' mistakes (post hoc). The fair rows are the held-out ones, and they include a bad one: on set H2 the Critic scored 69% at v0, below the agents without it (81%). We keep that row on purpose.",
 "pooled": "> **In plain words:** pooling the two clean sets (200 cases), the Critic cuts false alarms from 75% (rule detector) and 37% (no Critic) down to 15%. That is the point of the project. The price is that it misses more real attacks (recall 100% to 90% to 75%). Overall accuracy rises only from 76% to 80%, a gain that is not statistically significant (see the next table).",
 "compare": "> **In plain words:** each row compares two systems case by case and counts the cases where only one of them was right. *p* is the chance of seeing such a split if the two were really equally good; below 0.05 means the difference is real. D vs C is 37 against 30 with p = 0.46: no real difference in overall accuracy. D vs A and C vs A are real wins over the rule detector. The family-level columns repeat the test per scenario type, where there are too few types for anything to reach significance. (Holm is a correction so that running several tests does not produce false positives.)",
 "byclass": "> **In plain words:** this splits D vs C by kind of case. On harmless cases the Critic wins 27 to 5 (p = 0.0001): it clears approved maintenance that the no-Critic agents flag. On attack cases it loses 10 to 25 (p = 0.017): it also clears some real attacks. That is the trade-off in one table: fewer false alarms, more misses.",
 "workload": "> **In plain words:** what an analyst would actually feel. Out of every 100 alerts the rule detector would raise, only 51 still reach a person with the Critic (100 without it), and 9 instead of 43 of those are false. The cost: 14 real attacks per 100 are cleared by mistake, versus 0 with the rule detector. Whether that trade is acceptable depends on the plant; we report both sides.",
 "llm": "> **In plain words:** we also asked a single AI model to do the same job from the same records (B = raw records, E = records plus our evidence checks). Only set H2 finished (32 cases; the larger runs stalled on a free-tier rate limit). E scored 75%, the same as D, and B only 50%. But each AI alert took about 12 seconds and 1,200 tokens (of which 4 calls failed), where the Critic engine needs about 0 seconds and no tokens. So the AI model is not clearly better, and it is far costlier. A newer comparison with a stronger model is in section 8.",
 "llmsig": "> **In plain words:** D vs E is 6 against 6 (p = 1.0): a tie. D vs B is 11 against 3 (p = 0.057): D probably better but borderline. E vs B is 9 against 1 (p = 0.02): handing the AI our evidence checks clearly helped it. E vs C shows no difference. Each row uses only the cases both systems ran.",
 "weights": "> **In plain words:** our evidence weights are hand-set, so a sceptic asks whether it only works because we picked them well. We re-ran 100 times with every weight randomly scaled between 50% and 150% and the decision threshold varied. The last column is how often D still beat C: 100 of 100 draws on set 1, 99 on set H, but only 63 on the hard set H2. The idea survives sloppy weights, but on hard cases it is close to a coin flip.",
 "tickets": "> **In plain words:** real change tickets are messy, so we damaged them on purpose. *drop_values* (tickets lose their approved numbers) costs little. *drop_ticket* and *late* (tickets missing or filed too late) push false alarms up until D is back at about the level of agents without the Critic (78% accuracy vs 77% when every ticket is gone). *wrong_assignee* sits in between. *blanket* tickets (one ticket covering everything) cut recall from 94% to 78% because attackers hide behind them. In short: the Critic is only as good as the paperwork it is given.",
 "forged": "> **In plain words:** an attacker could forge a ticket to make an attack look approved. Without signature checking, attack recall collapses from 94% to 33%. Requiring signed tickets brings it back to 94%, and so does a forged ticket signed with the attacker's own key (the system warns, and the evidence still counts against it). The one hole left is a stolen issuer key: back to 33%. That is a key-management problem the Critic cannot solve.",
 "hai": "> **In plain words:** HAI contains only sensor readings, no logs, people or tickets, so it cannot test the Critic. We used it to see how a simple statistical anomaly detector behaves on real process data: it finds all 5 attack periods, but almost every alarm it raises is false (precision 1 to 2%), partly because the baseline was short. The lesson is that raw anomaly detection buries people in alerts, which is the problem triage is meant to solve. It is not a result about our system.",
 "cybics2": "> **In plain words:** a real recording from an independent testbed, but only 12 windows, so treat it as a hint. The tickets are synthetic (we wrote them). Here the rule detector (A) false-alarms on 20% of harmless windows, and the Critic removes them (0%) but misses attacks (recall 43%): it was fooled by an attack hidden inside an approved maintenance window, and under-weighted lone scan alerts.",
 "cybics3": "> **In plain words:** after we taught Blue to read third-party detector alerts, D scores 100% on these 12 windows. That is post hoc: we fixed the failures we saw here, so it shows the fix works on this recording, not that the system is 100% accurate.",
 "hygrid": "> **In plain words:** real network logs from a public dataset (43 episodes), but it has no change tickets, so the Critic has nothing to check and A, C and D all tie (93% accuracy, 26 of 29 attacks, 0 false alarms). That proves our Zeek log reader works on real data. The 3 misses are low-key scans. Because normal operation in this dataset never writes to the PLC, even the writes it did catch are dataset-specific. It tests the pipeline, not the Critic.",
 "matrix": "> **In plain words:** each cell is the full system (D) on one set with one engine version, as accuracy / recall / false alarms. Bold = a fair test. Engine v2 does well on the sets it was developed on (1, H) and badly on fresh ones (H3 50%, H4 62%, H5 67%). v6 and v7 were built by studying those failures, so their gains on H2 to H4 are post hoc. Only the bold cells are fair: v7 scores 100% on H5 and FZ2. Those two are favourable by construction: H5 was written by the same team as the upgrades, and FZ2 is generated from our own written policy. So 100% there means 'consistent with our rules', not 'catches real-world attacks'. The last two columns repeat the baselines for comparison.",
 "poolmatrix": "> **In plain words:** each engine is pooled over its own clean sets, so the rows use different test sets and are not a like-for-like comparison. v7's 100% over 420 cases is the favourable pair above. Use the per-set table for fair comparisons.",
 "dual": "> **In plain words:** every system answers the same stored cases, and the right answers are read only afterwards. 'LangGraph, AI off' and 'AI helper on' are the same engine run through the LangGraph workflow with the optional AI helper switched off or on. A = rule-based, C = no Critic, 'Agents + Critic' = the engine called directly, 'Single LLM' = one AI model given the same records.",
 "H5": "> **In plain words:** on 24 clean cases the rule detector false-alarms on 83% of harmless events, agents without the Critic on 42%, and the Critic on 0%. Turning the AI helper on or off changes nothing on clean sets (identical answers case for case). A single AI model given the same records caught only 1 of 12 attacks (recall 8%). With 24 cases the ranges are wide.",
 "FZ2": "> **In plain words:** the same story at larger scale: 300 cases (185 attacks). The Critic engine is right on all of them, with both AI modes identical to it. The single AI model is right on 50%, catching only 24% of attacks, while using about 313,000 tokens (roughly 2.2 seconds per alert) against 0 tokens and about a millisecond for the engine. The 150-to-0 split means the AI model was never right where the engine was wrong. Remember FZ2 is generated from our own written policy, so this measures agreement with that policy.",
 "HD": "> **In plain words:** 8 cases built to test whether the engine reads third-party detector alerts. A development set: do not quote it as generalisation. Agents with the Critic get all 8; without the Critic 5 of 8.",
 "MT": "> **In plain words:** 8 cases built to test messy free-text tickets (for example 'about 3 hours'). With the AI helper off, the engine cannot read them and scores 50%; with the helper reading the ticket it scores 100%. A development set of 8: it shows what the helper is for, not how well the system generalises.",
}


def _after_table(text: str, key: str, expl: str) -> str:
    """Append `expl` after the first markdown table whose first line starts with `key`."""
    lines, out, i, done = text.split("\n"), [], 0, False
    while i < len(lines):
        if not done and lines[i].startswith("|") and lines[i].startswith(key):
            while i < len(lines) and lines[i].startswith("|"):
                out.append(lines[i]); i += 1
            out += ["", expl, ""]
            done = True
            continue
        out.append(lines[i]); i += 1
    return "\n".join(out)


def _after_block(text: str, key: str, expl: str) -> str:
    """Append `expl` at the end of the ### block whose heading line contains `key`."""
    parts = re.split(r"(?m)^(?=### )", text)
    for j, b in enumerate(parts):
        if b.startswith("### ") and key in b.split("\n", 1)[0]:
            parts[j] = b.rstrip("\n") + "\n\n" + expl + "\n\n"
            break
    return "".join(parts)


def _fix_mcnemar(text: str) -> str:
    def one(m):
        a, b, pv = int(m.group(1)), int(m.group(2)), float(m.group(3))
        return f"{a} vs {b} (p = {pv:.3g})"
    text = re.sub(r"\{'a_only': (\d+), 'b_only': (\d+), 'p': ([0-9.e+-]+)\}", one, text)
    text = text.replace("G-off", "LangGraph AI off").replace("G-hyb", "LangGraph AI on")
    return text.replace("Exact McNemar (discordant pairs, two-sided p):",
                        "Case-by-case tests (cases where only the first / only the second system was right; exact McNemar p):")


def write(root: Path):
    root = Path(root)
    _site_data(root)
    main = main_table(root)
    clean, _ = clean_pooled(root)
    llm, _ = llm_table(root)
    rob = (root / "results-robustness" / "robustness.md")
    hai = (root / "results" / "hai.md")
    main = _after_table(main, "| Scenario set", EX["main"])
    clean = _after_table(clean, "| System |", EX["pooled"])
    clean = _after_table(clean, "| Comparison |", EX["compare"])
    clean = _after_table(clean, "| Class |", EX["byclass"])
    clean = _after_table(clean, "| Triage |", EX["workload"])
    llm = _after_table(llm, "| Scenario set | System", EX["llm"])
    llm = _after_table(llm, "| Set | Comparison", EX["llmsig"])
    robt = (rob.read_text(encoding="utf8").split("\n", 2)[2] if rob.exists() else "Not run yet.")
    robt = re.sub(r"(?m)^## \d+\. ", "### ", robt)
    robt = _after_block(robt, "Weight sensitivity", EX["weights"])
    robt = _after_block(robt, "Ticket quality", EX["tickets"])
    robt = _after_block(robt, "Forged tickets", EX["forged"])
    hait = (hai.read_text(encoding="utf8").split("\n", 2)[2] if hai.exists() else "Not run.")
    hait = _after_table(hait, "| threshold", EX["hai"])
    ext = external_table(root)
    ext = _after_block(ext, "CybICS virtual testbed run 2026-12-10 (engine v2)", EX["cybics2"])
    ext = _after_block(ext, "CybICS virtual testbed run 2026-12-10 (engine v3)", EX["cybics3"])
    for eng in ("v2", "v3"):
        ext = _after_block(ext, f"HyGrid-ICS (public dataset, Zeek modbus.log + conn.log) (engine {eng})", EX["hygrid"])
    mg = _section(root, "results-merge/comparison.md")
    mg = _after_table(mg, "| set | n |", EX["matrix"])
    mg = _after_table(mg, "| engine | clean sets", EX["poolmatrix"])
    dl = _fix_mcnemar(_section(root, "results-dual/report.md"))
    for k in ("H5", "FZ2", "HD", "MT"):
        dl = _after_block(dl, f"Set {k}:", EX[k])
    md = ["# CyberArena: all results", "",
          "Generated by `cyberarena summary` from the run folders. Simulated range only; no live-plant data.", "", *GLOSSARY, "",
          "## 1. Every scenario set and engine version", "", main, "", "Status: **held-out** = clean test; **frozen** = set 1 under v0 (pre-registered, weights tuned on an earlier related set); "
          "**post hoc** = the engine was changed after seeing this set's failures. Only held-out numbers support claims of generalisation.", "",
          "## 2. Clean held-out results (the numbers to lead with)", "", clean, "",
          "## 3. Single-LLM baselines (B, E) next to A, C, D", "", llm, "",
          "## 4. Robustness", "", robt, "",
          "## 5. Public data: HAI (process anomaly only, does not test the Critic)", "", hait, "",
          "## 6. External sources through benchmark bundles (independent data)", "",
          "HyGrid-ICS has no tickets (Critic not exercised). The CybICS run adds SYNTHETIC tickets for its maintenance windows, so the "
          "Critic is exercised there: it correctly clears the authorised maintenance change that A and C false-alarm on (M01), and it is "
          "fooled by the attack hidden inside a ticketed window (T01) — the honest ticket-abuse failure. n is tiny (12 windows).", "",
          ext, "",
          "## 7. After merging the critic-v6 branch: every engine on every set", "", mg, "",
          "## 8. Dual mode (LangGraph, AI helper off and on) against real-world style baselines", "", EX["dual"], "", dl, ""]
    (root / "RESULTS.md").write_text("\n".join(md), encoding="utf8")
    _dashboard(root, "\n".join(md))
    return root / "RESULTS.md"


def _inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def _md_to_html(md: str) -> str:
    out, table, quote, bullets = [], [], [], []

    def flush():
        if table:
            rows = [r.strip().strip("|").split("|") for r in table if not set(r.replace("|", "").strip()) <= set("-: ")]
            h = "".join(f"<th>{_inline(c.strip())}</th>" for c in rows[0])
            bd = "".join("<tr>" + "".join(f"<td>{_inline(c.strip())}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f"<div class='tw'><table><thead><tr>{h}</tr></thead><tbody>{bd}</tbody></table></div>")
            table.clear()
        if quote:
            out.append("<div class='plain'>" + "".join(f"<p>{_inline(q)}</p>" for q in quote) + "</div>")
            quote.clear()
        if bullets:
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in bullets) + "</ul>")
            bullets.clear()
    for line in md.splitlines():
        if line.startswith("|"):
            if quote or bullets:
                flush()
            table.append(line)
            continue
        if line.startswith("> "):
            if table or bullets:
                flush()
            quote.append(line[2:])
            continue
        if line.startswith("* "):
            if table or quote:
                flush()
            bullets.append(line[2:])
            continue
        flush()
        if line.startswith("# "):
            out.append(f"<h1>{_inline(line[2:])}</h1>")
        elif line.startswith("### "):
            out.append(f"<h3>{_inline(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{_inline(line[3:])}</h2>")
        elif line.strip():
            out.append(f"<p>{_inline(line)}</p>")
    flush()
    return "\n".join(out)


def _dashboard(root: Path, md: str):
    figs = []
    for label, p in (("Set 1: metrics with 95% CIs (v0)", "results/fig_metrics.png"), ("Held-out set H (v1)", "results-h/v1/fig_metrics.png"),
                     ("Held-out set H2 (v2)", "results-h2/v2/fig_metrics.png"), ("Per-family outcomes, set H2", "results-h2/v2/fig_family_heatmap.png"),
                     ("Weight sensitivity", "results-robustness/fig_weight_sensitivity.png"), ("Ticket quality", "results-robustness/fig_ticket_quality.png")):
        f = root / p
        if f.exists():
            figs.append(f"<figure><img alt='{html.escape(label)}' src='data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}'><figcaption>{html.escape(label)}</figcaption></figure>")
    tf = root / "design" / "tokens.css"
    tokens = tf.read_text(encoding="utf8") if tf.exists() else ""
    page = f"""<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CyberArena · All results</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=Barlow:wght@400;500;600;700&family=Barlow+Condensed:wght@500;600;700&family=Fira+Code:wght@400;500&display=swap">
<style>
{tokens}
*{{box-sizing:border-box}}
body{{margin:0;background:rgb(var(--bg));color:rgb(var(--ink));font:16px/1.6 var(--font-body),ui-sans-serif,system-ui,sans-serif;-webkit-font-smoothing:antialiased}}
body::before{{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:radial-gradient(60% 50% at 80% -10%,rgb(var(--brand)/.14),transparent 70%)}}
main{{max-width:1120px;margin:0 auto;padding:28px 20px 72px}}
h1,h2,h3{{font-family:var(--font-display),system-ui,sans-serif;text-transform:uppercase;font-weight:400;letter-spacing:.01em}} h1{{font-size:34px;letter-spacing:-.025em;margin:6px 0 4px;line-height:1.1}} h2{{font-size:22px;margin:44px 0 10px;border-bottom:1px solid rgb(var(--line));padding-bottom:8px;letter-spacing:-.01em}}
h3{{font-size:16px;margin:24px 0 6px}}
p{{color:rgb(var(--sub));margin:6px 0}} strong,b{{color:rgb(var(--ink))}}
.tw{{overflow-x:auto;margin:12px 0;border:2px solid rgb(var(--ink));border-radius:16px;background:rgb(var(--surface))}}
table{{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid rgb(var(--line));vertical-align:top}} th{{white-space:normal}} td:first-child{{min-width:7em}} tr:last-child td{{border-bottom:0}}
th{{color:rgb(var(--faint));font-weight:600;font-size:11px;letter-spacing:.1em;text-transform:uppercase;background:rgb(var(--surface2)/.6)}}
tbody tr:hover td{{background:rgb(var(--surface2)/.5)}}
.plain{{border-left:4px solid rgb(var(--brand));background:rgb(var(--surface));border-radius:0 14px 14px 0;padding:12px 18px;margin:14px 0 26px;box-shadow:0 1px 0 rgb(var(--line))}}
.plain p{{color:rgb(var(--ink));margin:6px 0;font-size:15px;line-height:1.6}}
code{{font:12.5px "Fira Code",ui-monospace,monospace;background:rgb(var(--surface2)/.7);padding:1px 5px;border-radius:5px}} ul{{color:rgb(var(--sub));padding-left:20px;margin:8px 0}} li{{margin:3px 0}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:12px}}
figure{{margin:0;border:1px solid rgb(var(--line));border-radius:18px;padding:12px;background:#fff}} figure img{{width:100%;height:auto}}
figcaption{{font-size:12.5px;color:#4a5260;margin-top:6px}}
.note{{border-left:3px solid rgb(var(--brand));padding:10px 14px;margin:14px 0;color:rgb(var(--ink));background:rgb(var(--surface)/.7);border-radius:0 14px 14px 0}}
.tech{{font:12px/1.5 "Fira Code",ui-monospace,monospace;color:rgb(var(--faint));border-left:2px solid rgb(var(--brand)/.6);padding-left:10px;margin:8px 0}}
.embed .note.top,.embed h1:first-of-type{{display:none}} .embed main{{padding-top:8px}}
:focus-visible{{outline:2px solid rgb(var(--brand));outline-offset:2px}}
</style><script>document.documentElement.dataset.product="arena";try{{document.documentElement.dataset.theme=localStorage.getItem("ca-theme")||"light"}}catch(e){{document.documentElement.dataset.theme="light"}}
addEventListener("storage",e=>{{if(e.key==="ca-theme")document.documentElement.dataset.theme=e.newValue||"light"}});
if(location.search.includes("embed=1"))document.documentElement.classList.add("embed");</script></head><body><main>
<div class="note top">Simulated range plus one public dataset. No live-plant validation. <b>Held-out</b> = clean test; <b>post hoc</b> = engine changed after seeing that set.</div>
<p class="tech"><b style="color:rgb(var(--brand))">Technically:</b> generated by <code>cyberarena summary</code> from the run folders and rebuilt on every <code>demo up</code>. Each cell is accuracy / recall / false-alarm rate unless stated.</p>
{_md_to_html(md)}
<h2>Figures</h2><div class="figs">{''.join(figs)}</div>
</main></body></html>"""
    d = root / "results-dashboard"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf8")
    for site_dir in (root / "web-agent" / "public" / "results", root / "web-agent" / "dist" / "results"):      # the copies the website serves
        if site_dir.parent.exists():
            site_dir.mkdir(exist_ok=True)
            (site_dir / "index.html").write_text(page, encoding="utf8")
