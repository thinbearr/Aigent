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
    return "\n".join(L), out


def llm_table(root: Path):
    L = ["| Scenario set | System | n | Accuracy (95% CI) | Recall | False-alarm rate | tokens / alert | seconds / alert |", "|---|---|---|---|---|---|---|---|"]
    any_rows = False
    info = None
    for s, path in (("set 1", "results-llm/main"), ("set H", "results-llm/h"), ("set H2", "results-llm/h2")):
        rows = _rows(root / path)
        if not rows:
            continue
        info = info or json.loads((root / path / "run_info.json").read_text(encoding="utf8"))
        any_rows = True
        for k in ("A", "B", "E", "C", "D"):
            rs = [r for r in rows if k in r["results"]]
            if not rs:
                continue
            m = stats.metrics((r["attack"], r["results"][k]["incident"]) for r in rs)
            tok = sum(r["results"][k].get("tokens", 0) for r in rs) / len(rs)
            sec = sum(r["results"][k].get("seconds", 0) for r in rs) / len(rs)
            err = sum(1 for r in rs if "error" in r["results"][k])
            L.append(f"| {s} | {k}{' (' + str(err) + ' unparsed)' if err else ''} | {m['n']} | {stats.ci_text(m['accuracy'], m['accuracy_ci'])} | {stats.pct(m['recall'])} | "
                     f"{stats.pct(m['fpr'])} | {tok:.0f} | {sec:.2f} |")
    if not any_rows:
        return "Not run yet.", None
    model = (info or {}).get("llm", {})
    return f"LLM: {model.get('mode')} / {model.get('model')}. D uses engine v2 (clean only on set H2).\n\n" + "\n".join(L), model


def write(root: Path):
    root = Path(root)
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
          "## 5. Public data: HAI (process anomaly only, does not test the Critic)", "", (hai.read_text(encoding="utf8").split("\n", 2)[2] if hai.exists() else "Not run."), ""]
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
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CyberArena Results</title>
<style>
:root{{--bg:#fbfaf7;--fg:#1f2328;--mut:#5c6370;--line:#e4e1da;--acc:#1f7a5c}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#16181b;--fg:#e8e6e1;--mut:#a3a8b0;--line:#2c3036;--acc:#4fc79c}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:28px;margin:8px 0 4px}} h2{{font-size:19px;margin:36px 0 8px;border-bottom:1px solid var(--line);padding-bottom:6px}}
p{{color:var(--mut);margin:6px 0}} .tw{{overflow-x:auto;margin:10px 0}}
table{{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);white-space:nowrap}} th{{color:var(--mut);font-weight:600}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:12px}}
figure{{margin:0;border:1px solid var(--line);border-radius:8px;padding:10px;background:#fff}} figure img{{width:100%;height:auto}}
figcaption{{font-size:12.5px;color:#5c6370;margin-top:6px}}
.note{{border-left:3px solid var(--acc);padding:8px 12px;margin:14px 0;color:var(--fg)}}
</style></head><body><main>
<div class="note">Simulated range plus one public dataset. No live-plant validation. Held-out = clean test; post hoc = engine changed after seeing that set.</div>
{_md_to_html(md)}
<h2>Figures</h2><div class="figs">{''.join(figs)}</div>
</main></body></html>"""
    d = root / "results-dashboard"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf8")
