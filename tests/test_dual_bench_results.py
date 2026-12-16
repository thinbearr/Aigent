"""The stored dual-mode benchmark keeps its two promises: the AI-off graph equals the plain engine case for case; the AI helper never lowers recall."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parent.parent / "results-dual/results.json").read_text())


def test_graph_off_matches_plain_engine_on_every_stored_case():
    for name, s in R["sets"].items():
        assert all(r["results"]["G-off"]["incident"] == r["results"]["D"]["incident"] for r in s["rows"]), name


def test_ai_helper_never_loses_a_detected_attack():
    for name, s in R["sets"].items():
        assert s["table"]["G-hyb"]["tp"] >= s["table"]["G-off"]["tp"], name
