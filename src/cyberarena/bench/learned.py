"""Learned evidence weights vs the hand-tuned ones, with ROC and calibration.

Train a logistic regression on the evidence codes the agents (system D) found in Set 1, then test on the held-out
sets H and H2, which the model never saw. Pure numpy; no scikit-learn needed.

    python -m cyberarena.bench.learned --train results --test results-h/v1 results-h2/v2 --out results-learned
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def load(paths):
    rows = []
    for p in paths:
        rows += json.loads((Path(p) / "cases.json").read_text(encoding="utf8"))
    return [r for r in rows if "D" in r["results"] and "evidence" in r["results"]["D"]]


def vocab(rows):
    return sorted({e["code"] for r in rows for e in r["results"]["D"]["evidence"]})


def featurise(rows, codes):
    idx = {c: i for i, c in enumerate(codes)}
    X = np.zeros((len(rows), len(codes)))
    for i, r in enumerate(rows):
        for e in r["results"]["D"]["evidence"]:
            if e["code"] in idx:
                X[i, idx[e["code"]]] = 1.0
    return X, np.array([1.0 if r["attack"] else 0.0 for r in rows])


def fit(X, y, l2=1.0, iters=3000, lr=0.1):
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ w + b)))
        w -= lr * (X.T @ (p - y) / len(y) + l2 * w / len(y))
        b -= lr * float(np.mean(p - y))
    return w, b


def predict(X, w, b):
    return 1 / (1 + np.exp(-(X @ w + b)))


def auroc(y, p):
    pos, neg = p[y == 1], p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(np.mean([(a > c) + 0.5 * (a == c) for a in pos for c in neg]))


def roc_points(y, p):
    pts = []
    for t in sorted(set(p) | {0.0, 1.0}, reverse=True):
        pred = p >= t
        pts.append((float(np.mean(pred[y == 0])) if (y == 0).any() else 0.0, float(np.mean(pred[y == 1])) if (y == 1).any() else 0.0))
    return pts


def brier(y, p):
    return float(np.mean((p - y) ** 2))


def ece(y, p, bins=10):
    e = 0.0
    for lo in np.linspace(0, 1, bins, endpoint=False):
        m = (p >= lo) & (p < lo + 1 / bins + (1e-9 if lo + 1 / bins >= 1 else 0))
        if m.any():
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(e)


def summary(y, p, thr=0.5):
    pred = p >= thr
    return dict(accuracy=float(np.mean(pred == (y == 1))), recall=float(np.mean(pred[y == 1])), fpr=float(np.mean(pred[y == 0])),
                auroc=auroc(y, p), brier=brier(y, p), ece=ece(y, p))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs="+", default=["results"])
    ap.add_argument("--test", nargs="+", default=["results-h/v1", "results-h2/v2"])
    ap.add_argument("--out", default="results-learned")
    ap.add_argument("--l2", type=float, default=1.0)
    a = ap.parse_args(argv)

    train, test = load(a.train), load(a.test)
    codes = vocab(train)
    Xtr, ytr = featurise(train, codes)
    Xte, yte = featurise(test, codes)
    w, b = fit(Xtr, ytr, a.l2)
    p_learned = predict(Xte, w, b)
    p_hand = np.array([r["results"]["D"]["confidence"] for r in test])

    res = dict(n_train=len(train), n_test=len(test), learned=summary(yte, p_learned), hand_tuned=summary(yte, p_hand, 0.6),
               weights={c: round(float(x), 2) for c, x in zip(codes, w)}, bias=round(b, 2))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "learned.json").write_text(json.dumps(res, indent=1), encoding="utf8")

    L = ["# Learned vs hand-tuned evidence weights", "", f"Trained on {len(train)} Set-1 cases, tested on {len(test)} held-out cases (H, H2).", "",
         "| model | accuracy | recall | false-alarm | AUROC | Brier | ECE |", "|---|---|---|---|---|---|---|"]
    for k, s in (("hand-tuned (threshold 0.6)", res["hand_tuned"]), ("learned (threshold 0.5)", res["learned"])):
        L.append(f"| {k} | {s['accuracy']:.0%} | {s['recall']:.0%} | {s['fpr']:.0%} | {s['auroc']:.3f} | {s['brier']:.3f} | {s['ece']:.3f} |")
    L += ["", "## Learned weight per evidence code (log-odds)", "", "| code | weight |", "|---|---|"]
    L += [f"| {c} | {v:+.2f} |" for c, v in sorted(res["weights"].items(), key=lambda kv: -abs(kv[1]))]
    (out / "learned.md").write_text("\n".join(L), encoding="utf8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
    for name, p in (("hand-tuned", p_hand), ("learned", p_learned)):
        xs, ys = zip(*roc_points(yte, p))
        ax[0].plot(xs, ys, label=f"{name} (AUC {auroc(yte, p):.2f})")
    ax[0].plot([0, 1], [0, 1], "k:", lw=1)
    ax[0].set(xlabel="false-alarm rate", ylabel="recall", title="ROC on held-out sets")
    ax[0].legend()
    for name, p in (("hand-tuned", p_hand), ("learned", p_learned)):
        xs, ys = [], []
        for lo in np.linspace(0, 0.9, 10):
            m = (p >= lo) & (p < lo + 0.1 + (1e-9 if lo > 0.85 else 0))
            if m.any():
                xs.append(p[m].mean())
                ys.append(y := yte[m].mean())
        ax[1].plot(xs, ys, "o-", label=f"{name} (ECE {ece(yte, p):.2f})")
    ax[1].plot([0, 1], [0, 1], "k:", lw=1)
    ax[1].set(xlabel="predicted probability of attack", ylabel="observed attack rate", title="Calibration")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(out / "fig_roc_calibration.png", dpi=150)
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
