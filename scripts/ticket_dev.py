"""Run the ticket reader on a corpus file and print each text next to what was read and what is true. For prompt development on the DEV corpus only."""
import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from cyberarena import envfile
from cyberarena.bench import runner
from cyberarena.core import site as sitemod
from cyberarena.core.schema import Ticket
from cyberarena.core.tickets import TicketStore
from cyberarena.hybrid import ticket_reader
from cyberarena.hybrid.config import HybridConfig

envfile.load()
corpus = json.loads((ROOT / "scripts/ticket_corpus" / (sys.argv[1] if len(sys.argv) > 1 else "dev.json")).read_text(encoding="utf8"))
site = sitemod.load(runner.KAVERI_SITE)
cfg = HybridConfig.from_env()
now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
ok = 0
for i, c in enumerate(corpus, 1):
    ts = TicketStore([Ticket(id=f"T{i}", asset="plc-01", assigned_to="s.iyer", start=now, end=now + timedelta(hours=2), change_type="parameter", description=c["text"])])
    rep = ticket_reader.enrich_tickets(site, ts, cfg)[0]
    got = ts.tickets[0].approved
    same = {k: round(v, 6) for k, v in got.items()} == {k: round(v, 6) for k, v in c["truth"].items()}
    ok += same
    print(f"{'OK ' if same else 'XX '}{c['text'][:70]:70s} | read {got} | truth {c['truth']}" + ("" if same else f" | {rep['skipped'] or rep['note']}"))
print(f"\n{ok}/{len(corpus)} exact (model {cfg.model_for('reader')})")
