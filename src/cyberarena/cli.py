"""cyberarena command line.

    cyberarena triage --events logs.csv --site site.yaml [--tickets tickets.xlsx] [--out report.md]
    cyberarena range  generate --seed 1 --out cases/        (needs the 'range' extra)
    cyberarena bench  --out results/                        (needs the 'bench' and 'range' extras)
    cyberarena audit  verify|head|explain|check-report --dir AUDIT_DIR   (the tamper-evident investigation log)
    cyberarena tickets keygen|sign|verify                    (signed change tickets)
    cyberarena version
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cmd_triage(a):
    from . import adapters
    from .core import engine, report, site as sitemod
    from .core.tickets import TicketStore

    site = sitemod.load(a.site)
    raws = adapters.load_events(a.events, a.format, a.mapping)
    tickets = adapters.load_tickets(a.tickets) if a.tickets else TicketStore()
    events = engine.normalise(site, raws)
    print(f"read {len(raws)} records -> {len(events)} events, {len(tickets.tickets)} tickets", file=sys.stderr)
    wins = engine.alert_windows(events, gap_s=a.gap)
    if not wins:
        print("No alert: no event matched a detection rule. Nothing to triage.")
        return 0
    out_dir = Path(a.out) if a.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
    trail = None
    audit_dir = None if a.no_audit else (Path(a.audit_dir) if a.audit_dir else (out_dir / "audit" if out_dir else None))
    if audit_dir:
        from .integrity import trail as trailmod
        log = trailmod.open_log(audit_dir, a.key_dir)
        trail = trailmod.Trail(log)
        print(f"audit log: {audit_dir}  (checkpoints " + (f"signed with ML-DSA-65, key {log.signer.key_id}" if log.signer
              else "UNSIGNED: install the 'verify' extra to sign them") + ")", file=sys.stderr)
    for i, w in enumerate(wins, 1):
        run = engine.investigate_case(site, tickets, w["events"], critic=not a.no_critic, alert=w["alert"], run_id=f"{i:03d}",
                                      trail=trail)
        r = run.report
        print(f"[alert {i}/{len(wins)}] {r['classification']}  confidence {r['confidence']:.2f}  evidence {len(r['evidence'])}  "
              f"tool calls {r['tool_calls']}  - {w['alert']['text'][:90]}")
        if out_dir:
            (out_dir / f"alert-{i:03d}.md").write_text(report.to_markdown(run), encoding="utf8")
            (out_dir / f"alert-{i:03d}.json").write_text(json.dumps(dict(report=r, audit=run.gw.audit), default=str, indent=1), encoding="utf8")
    if out_dir:
        print(f"reports written to {out_dir}/  (a human must approve each one; nothing was changed in the plant)", file=sys.stderr)
    return 0


def cmd_audit(a):
    from .integrity import keys
    from .integrity.log import AuditError, AuditLog
    from .integrity import trail as trailmod

    try:
        sys.stdout.reconfigure(errors="replace")    # step texts contain arrows; a Windows console may not encode them
    except (AttributeError, ValueError):
        pass
    if not Path(a.dir).is_dir():
        print(f"no audit log directory at {a.dir}", file=sys.stderr)
        return 1
    try:
        if a.action == "verify":
            pin = json.loads(Path(a.pin).read_text(encoding="utf8")) if a.pin else None
            pk = keys.load_public_key(a.pubkey) if a.pubkey else None
            r = AuditLog(a.dir).verify(pin=pin, public_key=pk)
            print(f"{'OK' if r.ok else 'FAILED'}: {r.entries} entries, {r.checkpoints} checkpoints "
                  f"({r.signed_checkpoints} signatures verified), head {r.head_seq} {r.head_hash[:16]}..."
                  + (", pin checked" if r.pin_checked else ""))
            for p in r.problems:
                print(f"  problem: {p}")
            for n in r.notes:
                print(f"  note: {n}")
            return 0 if r.ok else 1
        if a.action == "head":
            log = trailmod.open_log(a.dir, a.key_dir)
            pin = log.head()
            text = json.dumps(pin, indent=1)
            if a.out:
                if Path(a.out).resolve().parent == Path(a.dir).resolve():
                    print("refusing to write the pin inside the log directory: keep it somewhere else", file=sys.stderr)
                    return 1
                Path(a.out).write_text(text, encoding="utf8")
                print(f"pin for entry {pin['seq']} written to {a.out} (keep it outside {a.dir})")
            else:
                print(text)
            return 0
        if a.action == "explain":
            log = AuditLog(a.dir)
            if not a.case:
                for c in log.cases():
                    print(c)
                return 0
            es = log.explain(a.case)
            if not es:
                print(f"no entries for {a.case}", file=sys.stderr)
                return 1
            for e in es:
                d = e["data"]
                extra = ""
                if e["kind"] == "evidence" and isinstance(d.get("evidence"), dict):
                    extra = f"  [weight {d['evidence'].get('weight')}]"
                elif e["kind"] == "case_closed":
                    extra = f"  [report sha256 {d.get('report_sha256', '')[:16]}...]"
                text = d.get("text") or d.get("classification") or ""
                print(f"{e['seq']:>5} {e['case']}  {e['actor']:<12} {e['kind']:<11} {text}{extra}")
            return 0
        if a.action == "check-report":
            doc = json.loads(Path(a.case).read_text(encoding="utf8"))
            ok, msg = trailmod.check_report(AuditLog(a.dir), doc.get("report", doc))
            print(("OK: " if ok else "FAILED: ") + msg)
            return 0 if ok else 1
    except (AuditError, ValueError, OSError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    return 1


def cmd_tickets(a):
    from . import adapters
    from .adapters.tickets import _rows
    from .core import site as sitemod
    from .integrity import keys
    from .integrity import tickets as tsig

    if not keys.available():
        print("signing tickets needs the 'verify' extra: pip install cyberarena[verify]", file=sys.stderr)
        return 1
    try:
        if a.action == "keygen":
            signer = keys.load_or_create(a.key_dir, tsig.ISSUER_KEY)
            print(f"ticket issuer key {signer.key_id} in {a.key_dir}")
            print(f"put {Path(a.key_dir) / (tsig.ISSUER_KEY + '.pub')} under ticket_signatures.trusted_keys in the site YAML; "
                  f"keep {tsig.ISSUER_KEY}.key with the ticket issuer only")
            return 0
        if not a.tickets:
            print("--tickets is required", file=sys.stderr)
            return 1
        if a.action == "sign":
            if not a.out or Path(a.out).suffix.lower() != ".csv":
                print("--out must be a .csv file", file=sys.stderr)
                return 1
            signer = keys.load_or_create(a.key_dir, tsig.ISSUER_KEY)
            rows, store = _rows(Path(a.tickets)), adapters.load_tickets(a.tickets)
            head = [h for h in (rows[0].keys() if rows else []) if str(h).lower() not in
                    ("signature", "sig", "signed_by", "signer", "key_id")]
            import csv
            with open(a.out, "w", newline="", encoding="utf8") as f:
                w = csv.writer(f)
                w.writerow(head + ["signature", "signed_by"])
                for row, t in zip(rows, store.tickets):
                    tsig.sign_ticket(t, signer)
                    w.writerow([("" if row[h] is None else row[h]) for h in head] + [t.signature, t.signed_by])
            print(f"signed {len(store.tickets)} ticket(s) with key {signer.key_id} -> {a.out}")
            return 0
        if a.action == "verify":
            store = adapters.load_tickets(a.tickets)
            if a.pubkey:
                pk = keys.load_public_key(a.pubkey, tsig.ISSUER_KEY)
                pol = tsig.TicketPolicy("warn", {keys.key_id(pk): pk})
            elif a.site:
                pol = tsig.TicketPolicy.from_site(sitemod.load(a.site))
                if not pol.trusted:
                    print("the site config has no ticket_signatures.trusted_keys; give --pubkey", file=sys.stderr)
                    return 1
            else:
                print("give --site (with ticket_signatures) or --pubkey", file=sys.stderr)
                return 1
            bad = 0
            for t in store.tickets:
                st = tsig.check(t, pol)
                bad += st in tsig.TAMPER
                print(f"{t.id:<14} {t.asset:<12} {st}")
            print(("FAILED: " if bad else "OK: ") + f"{len(store.tickets)} ticket(s), {bad} with a broken or untrusted signature")
            return 1 if bad else 0
    except (ValueError, OSError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    return 1


def cmd_range(a):
    from .range import cli as rcli
    return rcli.main(a)


def cmd_bench(a):
    from .bench import cli as bcli
    return bcli.main(a)


def cmd_bundle(a):
    from .bundle import validate
    problems = validate(a.path)
    print("\n".join(problems) if problems else "bundle OK")
    return 1 if problems else 0


def cmd_agent(a):
    if a.action == "serve":
        from .agentsvc import app, plant_client
        print(f"AGENT (investigation service) on :{a.port} · target plant: {plant_client.PLANT_URL}")
        import os
        os.environ["AGENT_PORT"] = str(a.port)
        app.serve()
        return 0
    return 1




def cmd_ingest_docs(a):
    from .ingest.cli import main as ingest_main
    import sys
    argv = ["--docs", str(a.docs), "--out", str(a.out)]
    ingest_main(argv)
    return 0

def main(argv=None):
    from . import envfile
    envfile.load()                      # secrets (OPENAI_API_KEY) come from the git-ignored .env, never from code
    p = argparse.ArgumentParser(prog="cyberarena", description="Read-only alert triage for industrial networks.")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("triage", help="triage the alerts found in a log file")
    t.add_argument("--events", required=True, help="CSV / JSON / JSONL / syslog file")
    t.add_argument("--site", required=True, help="site config YAML (assets, roles, accounts, limits)")
    t.add_argument("--tickets", help="tickets CSV or XLSX")
    t.add_argument("--mapping", help="adapter mapping YAML (column names, event_type_map, syslog_rules)")
    t.add_argument("--format", choices=["csv", "json", "jsonl", "syslog"])
    t.add_argument("--no-critic", action="store_true", help="skip the Critic (System C)")
    t.add_argument("--gap", type=int, default=300, help="seconds of quiet that separate two alerts (default 300)")
    t.add_argument("--out", help="directory for Markdown + JSON reports")
    t.add_argument("--audit-dir", help="tamper-evident audit log directory (default: <out>/audit when --out is given)")
    t.add_argument("--key-dir", help="signing key directory, kept OUTSIDE the audit dir (default: ~/.cyberarena/keys)")
    t.add_argument("--no-audit", action="store_true", help="do not write an audit log")
    t.set_defaults(fn=cmd_triage)

    au = sub.add_parser("audit", help="verify, pin or explain the tamper-evident investigation log")
    au.add_argument("action", choices=["verify", "head", "explain", "check-report"],
                    help="verify: check the whole log · head: sign the current end and print/save a pin · "
                         "explain [CASE]: the recorded steps of one investigation (no CASE: list cases) · "
                         "check-report REPORT.json: does the report match what the log sealed?")
    au.add_argument("case", nargs="?", help="case id for explain, or the report JSON for check-report")
    au.add_argument("--dir", required=True, help="the audit log directory")
    au.add_argument("--pin", help="verify: a pin saved earlier with `audit head --out` (kept outside the log dir)")
    au.add_argument("--pubkey", help="verify: public key file or key directory, to check checkpoint signatures")
    au.add_argument("--key-dir", help="head: signing key directory (default: ~/.cyberarena/keys)")
    au.add_argument("--out", help="head: where to save the pin")
    au.set_defaults(fn=cmd_audit)

    tk = sub.add_parser("tickets", help="sign change tickets as their issuer, or check their signatures")
    tk.add_argument("action", choices=["keygen", "sign", "verify"],
                    help="keygen: create the issuer key pair · sign: write a signed copy of a tickets sheet · "
                         "verify: check every ticket's signature")
    tk.add_argument("--tickets", help="tickets CSV or XLSX")
    tk.add_argument("--key-dir", default="issuer-keys", help="keygen/sign: the issuer's key directory (default ./issuer-keys)")
    tk.add_argument("--out", help="sign: the signed tickets CSV to write")
    tk.add_argument("--site", help="verify: site YAML whose ticket_signatures.trusted_keys to use")
    tk.add_argument("--pubkey", help="verify: an issuer public key file or key directory instead of --site")
    tk.set_defaults(fn=cmd_tickets)

    r = sub.add_parser("range", help="the simulated Kaveri range (separate from the engine)")
    r.add_argument("action", choices=["generate", "serve", "list"])
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--out", default="cases")
    r.add_argument("--scenarios", nargs="*")
    r.add_argument("--preset", default="all_vulnerable")
    r.add_argument("--set", choices=["main", "h", "h2", "hd", "mt", "h3", "h4", "h5", "fz1", "fz2"], default="main", help="scenario set to generate")
    r.add_argument("--host", default="127.0.0.1", help="bind address for `range serve` (use 0.0.0.0 inside Docker)")
    r.set_defaults(fn=cmd_range)

    b = sub.add_parser("bench", help="run the benchmark and regenerate every table and figure")
    b.add_argument("--out", default="results")
    b.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3, 4, 5])
    b.add_argument("--systems", nargs="*", default=["A", "C", "D"], help="A B C D E (B and E need an LLM)")
    b.add_argument("--cases", help="use previously generated cases instead of regenerating them")
    b.add_argument("--llm-seeds", type=int, nargs="*", help="restrict LLM systems (B, E) to these seeds (they are slow)")
    b.add_argument("--engine", choices=["v0", "v1", "v2", "v2a", "v3", "v4", "v5", "v6", "v7"], default="v2", help="v0 = engine as frozen for the first benchmark, v1 = with the two post-freeze fixes")
    b.add_argument("--bundle", help="benchmark an external source converted to a bundle folder (see cyberarena/bundle.py) instead of the range")
    b.add_argument("--set", choices=["main", "h", "h2", "hd", "mt", "h3", "h4", "h5", "fz1", "fz2"], default="main", help="scenario set: main (32 families), h (24 held-out), h2 (16 held-out, written after engine v2)")
    b.add_argument("--hai", help="folder with the extracted HAI file for the process-anomaly experiment")
    b.set_defaults(fn=cmd_bench)

    ag = sub.add_parser("agent", help="the investigation-agent service (separate from the plant)")
    ag.add_argument("action", choices=["serve"])
    ag.add_argument("--port", type=int, default=8200)
    ag.set_defaults(fn=cmd_agent)


    ing = sub.add_parser("ingest-docs", help="ingest SOP PDFs and write config/playbooks.yaml")
    ing.add_argument("--docs", default="config/site-docs", help="directory with SOP PDFs")
    ing.add_argument("--out", default="config/playbooks.yaml", help="output YAML path")
    ing.set_defaults(fn=cmd_ingest_docs)

    rb = sub.add_parser("robust", help="robustness experiments: weight sensitivity, ticket quality, forged tickets")
    rb.add_argument("--out", default="results-robustness")
    rb.add_argument("--cases-main", default="results/cases")
    rb.add_argument("--cases-h", default="results-h/v1/cases")
    rb.add_argument("--cases-h2", default="results-h2/v2/cases")
    rb.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3, 4, 5])
    rb.add_argument("--draws", type=int, default=100)
    rb.add_argument("--spread", type=float, default=0.5)
    rb.add_argument("--engine", choices=["v0", "v1", "v2", "v2a", "v3", "v4", "v5", "v6", "v7"], default="v2")
    rb.set_defaults(fn=lambda a: __import__("cyberarena.bench.robustness", fromlist=["main"]).main(a))

    dm = sub.add_parser("demo", help="one-command demo: start everything (up) or run the pre-flight check (check)")
    dm.add_argument("action", choices=["up", "check"])
    dm.add_argument("--no-ui", action="store_true", help="skip the two web consoles")
    dm.add_argument("--agent-plant-url", help="plant URL as the AGENT sees it (Docker: http://plant-api:8000)")
    dm.add_argument("--plc", choices=["auto", "builtin", "openplc"], default="auto",
                    help="controller behind the simulated plant: auto (default) = real OpenPLC if its container answers, else the built-in Python PLC; the UI can switch while running")
    dm.add_argument("--openplc-port", type=int, default=1503, help="Modbus/TCP port of the OpenPLC container on this machine")
    dm.set_defaults(fn=lambda a: __import__("cyberarena.demo", fromlist=["main"]).main(a))

    sm = sub.add_parser("summary", help="collect every run into RESULTS.md and results-dashboard/index.html")
    sm.add_argument("--root", default=".")
    sm.set_defaults(fn=lambda a: print("written", __import__("cyberarena.bench.summary", fromlist=["write"]).write(a.root)) or 0)

    bd = sub.add_parser("bundle", help="check a benchmark bundle folder")
    bd.add_argument("action", choices=["validate"])
    bd.add_argument("path")
    bd.set_defaults(fn=cmd_bundle)

    cn = sub.add_parser("connect", help="convert an external source's raw output into a benchmark bundle")
    cn.add_argument("source", choices=["cybics", "hygrid"])
    cn.add_argument("--raw", required=True, help="the source's data: a CybICS recording (folder or .zip) or the HyGrid-ICS folder")
    cn.add_argument("--out", required=True, help="bundle folder to write")
    cn.add_argument("--offset-hours", type=float, default=None, help="hygrid: label clock offset from UTC (default: estimated from the data)")
    cn.set_defaults(fn=lambda a: __import__(f"cyberarena.connectors.{a.source}", fromlist=["main"]).main(a))

    v = sub.add_parser("version")
    v.set_defaults(fn=lambda a: print("cyberarena 0.1.0") or 0)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
