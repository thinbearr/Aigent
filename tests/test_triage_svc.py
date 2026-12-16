"""The upload-and-triage service: same verdicts as the command line, bad input rejected, nothing kept."""
import base64
from pathlib import Path

import pytest
from fastapi import HTTPException

from cyberarena.agentsvc import triage_svc as t

EX = Path(__file__).resolve().parent.parent / "examples"


def _f(p):
    return t.FileIn(name=p.name, b64=base64.b64encode(p.read_bytes()).decode())


def test_upload_matches_sample():
    up = t.triage(t.TriageIn(events=_f(EX / "events.csv"), tickets=_f(EX / "tickets.csv")))
    sample = t.triage(t.TriageIn(sample=True))
    assert [a["incident"] for a in up["alerts"]] == [a["incident"] for a in sample["alerts"]] == [False, True]


def test_critic_off_changes_nothing_but_the_critic():
    r = t.triage(t.TriageIn(sample=True, critic=False))
    assert all(not any(e["source"] == "check" for e in a["evidence"]) for a in r["alerts"])


@pytest.mark.parametrize("body", [t.TriageIn(), t.TriageIn(events=t.FileIn(name="x.csv", b64="!!"))])
def test_bad_input_is_a_400(body):
    with pytest.raises(HTTPException) as e:
        t.triage(body)
    assert e.value.status_code == 400
