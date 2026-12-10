"""Zeek reader and the HyGrid-ICS connector's alignment and profiling, on tiny SYNTHETIC Zeek logs shaped like the real ones."""
import csv
from pathlib import Path

from cyberarena.adapters import zeek
from cyberarena.connectors import hygrid

HEADER = ("#separator \\x09\n#set_separator\t,\n#empty_field\t(empty)\n#unset_field\t-\n#path\tmodbus\n#open\t2026-06-01-00-00-00\n"
          "#fields\tts\tuid\tid.orig_h\tid.orig_p\tid.resp_h\tid.resp_p\ttid\tunit\tfunc\tpdu_type\texception\n"
          "#types\ttime\tstring\taddr\tport\taddr\tport\tcount\tcount\tstring\tstring\tstring\n")
T0 = 1780261200.0          # 2026-05-31T21:00:00Z, i.e. 2026-06-01 00:00 at UTC+3


def line(t, func, pdu="RESP", exc="-", src="192.168.1.150"):
    return f"{t}\tC1\t{src}\t40000\t192.168.1.3\t502\t1\t1\t{func}\t{pdu}\t{exc}\n"


def test_reader_and_operation_counting(tmp_path):
    p = tmp_path / "modbus.log"
    p.write_text(HEADER + line(T0, "READ_HOLDING_REGISTERS", "REQ") + line(T0 + 0.1, "READ_HOLDING_REGISTERS")
                 + line(T0 + 1, "DIAGNOSTICS_EXCEPTION", exc="ILLEGAL_FUNCTION") + line(T0 + 2, "WRITE_SINGLE_REGISTER"))
    rows = list(zeek.read_log(p))
    assert len(rows) == 4 and rows[0]["id.orig_h"] == "192.168.1.150" and rows[0]["exception"] is None
    recs = zeek.modbus_records(rows)
    kinds = sorted(r["event_type"] for r in recs)
    assert kinds == ["modbus_read", "modbus_write", "network_enumeration"]            # the plain request is not double-counted


def test_offset_from_the_zeek_header(tmp_path):
    p = tmp_path / "modbus.log"
    p.write_text(HEADER + line(T0, "READ_HOLDING_REGISTERS"))
    off, info = hygrid.estimate_offset(p)
    assert off == 3.0


def test_profile_keeps_only_traffic_outside_normal(tmp_path):
    p = tmp_path / "modbus.log"
    body = "".join(line(T0 + i, "READ_HOLDING_REGISTERS") for i in range(0, 100, 5))          # normal polling (profile period)
    body += "".join(line(T0 + 1000 + i, "READ_HOLDING_REGISTERS") for i in range(0, 50, 5))   # normal polling (test period)
    body += line(T0 + 1010, "DIAGNOSTICS_EXCEPTION", exc="ILLEGAL_FUNCTION")                    # probing (test period)
    p.write_text(HEADER + body)
    mb, cn = hygrid.build_profile(p, tmp_path / "none.log", [(T0, T0 + 200)])
    assert mb == {("192.168.1.150", "192.168.1.3", "READ_HOLDING_REGISTERS", "")}
    recs = hygrid.test_records(p, tmp_path / "none.log", [(T0 + 900, T0 + 1100)], mb, cn, lambda ip: ip)
    assert [r["event_type"] for r in recs] == ["network_enumeration"]


def test_label_episodes_split_the_baseline(tmp_path):
    rows = [dict(sim_time="", sim_day="0", real_timestamp="2026-06-01T00:00:00", attack_id="0", attack_name="Normal", phase="NORMAL", details="", session_id="s1"),
            dict(sim_time="", sim_day="0", real_timestamp="2026-06-01T12:00:00", attack_id="0", attack_name="Normal", phase="NORMAL_END", details="", session_id="s1"),
            dict(sim_time="", sim_day="0", real_timestamp="2026-06-01T12:00:01", attack_id="1", attack_name="FDI", phase="START", details="", session_id="s1"),
            dict(sim_time="", sim_day="0", real_timestamp="2026-06-01T12:25:01", attack_id="1", attack_name="FDI", phase="END", details="", session_id="s1")]
    attacks, benign, profile = hygrid.episodes(rows, 3.0)
    assert len(attacks) == 1 and attacks[0]["start"].startswith("2026-06-01T09:00:01")                 # local 12:00 at UTC+3
    mid = profile[0][1]
    assert all(__import__("datetime").datetime.fromisoformat(b["start"]).timestamp() >= mid for b in benign)   # benign never from the profile half
