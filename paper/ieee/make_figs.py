"""Figures for the IEEE paper. Every number is copied from RESULTS.md / results-dual/report.md (frozen runs); nothing is re-measured here."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path

OUT = Path(__file__).parent / "figs"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .6, "pdf.fonttype": 42})
A_, C_, D_, L_ = "#9AA1AD", "#5B6270", "#C2500F", "#12806A"
def axes_style(ax, xlabel=None, ylabel=None, grid=True):
    """Every axis gets a bold title; the left (y) axis and the bottom (x) axis are drawn heavier than the plot frame."""
    if xlabel: ax.set_xlabel(xlabel, fontsize=8, fontweight="bold")
    if ylabel: ax.set_ylabel(ylabel, fontsize=8, fontweight="bold")
    for sp in ("left", "bottom"): ax.spines[sp].set_linewidth(1.2); ax.spines[sp].set_color("#15181D")
    ax.tick_params(axis="both", width=1.0, length=3.5, labelsize=7)
    if grid: ax.yaxis.grid(True, color="#DDE0E5", lw=.5); ax.set_axisbelow(True)

# ---- Fig 1: architecture
fig, ax = plt.subplots(figsize=(7.1, 2.35)); ax.set_xlim(0, 100); ax.set_ylim(0, 33); ax.axis("off")
def box(x, y, w, h, t, fc="#F3F4F6", ec="#232830", bold=False, fs=7.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=fc, ec=ec, lw=.8))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.25)
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7, lw=.9, color="#232830"))
box(1, 11, 17, 12, "Plant or testbed\n(simulated Kaveri,\nOpenPLC, CybICS)", fc="#E8EAEE")
box(1, 1, 17, 6, "Change tickets\n(work orders)", fc="#FCE9DC")
box(25, 11, 12, 12, "Adapters\nlogs + tickets\n$\\rightarrow$ events")
box(42, 17, 17, 9, "Blue\ngathers evidence,\nscores it", fc="#FFFFFF")
box(42, 4, 17, 10, "Critic\nchecks ticket,\nperson and scope", fc="#FCE9DC", ec="#C2500F", bold=True, fs=7)
box(65, 11, 14, 12, "Verdict\nweighted evidence\n$\\Rightarrow$ confidence $c$\nincident if $c\\geq0.6$", fc="#FFFFFF", fs=6.6)
box(83, 17, 16, 9, "Forensics\ntimeline + report", fc="#FFFFFF")
box(83, 5, 16, 9, "Human analyst\napproves / reopens", fc="#DDF1EA", ec="#12806A", bold=True)
arrow(18.4, 17, 24.6, 17); arrow(18.4, 4, 30, 10.6); arrow(37.4, 17, 41.6, 21); arrow(37.4, 17, 41.6, 9)
arrow(59.4, 21, 64.6, 18); arrow(50.5, 14.4, 50.5, 16.6); arrow(59.4, 9, 64.6, 14); arrow(79.4, 17, 82.6, 20); arrow(91, 16.6, 91, 14.4)
ax.text(50, 30.5, "Read-only tool gateway: allow-lists per agent, every call logged, no write tool exists", ha="center", fontsize=7, style="italic", color="#5B6270")
fig.savefig(OUT / "fig1_architecture.pdf", bbox_inches="tight"); plt.close(fig)

# ---- Fig 2: pooled clean held-out sets H + H2 (200 cases)
fig, ax = plt.subplots(figsize=(3.45, 2.5))
cats = ["Accuracy", "F1 score", "False-alarm\nrate"]
# F1 computed from the stored per-case results of H (v1) and H2 (v2): A 72.7, C 79.3, D 78.9
vals = {"A rules": [62, 73, 75], "C no Critic": [76, 79, 37], "D + Critic": [80, 79, 15]}
cols = [A_, C_, D_]; w = .26
for i, (k, v) in enumerate(vals.items()):
    xs = [j + (i - 1) * w for j in range(3)]
    b = ax.bar(xs, v, w, label=k, color=cols[i])
    for x, y in zip(xs, v): ax.text(x, y + 1.5, str(y), ha="center", fontsize=6.3)
ax.set_xticks(range(3)); ax.set_xticklabels(cats); ax.set_ylim(0, 118); axes_style(ax, "Metric (higher is better, except false alarms)", "Score on 200 cases (%)"); ax.legend(frameon=False, fontsize=6.8, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.13))
fig.savefig(OUT / "fig2_pooled.pdf", bbox_inches="tight"); plt.close(fig)

# ---- Fig 3: accuracy (left panel) and F1 (right panel) of every system on the two clean v7 sets (H5, FZ2)
fig, (axl, axr) = plt.subplots(1, 2, figsize=(7.1, 2.55))
sy = ["Rules", "No\nCritic", "Single\nLLM", "Critic\nengine", "LangGraph\nAI off", "LangGraph\nAI on"]
data = {axl: ("(a) Left: accuracy", "Accuracy (%)", [58, 79, 50, 100, 100, 100], [62, 65, 50, 100, 100, 100]),
        axr: ("(b) Right: F1 score", "F1 score (%)", [71, 83, 14, 100, 100, 100], [76, 71, 37, 100, 100, 100])}
for ax, (ttl, yl, h5, fz) in data.items():
    for j, (a_, b_) in enumerate(zip(h5, fz)):
        ax.bar(j - .19, a_, .36, color=C_, label="H5 (24 cases)" if j == 0 else None); ax.bar(j + .19, b_, .36, color=D_, label="FZ2 (300 cases)" if j == 0 else None)
        ax.text(j - .19, a_ + 1.5, str(a_), ha="center", fontsize=5.8); ax.text(j + .19, b_ + 1.5, str(b_), ha="center", fontsize=5.8)
    ax.set_xticks(range(6)); ax.set_xticklabels(sy, fontsize=6); ax.set_ylim(0, 118)
    axes_style(ax, "System", yl); ax.set_title(ttl, fontsize=8, fontweight="bold", loc="left")
axl.legend(frameon=False, fontsize=6.8, ncol=2, loc="upper left", bbox_to_anchor=(0, 1.0))
fig.tight_layout(); fig.savefig(OUT / "fig3_systems.pdf", bbox_inches="tight"); plt.close(fig)

# ---- Fig 4: engine versions on every set (D accuracy), clean cells marked
sets = ["1", "H", "H2", "H3", "H4", "H5", "FZ1", "FZ2", "HD"]
D = {"v2": [99, 100, 75, 50, 62, 67, 70, 74, 80], "v6": [99, 100, 94, 94, 88, 100, 100, 100, 80], "v7": [99, 100, 94, 94, 88, 100, 100, 100, 100]}
clean = {"v2": {2, 3, 4, 5, 7, 8}, "v6": {5, 7, 8}, "v7": {5, 7}}
fig, ax = plt.subplots(figsize=(7.1, 2.1))
for i, (k, c, m) in enumerate((("v2", A_, "o"), ("v6", C_, "s"), ("v7", D_, "D"))):
    ax.plot(range(9), D[k], color=c, lw=1.1, marker=m, ms=3.5, label=f"engine {k}", alpha=.95)
    for j in clean[k]: ax.plot(j, D[k][j], marker=m, ms=7.5, mfc="none", mec="#15181D", mew=1.1)
ax.set_xticks(range(9)); ax.set_xticklabels(sets); ax.set_ylim(40, 106); axes_style(ax, "Scenario set", "Accuracy of D (%)")
ax.legend(frameon=False, fontsize=7, ncol=3, loc="lower right")
ax.text(.01, .03, "Ringed marker = clean test for that engine (set frozen before the engine saw it)", transform=ax.transAxes, fontsize=6.5, style="italic", color="#5B6270")
fig.savefig(OUT / "fig4_versions.pdf", bbox_inches="tight"); plt.close(fig)

# ---- Fig 5: ticket-data quality (left) and forged tickets (right)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.1, 2.4), gridspec_kw={"width_ratios": [1.25, 1]})
r = [0, .25, .5, .75, 1]
FA = {"tickets missing": [6, 15, 24, 34, 43], "tickets late": [6, 13, 26, 36, 43], "wrong assignee": [6, 11, 16, 20, 26], "approved values dropped": [6, 5, 5, 4, 3]}
for (k, v), (c, m) in zip(FA.items(), ((D_, "o"), (L_, "s"), (C_, "^"), (A_, "v"))):
    a1.plot(r, v, color=c, marker=m, ms=3.5, lw=1.1, label=k)
a1.axhline(37, color="#15181D", ls="--", lw=.8); a1.text(.98, 38.8, "no-Critic agents (37%)", fontsize=6.5, ha="right")
axes_style(a1, "Fraction of tickets damaged", "False-alarm rate of D (%)"); a1.set_title("(a) Left: ticket quality", fontsize=8, fontweight="bold", loc="left"); a1.set_ylim(0, 58); a1.legend(frameon=False, fontsize=6.5, loc="upper left", bbox_to_anchor=(0, 1.0))
names = ["no\nforgery", "forged,\nunsigned", "forged,\nsigned\nrequired", "attacker\nkey,\nwarn", "stolen\nissuer\nkey"]
vals = [94, 33, 94, 94, 33]
bars = a2.bar(range(5), vals, color=[D_, "#C23B2E", D_, D_, "#C23B2E"], width=.62)
for x, y in zip(range(5), vals): a2.text(x, y + 2, f"{y}%", ha="center", fontsize=6.8)
a2.set_xticks(range(5)); a2.set_xticklabels(names, fontsize=6.2); a2.set_ylim(0, 112); axes_style(a2, "Forgery condition", "Attack recall (%)"); a2.set_title("(b) Right: forged tickets", fontsize=8, fontweight="bold", loc="left")
fig.tight_layout(); fig.savefig(OUT / "fig5_robust.pdf", bbox_inches="tight"); plt.close(fig)

# ---- Fig 6: analyst workload per 100 detector alerts
fig, ax = plt.subplots(figsize=(3.45, 1.9))
lab = ["Rule detector", "No Critic", "With Critic"]; real = [57, 52, 42]; fa = [43, 21, 9]
ax.barh(range(3), real, color=C_, label="real attacks escalated"); ax.barh(range(3), fa, left=real, color=D_, label="false alarms escalated")
for i, (a, b) in enumerate(zip(real, fa)): ax.text(a / 2, i, str(a), ha="center", va="center", color="white", fontsize=6.8); ax.text(a + b / 2, i, str(b), ha="center", va="center", color="white", fontsize=6.8)
ax.set_yticks(range(3)); ax.set_yticklabels(lab); ax.invert_yaxis(); axes_style(ax, "Alerts sent to a human, per 100 detector alerts", "System", grid=False); ax.xaxis.grid(True, color="#DDE0E5", lw=.5); ax.legend(frameon=False, fontsize=6.5, loc="lower right")
fig.savefig(OUT / "fig6_workload.pdf", bbox_inches="tight"); plt.close(fig)
print("ok")
