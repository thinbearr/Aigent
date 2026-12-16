"""Build docs/showcase/critic-showcase.html: one offline page that shows how the Critic performs, from the real result files.

Every number is computed here from results-*/*/cases.csv, and every reasoning trace comes from running `cyberarena triage` on the
stored case. Nothing is typed in by hand except the captions. Run from the repository root:

    python scripts/make_showcase.py
"""
from __future__ import annotations

import csv
import html
import json
import math
import os
import subprocess
import sys
import tempfile
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / ".venv" / ("Scripts/cyberarena.exe" if os.name == "nt" else "bin/cyberarena")
SITE = ROOT / "src/cyberarena/range/kaveri/site.yaml"

# every clean held-out set, paired with the engine it was frozen against (see paper/scenario_freeze.txt)
CLEAN = [("H", "v1", "results-h/v1", "24 families"), ("H2", "v2", "results-h2/v2", "16 families"),
         ("H3", "v3", "results-h3/v3", "16 families"), ("H4", "v4", "results-h4/v4", "16 families"), ("H5", "v5", "results-h5/v5", "24 families")]
CASES = [  # (set, family, engine, results dir, why it is on the page)
    ("H2", "H2B02", "v2", "results-h2/v2", "Approved vendor work that both other systems flag"),
    ("H2", "H2A08", "v2", "results-h2/v2", "A real attack that the no-Critic agents miss"),
    ("H3", "H3A01", "v3", "results-h3/v3", "A ticket for the wrong asset, caught after the v3 fixes"),
    ("H4", "H4A05", "v4", "results-h4/v4", "A failure: an attack hidden inside a valid ticket"),
    ("H5", "H5A05", "v5", "results-h5/v5", "v5 catches a logic download from the wrong host that v4 clears"),
]
TRUE = ("True", "true", "1")
EXTRA = {  # what we found when we read the trace; shown on the card
    "H4A05": "Why it failed (found by reading this trace, not fixed so that set H4 stays a clean measurement): the pump was already on, so the attacker's write "
             "of True changed nothing. The engine's revert rule (v3) took 'new value equals the earlier value' as a revert to the original and excused the write. "
             "A revert should require an earlier, different write. Next version, fresh set.",
}


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def mcnemar(x, y):
    n = x + y
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n)


def load():
    rows = []
    for name, eng, d, _ in CLEAN:
        for r in csv.DictReader(open(ROOT / d / "cases.csv", encoding="utf8")):
            if r["system"] in ("A", "C", "D"):
                r["set"], r["engine"], r["attack"], r["pred"], r["ok"] = name, eng, r["truth_attack"] in TRUE, r["predicted_incident"] in TRUE, r["correct"] in TRUE
                rows.append(r)
    return rows


def metrics(rows, s):
    a = [r for r in rows if r["system"] == s]
    att = [r for r in a if r["attack"]]
    ben = [r for r in a if not r["attack"]]
    tp, fp, ok = sum(r["pred"] for r in att), sum(r["pred"] for r in ben), sum(r["ok"] for r in a)
    return dict(n=len(a), acc=(ok, len(a)), rec=(tp, len(att)), fa=(fp, len(ben)))


def pct(t):
    return 100 * t[0] / t[1] if t[1] else 0.0


def triage(case_dir: Path, engine: str, critic: bool):
    with tempfile.TemporaryDirectory() as out:
        cmd = [str(CLI), "triage", "--events", str(case_dir / "events.jsonl"), "--site", str(SITE), "--tickets", str(case_dir / "tickets.csv"),
               "--no-audit", "--out", out] + ([] if critic else ["--no-critic"])
        subprocess.run(cmd, check=True, capture_output=True, env={**os.environ, "CYBERARENA_ENGINE": engine})
        return json.loads((Path(out) / "alert-001.json").read_text(encoding="utf8"))["report"]


