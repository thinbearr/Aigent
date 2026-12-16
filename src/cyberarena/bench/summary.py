"""Collect every benchmark run into RESULTS.md and a self-contained results page (results-dashboard/index.html).

Each number is labelled by how clean it is:
  held-out   the scenario set was frozen before this engine version was run on it, and never used to change the engine
  frozen     set 1 under engine v0: frozen before the first run, but the weights were hand-tuned on an earlier related set
  post hoc   the engine was changed after seeing failures on this very set
"""
from __future__ import annotations

import base64
import html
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


def write(root: Path):
    root = Path(root)
    _site_data(root)
    main = main_table(root)
    clean, _ = clean_pooled(root)
    llm, _ = llm_table(root)
    rob = (root / "results-robustness" / "robustness.md")
    hai = (root / "results" / "hai.md")
    md = ["# CyberArena: all results", "",
          "Generated by `cyberarena summary` from the run folders. Simulated range only; no live-plant data.", "",
          "## 1. Every scenario set and engine version", "", main, "", "Status: **held-out** = clean test; **frozen** = set 1 under v0 (pre-registered, weights tuned on an earlier related set); "
          "**post hoc** = the engine was changed after seeing this set's failures. Only held-out numbers support claims of generalisation.", "",
          "## 2. Clean held-out results (the numbers to lead with)", "", clean, "",
          "## 3. Single-LLM baselines (B, E) next to A, C, D", "", llm, "",
          "## 4. Robustness", "", (rob.read_text(encoding="utf8").split("\n", 2)[2] if rob.exists() else "Not run yet."), "",
          "## 5. Public data: HAI (process anomaly only, does not test the Critic)", "", (hai.read_text(encoding="utf8").split("\n", 2)[2] if hai.exists() else "Not run."), "",
          "## 6. External sources through benchmark bundles (independent data)", "",
          "HyGrid-ICS has no tickets (Critic not exercised). The CybICS run adds SYNTHETIC tickets for its maintenance windows, so the "
          "Critic is exercised there: it correctly clears the authorised maintenance change that A and C false-alarm on (M01), and it is "
          "fooled by the attack hidden inside a ticketed window (T01) — the honest ticket-abuse failure. n is tiny (12 windows).", "",
          external_table(root), "",
          "## 7. After merging the critic-v6 branch: every engine on every set", "", _section(root, "results-merge/comparison.md"), "",
          "## 8. Dual mode (LangGraph, AI helper off and on) against real-world style baselines", "", _section(root, "results-dual/report.md"), ""]
    (root / "RESULTS.md").write_text("\n".join(md), encoding="utf8")
    _dashboard(root, "\n".join(md))
    return root / "RESULTS.md"


def _md_to_html(md: str) -> str:
    out, table = [], []

    def flush():
        if table:
            rows = [r.strip().strip("|").split("|") for r in table if not set(r.replace("|", "").strip()) <= set("-: ")]
            h = "".join(f"<th>{html.escape(c.strip())}</th>" for c in rows[0])
            b = "".join("<tr>" + "".join(f"<td>{html.escape(c.strip())}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f"<div class='tw'><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>")
            table.clear()
    for line in md.splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        flush()
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("### "):
            out.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.strip():
            t = html.escape(line).replace("**", "")
            out.append(f"<p>{t}</p>")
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
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid rgb(var(--line));white-space:nowrap}} tr:last-child td{{border-bottom:0}}
th{{color:rgb(var(--faint));font-weight:600;font-size:11px;letter-spacing:.1em;text-transform:uppercase;background:rgb(var(--surface2)/.6)}}
tbody tr:hover td{{background:rgb(var(--surface2)/.5)}}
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