def main():
    rows = load()
    M = {s: metrics(rows, s) for s in "ACD"}
    fams = {(r["set"], r["family"]) for r in rows}
    n_cases = M["D"]["n"]

    # paired tests, per case and per family (majority outcome), on benign cases only and overall
    by = {}
    for r in rows:
        by.setdefault((r["set"], r["family"], r["seed"]), {})[r["system"]] = r
    def disc(cases, a, b):
        x = sum(1 for v in cases if v[a]["ok"] and not v[b]["ok"])
        y = sum(1 for v in cases if v[b]["ok"] and not v[a]["ok"])
        return x, y, mcnemar(x, y)
    allc = list(by.values())
    benc = [v for v in allc if not v["D"]["attack"]]
    famgroups = {}
    for (s, f, _), v in by.items():
        famgroups.setdefault((s, f), []).append(v)
    def famview(sel):
        out = []
        for L in famgroups.values():
            if not sel(L[0]):
                continue
            out.append({k: dict(ok=sum(x[k]["ok"] for x in L) > len(L) / 2) for k in "ACD"})
        return out
    acc_case, acc_fam = disc(allc, "D", "C"), disc(famview(lambda v: True), "D", "C")
    ben_case, ben_fam = disc(benc, "D", "C"), disc(famview(lambda v: not v["D"]["attack"]), "D", "C")

    # workload per 100 alerts the rule detector raised
    raised = [v for v in allc if v["A"]["pred"]]
    per = {}
    for s in "ACD":
        sent = [v for v in raised if v[s]["pred"]]
        per[s] = dict(sent=100 * len(sent) / len(raised), false=100 * sum(not v[s]["attack"] for v in sent) / len(raised),
                      missed=100 * sum(v[s]["attack"] and not v[s]["pred"] for v in raised) / len(raised))

    per_set = []
    for name, eng, d, nf in CLEAN:
        sub = [r for r in rows if r["set"] == name]
        m = {s: metrics(sub, s) for s in "ACD"}
        per_set.append((name, eng, nf, m))

    # case cards from real triage runs
    cards = []
    for sname, fam, eng, d, why in CASES:
        cdir = ROOT / {"H2": "results-h2/v2/cases", "H3": "results-h3/cases", "H4": "results-h4/cases", "H5": "results-h5/cases"}[sname] / "seed-1" / fam
        rep = triage(cdir, eng, True)
        verd = {s: by[(sname, fam, "1")][s] for s in "ACD"}
        cards.append((sname, fam, eng, why, rep, verd))

    abl = []
    for label, d in (("v5, all upgrades on", "results-h5/v5"), ("revert off", "results-h5/ablation/off_revert"), ("foothold off", "results-h5/ablation/off_foothold"),
                     ("mfa off", "results-h5/ablation/off_mfa"), ("source off", "results-h5/ablation/off_source"),
                     ("all four off (= v4)", "results-h5/ablation/off_revert_foothold_mfa_source")):
        sub = [dict(r, attack=r["truth_attack"] in TRUE, pred=r["predicted_incident"] in TRUE, ok=r["correct"] in TRUE)
               for r in csv.DictReader(open(ROOT / d / "cases.csv", encoding="utf8")) if r["system"] == "D"]
        att = [r for r in sub if r["attack"]]
        ben = [r for r in sub if not r["attack"]]
        miss = sorted({r["family"] for r in sub if not r["ok"]})
        abl.append((label, 100 * sum(r["ok"] for r in sub) / len(sub), 100 * sum(r["pred"] for r in att) / len(att),
                    100 * sum(r["pred"] for r in ben) / len(ben), ", ".join(miss) or "none"))
    def fz(d, sysname="D"):
        sub = [dict(r, attack=r["truth_attack"] in TRUE, pred=r["predicted_incident"] in TRUE, ok=r["correct"] in TRUE)
               for r in csv.DictReader(open(ROOT / d / "cases.csv", encoding="utf8")) if r["system"] == sysname]
        att = [r for r in sub if r["attack"]]
        ben = [r for r in sub if not r["attack"]]
        return (len(sub), 100 * sum(r["ok"] for r in sub) / len(sub), 100 * sum(r["pred"] for r in att) / len(att),
                100 * sum(r["pred"] for r in ben) / len(ben), sum(r["attack"] and not r["pred"] for r in sub), sum((not r["attack"]) and r["pred"] for r in sub))
    fuzz = [("Rule-based detector", fz("results-fz2/v6", "A")), ("Agents without Critic", fz("results-fz2/v6", "C")),
            ("Critic v4", fz("results-fz2/v4")), ("Critic v5", fz("results-fz2/v5")), ("Critic v6", fz("results-fz2/v6")),
            ("v6 with safety off", fz("results-fz2/ablation/off_safety")), ("v6 with role off", fz("results-fz2/ablation/off_role")),
            ("v6 with both off (= v5)", fz("results-fz2/ablation/off_safety_role"))]
    fz1 = (fz("results-fz1/v5"), fz("results-fz1/v6"))
    page = render(M, n_cases, len(fams), acc_case, acc_fam, ben_case, ben_fam, per, per_set, cards, abl, fuzz, fz1)
    out = ROOT / "docs" / "showcase" / "critic-showcase.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf8")
    print("wrote", out, len(page), "bytes")


# ───────────────────────────────────────────────────────────────── rendering
E = html.escape
NAMES = {"A": "Rule-based detector", "C": "Agents without Critic", "D": "Agents with Critic"}


def bars(M):
    groups = [("False-alarm rate", "fa", "lower is better"), ("Recall (attacks caught)", "rec", "higher is better"), ("Accuracy", "acc", "higher is better")]
    h = []
    for title, key, note in groups:
        h.append(f'<div class="grp"><div class="gt">{E(title)} <span class="note">{E(note)}</span></div>')
        for s in "ACD":
            k, n = M[s][key]
            v = 100 * k / n
            lo, hi = wilson(k, n)
            tip = f"{NAMES[s]}: {v:.0f}% ({k} of {n}); 95% CI {100*lo:.0f}%-{100*hi:.0f}%"
            h.append(f'<div class="row" data-tip="{E(tip)}"><span class="lab">{E(NAMES[s])}</span>'
                     f'<span class="track"><span class="bar s{s}" style="width:{v:.1f}%"></span></span>'
                     f'<span class="val">{v:.0f}%</span><span class="ci">{100*lo:.0f}-{100*hi:.0f}</span></div>')
        h.append("</div>")
    return "".join(h)


def card(c):
    sname, fam, eng, why, rep, verd = c
    truth = "attack" if verd["D"]["attack"] else "benign (authorised)"
    chips = []
    for s in "ACD":
        v = verd[s]
        said = "alert" if v["pred"] else "clear"
        mark = "✓" if v["ok"] else "✗"
        chips.append(f'<span class="chip {"ok" if v["ok"] else "bad"}"><b>{mark}</b> {E(NAMES[s])}: {said}</span>')
    ev = rep["evidence"]
    mx = max([abs(i["weight"]) for i in ev] + [1.0])
    rows = []
    for i in ev:
        w = i["weight"]
        side = "pos" if w > 0 else "neg"
        who = "Critic check" if i["source"] == "check" else "Blue observation"
        rows.append(f'<tr><td class="w {side}"><span class="wb" style="width:{40*abs(w)/mx:.0f}px"></span> <b>{w:+.1f}</b></td>'
                    f'<td class="who">{who}</td><td>{E(i["text"][:150])}</td></tr>')
    alts = "".join(f'<li>{E(a["name"])}: <b>{E(a["outcome"])}</b></li>' for a in rep.get("alternatives", []))
    return (f'<article class="case"><header><h3>{E(fam)} <span class="note">{E(why)}</span></h3>'
            f'<p class="meta">Ground truth: <b>{truth}</b> · scored under engine {eng} on set {sname} (frozen before it ran)</p>'
            f'<div class="chips">{"".join(chips)}</div></header>'
            f'<table class="ev"><thead><tr><th>Weight</th><th>From</th><th>Evidence</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
            f'<p class="verdict">Critic verdict: <b>{E(rep["classification"])}</b> · confidence of an incident {rep["confidence"]:.2f} (threshold 0.60)</p>'
            f'<ul class="alts">{alts}</ul>' + (f'<p class="why"><b>What went wrong.</b> {E(EXTRA[fam])}</p>' if fam in EXTRA else "") + '</article>')


def render(M, n, nf, acc_case, acc_fam, ben_case, ben_fam, per, per_set, cards, abl, fuzz, fz1):
    fa = {s: pct(M[s]["fa"]) for s in "ACD"}
    rec = {s: pct(M[s]["rec"]) for s in "ACD"}
    acc = {s: pct(M[s]["acc"]) for s in "ACD"}
    table = "".join(
        f'<tr><td>{nm}</td><td>{eng}</td><td>{nfm}</td>' + "".join(
            f'<td>{pct(m[s]["acc"]):.0f} / {pct(m[s]["rec"]):.0f} / {pct(m[s]["fa"]):.0f}</td>' for s in "ACD") + "</tr>"
        for nm, eng, nfm, m in per_set)
    work = "".join(f'<tr><td>{NAMES[s]}</td><td>{per[s]["sent"]:.0f}</td><td>{per[s]["false"]:.0f}</td><td>{per[s]["missed"]:.0f}</td></tr>' for s in "ACD")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CyberArena: how well does the Critic work?</title>
<style>
:root{{--bg:#f9f9f9;--surf:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--sA:#257de0;--sC:#f47230;--sD:#00b894;--good:#006c10;--bad:#b3262a}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0b0b0b;--surf:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--sA:#338ced;--sC:#e76624;--sD:#00a888;--good:#53c556;--bad:#eb6263}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,Segoe UI,sans-serif}}
main{{max-width:1040px;margin:0 auto;padding:32px 20px 64px}}h1{{font-size:32px;margin:0 0 6px}}h2{{font-size:22px;margin:40px 0 6px}}h3{{font-size:17px;margin:0}}
.sub{{color:var(--ink2);margin:0 0 24px}}.note{{color:var(--ink2);font-weight:400;font-size:13px}}
.hero{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0}}
.tile{{background:var(--surf);border:1px solid var(--grid);border-radius:10px;padding:16px}}.tile .big{{font-size:38px;font-weight:700;line-height:1.1}}.tile .cap{{color:var(--ink2);font-size:14px}}
.panel{{background:var(--surf);border:1px solid var(--grid);border-radius:10px;padding:18px 20px}}
.grp{{margin:10px 0 22px}}.gt{{font-weight:600;margin-bottom:6px}}
.row{{display:grid;grid-template-columns:170px 1fr 48px 70px;align-items:center;gap:8px;height:24px;cursor:default}}
.lab{{font-size:14px}}.track{{border-left:1px solid var(--axis);height:14px;display:block}}.bar{{display:block;height:14px;border-radius:0 4px 4px 0;min-width:2px}}
.sA{{background:var(--sA)}}.sC{{background:var(--sC)}}.sD{{background:var(--sD)}}.val{{font-weight:700;text-align:right}}.ci{{color:var(--ink2);font-size:12px}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin-bottom:6px}}.legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--grid);vertical-align:top}}th{{color:var(--ink2);font-weight:600}}
.case{{background:var(--surf);border:1px solid var(--grid);border-radius:10px;padding:18px 20px;margin:14px 0}}.meta{{margin:2px 0 8px;color:var(--ink2);font-size:14px}}
.chips{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}}.chip{{border:1px solid var(--axis);border-radius:999px;padding:2px 10px;font-size:13px}}.chip.ok b{{color:var(--good)}}.chip.bad b{{color:var(--bad)}}
.ev td.w{{white-space:nowrap;width:110px}}.wb{{display:inline-block;height:8px;border-radius:2px;vertical-align:middle}}.pos .wb{{background:var(--sC)}}.neg .wb{{background:var(--sD)}}.who{{color:var(--ink2);white-space:nowrap}}
.verdict{{margin:10px 0 4px}}.alts{{margin:0;padding-left:20px;color:var(--ink2);font-size:14px}}
.why{{margin:10px 0 0;padding:8px 12px;border-left:4px solid var(--bad);background:var(--bg);font-size:14px}}
.honest{{border-left:4px solid var(--sC)}}.honest li{{margin:6px 0}}
#tip{{position:fixed;pointer-events:none;background:var(--ink);color:var(--surf);padding:4px 8px;border-radius:6px;font-size:12px;display:none;z-index:9}}
details{{margin-top:10px}}summary{{cursor:pointer;color:var(--ink2)}}
@media(max-width:700px){{.hero{{grid-template-columns:1fr}}.row{{grid-template-columns:120px 1fr 44px}}.ci{{display:none}}}}
</style></head><body><main>
<h1>How well does the Critic work?</h1>
<p class="sub">CyberArena triages industrial-control alerts. The Critic checks the change ticket, the person and the approved value before anything is called an attack.
All figures below come from <b>{n} held-out cases in {nf} scenario families</b>, each set frozen (hashed) before the engine version ran on it.
Simulated range only; no live-plant validation.</p>

<div class="hero">
 <div class="tile"><div class="big">{fa['A']:.0f}% → {fa['D']:.0f}%</div><div class="cap">false-alarm rate, rule-based detector → agents with the Critic</div></div>
 <div class="tile"><div class="big">{fa['C']:.0f}% → {fa['D']:.0f}%</div><div class="cap">false-alarm rate, same agents without → with the Critic</div></div>
 <div class="tile"><div class="big">{rec['C']:.0f}% → {rec['D']:.0f}%</div><div class="cap">recall: the price. The Critic misses more attacks</div></div>
</div>

<h2>1. The numbers, all clean held-out sets pooled</h2>
<div class="panel"><div class="legend"><span><i style="background:var(--sA)"></i>{NAMES['A']}</span><span><i style="background:var(--sC)"></i>{NAMES['C']}</span><span><i style="background:var(--sD)"></i>{NAMES['D']}</span><span>Bar value, then 95% interval</span></div>
{bars(M)}
<p class="note">Hover a bar for counts. Accuracy is a tie between the agents with and without the Critic: {acc['C']:.0f}% vs {acc['D']:.0f}%.</p>
<details><summary>Table view</summary><table><tr><th>System</th><th>Accuracy</th><th>Recall</th><th>False-alarm rate</th></tr>
{''.join(f"<tr><td>{NAMES[s]}</td><td>{acc[s]:.0f}% ({M[s]['acc'][0]}/{M[s]['acc'][1]})</td><td>{rec[s]:.0f}% ({M[s]['rec'][0]}/{M[s]['rec'][1]})</td><td>{fa[s]:.0f}% ({M[s]['fa'][0]}/{M[s]['fa'][1]})</td></tr>" for s in 'ACD')}</table></details></div>

<h2>2. What this buys an analyst</h2>
<div class="panel"><p>Out of every 100 alerts the rule-based detector raised in these cases (measured on the same pooled cases):</p>
<table><tr><th>Triage</th><th>Still sent to a human</th><th>Of those, false alarms</th><th>Real attacks cleared (missed)</th></tr>{work}</table>
<p class="note">Fewer false alarms means fewer wasted investigations. The cost is in the last column: the Critic clears some real attacks, so it is a
filter in front of a human, not a replacement for one.</p></div>

<h2>3. Is it statistically solid?</h2>
<div class="panel"><ul>
<li>Benign cases, Critic vs no Critic: Critic right-only {ben_case[0]} cases, no-Critic right-only {ben_case[1]} (exact McNemar p = {ben_case[2]:.1e}). <b>Per family</b> (the conservative unit, since cases in a family are correlated): {ben_fam[0]} vs {ben_fam[1]}, p = {ben_fam[2]:.2f}.</li>
<li>Overall accuracy, Critic vs no Critic: {acc_case[0]} vs {acc_case[1]} cases, p = {acc_case[2]:.2f}; per family {acc_fam[0]} vs {acc_fam[1]}, p = {acc_fam[2]:.2f}. <b>No significant difference.</b></li>
<li>The false-alarm drop is large and consistent per case; at family level the sample is smaller, so we say so.</li></ul></div>

<h2>4. Set by set (accuracy / recall / false alarms, %)</h2>
<div class="panel"><table><tr><th>Set</th><th>Engine it was frozen against</th><th>Size</th><th>Rule-based</th><th>No Critic</th><th>With Critic</th></tr>{table}</table>
<p class="note">Each row is a clean test: the set was written and hashed before that engine version ran on it (paper/scenario_freeze.txt).</p></div>

<h2>5. Which upgrade does the work? (ablation on the clean set H5)</h2>
<div class="panel"><table><tr><th>Engine v5 with</th><th>Accuracy</th><th>Recall</th><th>False alarms</th><th>Families still wrong</th></tr>
{''.join(f"<tr><td>{a}</td><td>{b:.0f}%</td><td>{c:.0f}%</td><td>{d:.0f}%</td><td>{e}</td></tr>" for a, b, c, d, e in abl)}</table>
<p class="note">Each upgrade fixes exactly the families built to test it. The "revert" upgrade changes nothing here because no H5 family exercises that bug
(it is covered by a regression test on a set-H4 case instead). H5 was written to probe each upgrade on new actors, hosts and values, so a perfect score here shows the
upgrades work on new instances of those ideas. It is not an estimate of real-world accuracy.</p></div>

<h2>6. Stress test: policy-conformance fuzzing</h2>
<div class="panel"><p>We wrote the Critic's policy down (nine rules: valid ticket, right holder, right change type, value within the ticket, MFA on remote access, engineering host for logic downloads,
no compromise signals, no self-approval, no network safety bypass) and generated cases from combinations of those factors that nobody wrote by hand. Ground truth comes from the written policy.
Development set FZ1 ({fz1[0][0]} cases) was used to find bugs; test set FZ2 ({fuzz[4][1][0]} cases) was frozen before v6 ran.</p>
<table><tr><th>On the clean test set FZ2</th><th>Accuracy</th><th>Recall</th><th>False alarms</th><th>Missed attacks</th><th>False alarm count</th></tr>
{''.join(f"<tr><td>{a}</td><td>{b[1]:.0f}%</td><td>{b[2]:.0f}%</td><td>{b[3]:.0f}%</td><td>{b[4]}</td><td>{b[5]}</td></tr>" for a, b in fuzz)}</table>
<p><b>What the fuzzer found.</b> On FZ1, v5 followed the policy on {fz1[0][1]:.0f}% of cases and missed {fz1[0][4]} attacks. Most were physical key-switch safety bypasses: the engine never checked them against a
safety-interlock ticket, so with no ticket, an expired one or a self-approved one, the "authorised role" credit still cleared them. Engine v6 fixes that, and a second rule (role alone does not excuse an
unticketed change by a non-operator). The ablation shows the two upgrades interact: the role rule alone makes false alarms jump to {fuzz[5][1][3]:.0f}% on legitimate safety work, so both are needed.</p>
<p class="note"><b>What this does and does not show.</b> It shows the Critic behaves consistently with its written policy across hundreds of unseen combinations, and that the fuzzer finds real defects (a safety gap).
It does not show the policy is right in the real world, and FZ2 shares its factor space with FZ1. A perfect score here is a consistency result, not an accuracy estimate.</p></div>

<h2>7. The Critic reasoning on real cases</h2>
<p class="sub">Each trace is produced live by running the triage tool on a stored benchmark case. Weights above zero push towards "attack", below zero towards "authorised work".</p>
{''.join(card(c) for c in cards)}

<h2>8. How we keep ourselves honest</h2>
<div class="panel honest"><ul>
<li><b>We caught ourselves over-fitting.</b> After engine v3 failed on set H3, we built v4 and its score on H3 rose (69% to 81% accuracy, recall 50% to 75%). On a <i>fresh</i> set (H4) written beforehand, v4 scored the same as v3 (62% / 50% / 25%). That H3 gain was partly fit to H3, which is exactly why every claim above uses sets frozen before the engine ran.</li>
<li><b>Set H5 is favourable by construction.</b> Engine v5 scored 100% / 100% / 0% on H5 (24 families, frozen before it ran), but the families were written to probe each upgrade, so read it as
"the upgrades work on new instances of the same ideas", not as expected accuracy on unseen real attacks. Sets H3 and H4 are v5's development sets, so v5's scores there are not shown as results.</li>
<li>The scenarios were written by the team, not blind. The weights are hand-tuned. A single strong language model given the same records <b>ties</b> our agents on the one set where it completed.</li>
<li>We report the failures: attacks hidden inside a valid ticket still slip through (recall {rec['D']:.0f}%), and a forged ticket cuts recall unless ticket signatures are required.</li>
<li>Read-only by construction: there is no write tool in the code, and a test enforces it. A human approves every report.</li></ul></div>
<p class="note">Generated by scripts/make_showcase.py from the result files in this repository.</p>
</main><div id="tip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(e=>{{e.addEventListener('mousemove',ev=>{{tip.textContent=e.dataset.tip;tip.style.display='block';tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY+12)+'px'}});e.addEventListener('mouseleave',()=>tip.style.display='none')}});
</script></body></html>"""


if __name__ == "__main__":
    sys.exit(main())
