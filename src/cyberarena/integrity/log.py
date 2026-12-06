"""Append-only, hash-chained audit log with signed checkpoints.

Files in the log directory:
  audit.jsonl        one canonical JSON entry per line: seq, ts, case, kind, actor, data, prev, hash
  checkpoints.jsonl  one signed checkpoint per line: seq, hash, ts, alg, key_id, sig
  .audit.lock        exclusive lock for writers

Each entry's hash covers its whole content and the previous entry's hash, so editing, deleting or reordering
an entry breaks the chain. A checkpoint signs (seq, hash) with ML-DSA-65; the triage CLI and the agent service
write one when each investigation closes, so every verdict is sealed.

Defended against:
* Editing, deleting, reordering entries: the chain and the sequence numbers break (`verify`).
* Log injection: entries are canonical, ASCII-only JSON written by this module; caller text is only ever a JSON
  string value, so a newline or text shaped like an entry cannot start a second record. `verify` rejects any
  line that is not exactly the canonical form of a well-formed entry.
* Cutting entries off the end: caught when the log is shorter than a checkpoint, or than a pin kept elsewhere.
* Concurrent writers (two investigations at once, two processes): a thread lock plus an exclusive file lock.
* An interrupted write: the incomplete last line makes appends fail closed until an operator looks at it.

Not covered (say so in the paper):
* Anyone who holds the signing key can rewrite the log and re-sign it. Keep the key outside the log directory.
* If the newest entries AND their checkpoints are removed together, only a pin kept outside the directory
  (`cyberarena audit head --out pin.json`) shows it.
* The log proves what the investigation recorded, not that the evidence it was given was true.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import keys

LOG_NAME, CHECKPOINT_NAME, LOCK_NAME = "audit.jsonl", "checkpoints.jsonl", ".audit.lock"
GENESIS = "0" * 64
ENTRY_KEYS = frozenset({"seq", "ts", "case", "kind", "actor", "data", "prev", "hash"})
CHECKPOINT_KEYS = frozenset({"seq", "hash", "ts", "alg", "key_id", "sig"})
_LOCK_TIMEOUT_S = 10.0


class AuditError(Exception):
    pass


class AuditIntegrityError(AuditError):
    """The log on disk is damaged or has been altered."""


# ───────────────────────────── canonical form and hashing

def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def plain(value):
    """Reduce any value to plain JSON types (datetimes and other objects become strings) so that the hash
    computed when writing is the same one `verify` recomputes from the file."""
    return json.loads(json.dumps(value, default=str, allow_nan=False))


def entry_hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(canonical(body)).hexdigest()


def checkpoint_message(seq: int, head_hash: str, ts: str) -> bytes:
    return f"cyberarena-audit-checkpoint/v1|{seq}|{head_hash}|{ts}".encode("ascii")


def _no_duplicates(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key {k!r}")
        d[k] = v
    return d


def _is_hex64(v) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def parse_entry(line: bytes) -> dict:
    """Strictly parse one log line. Raises AuditIntegrityError unless it is a well-formed canonical entry."""
    try:
        e = json.loads(line.decode("ascii"), object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, ValueError) as exc:
        raise AuditIntegrityError(f"unreadable entry: {exc}") from None
    if not isinstance(e, dict) or set(e) != ENTRY_KEYS:
        raise AuditIntegrityError("entry has the wrong fields")
    if not (isinstance(e["seq"], int) and not isinstance(e["seq"], bool) and e["seq"] > 0):
        raise AuditIntegrityError("entry has a bad sequence number")
    if not all(isinstance(e[k], str) for k in ("ts", "case", "kind", "actor")) or not isinstance(e["data"], dict):
        raise AuditIntegrityError(f"entry {e['seq']} has fields of the wrong type")
    if not (_is_hex64(e["prev"]) and _is_hex64(e["hash"])):
        raise AuditIntegrityError(f"entry {e['seq']} has a malformed hash")
    if canonical(e) != line:
        raise AuditIntegrityError(f"entry {e['seq']} is not in canonical form")
    return e


def parse_checkpoint(line: bytes) -> dict:
    try:
        c = json.loads(line.decode("ascii"), object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, ValueError) as exc:
        raise AuditIntegrityError(f"unreadable checkpoint: {exc}") from None
    if not isinstance(c, dict) or set(c) != CHECKPOINT_KEYS or not isinstance(c["seq"], int) or not _is_hex64(c["hash"]):
        raise AuditIntegrityError("malformed checkpoint")
    if not all(isinstance(c[k], str) for k in ("ts", "alg", "key_id", "sig")):
        raise AuditIntegrityError("malformed checkpoint")
    return c


def _lines(data: bytes) -> tuple[list[bytes], bytes]:
    """Complete lines and whatever follows the last newline (an incomplete write)."""
    *complete, rest = data.split(b"\n")
    return complete, rest


# ───────────────────────────── locking

def _try_lock(fd: int) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _unlock(fd: int) -> None:
    if os.name == "nt":
        import msvcrt
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_UN)


@contextmanager
def _file_lock(directory: Path):
    fd = os.open(directory / LOCK_NAME, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        deadline = time.monotonic() + _LOCK_TIMEOUT_S
        while not _try_lock(fd):
            if time.monotonic() > deadline:
                raise AuditError("the audit log is busy (another writer holds the lock)")
            time.sleep(0.005)
        try:
            yield
        finally:
            _unlock(fd)
    finally:
        os.close(fd)


def _append_line(path: Path, line: bytes) -> None:
    with open(path, "ab") as f:
        f.write(line + b"\n")
        f.flush()
        os.fsync(f.fileno())


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


# ───────────────────────────── verification result

@dataclass
class VerifyResult:
    ok: bool = True
    entries: int = 0
    checkpoints: int = 0
    signed_checkpoints: int = 0       # signatures actually checked and valid
    head_seq: int = 0
    head_hash: str = GENESIS
    pin_checked: bool = False
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def fail(self, msg: str) -> None:
        self.ok = False
        self.problems.append(msg)

    def as_dict(self) -> dict:
        return dict(self.__dict__)


# ───────────────────────────── the log

class AuditLog:
    def __init__(self, directory: str | os.PathLike, signer=None):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.signer = signer
        if signer is not None and getattr(signer, "key_dir", None) is not None:
            if Path(signer.key_dir).resolve() == self.dir.resolve():
                raise AuditError("keep the signing key outside the audit log directory")
        self._tlock = threading.Lock()

    @property
    def log_path(self) -> Path:
        return self.dir / LOG_NAME

    @property
    def checkpoint_path(self) -> Path:
        return self.dir / CHECKPOINT_NAME

    # ── reading the end of the files cheaply (logs can grow long)
    @staticmethod
    def _last_line(path: Path) -> bytes | None:
        if not path.exists() or path.stat().st_size == 0:
            return None
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(size - 1)
            if f.read(1) != b"\n":
                raise AuditIntegrityError(f"{path.name} ends with an incomplete line (an interrupted write?); "
                                          "run `cyberarena audit verify` and inspect it before writing more")
            pos, buf = size - 1, b""          # buf holds bytes [pos, size-1): everything before the final newline
            while True:
                step = min(65536, pos)
                pos -= step
                f.seek(pos)
                buf = f.read(step) + buf
                nl = buf.rfind(b"\n")
                if nl != -1:
                    return buf[nl + 1:]
                if pos == 0:
                    return buf

    def _head(self) -> tuple[int, str]:
        line = self._last_line(self.log_path)
        if line is None:
            seq, h = 0, GENESIS
        else:
            e = parse_entry(line)
            if entry_hash(e) != e["hash"]:
                raise AuditIntegrityError(f"entry {e['seq']} does not match its hash")
            seq, h = e["seq"], e["hash"]
        cp_line = self._last_line(self.checkpoint_path)
        if cp_line is not None:
            cp = parse_checkpoint(cp_line)
            if cp["seq"] > seq or (cp["seq"] == seq and cp["hash"] != h):
                raise AuditIntegrityError(f"the log no longer reaches checkpoint {cp['seq']}: entries were removed or changed")
        return seq, h

    # ── writing
    def append(self, kind: str, actor: str = "System", case: str = "", **data) -> dict:
        body = plain(data)
        with self._tlock, _file_lock(self.dir):
            seq, prev = self._head()
            entry = dict(seq=seq + 1, ts=_utc_now(), case=str(case), kind=str(kind), actor=str(actor), data=body, prev=prev)
            entry["hash"] = entry_hash(entry)
            _append_line(self.log_path, canonical(entry))
        return entry

    def checkpoint(self) -> dict:
        """Sign the current head. Without a signer the checkpoint is recorded unsigned (alg "none")."""
        with self._tlock, _file_lock(self.dir):
            seq, h = self._head()
            ts = _utc_now()
            if self.signer is not None:
                sig = self.signer.sign(checkpoint_message(seq, h, ts)).hex()
                alg, kid = self.signer.alg, self.signer.key_id
            else:
                sig, alg, kid = "", "none", ""
            cp = dict(seq=seq, hash=h, ts=ts, alg=alg, key_id=kid, sig=sig)
            _append_line(self.checkpoint_path, canonical(cp))
        return cp

    def head(self) -> dict:
        """A fresh signed checkpoint plus the public key: save it OUTSIDE the log directory as a pin."""
        cp = self.checkpoint()
        pk = getattr(self.signer, "public_key", None)
        return dict(cp, public_key=pk.hex() if pk else "")

    # ── reading
    def entries(self) -> list[dict]:
        """Every entry, checking the chain as it reads. Raises AuditIntegrityError on any break."""
        if not self.log_path.exists():
            return []
        lines, rest = _lines(self.log_path.read_bytes())
        if rest:
            raise AuditIntegrityError("the log ends with an incomplete line")
        out, prev = [], GENESIS
        for i, line in enumerate(lines, 1):
            e = parse_entry(line)
            if e["seq"] != i:
                raise AuditIntegrityError(f"line {i} has sequence number {e['seq']} (entries removed or reordered)")
            if e["prev"] != prev:
                raise AuditIntegrityError(f"entry {i} does not follow entry {i - 1} (chain broken)")
            if entry_hash(e) != e["hash"]:
                raise AuditIntegrityError(f"entry {i} was changed after it was written")
            out.append(e)
            prev = e["hash"]
        return out

    def explain(self, case: str) -> list[dict]:
        """The verified entries of one investigation (exact case id, or every case whose id starts with it)."""
        return [e for e in self.entries() if e["case"] == case or (case and e["case"].startswith(case))]

    def cases(self) -> list[str]:
        seen = []
        for e in self.entries():
            if e["case"] and e["case"] not in seen:
                seen.append(e["case"])
        return seen

    def verify(self, pin: dict | None = None, public_key: bytes | None = None) -> VerifyResult:
        """Check the whole log. Never raises on a damaged log: everything wrong goes into `problems`.

        The public key comes from `public_key`, else from the pin. A key found inside the log directory is never
        trusted, because whoever could rewrite the log could also replace it."""
        r = VerifyResult()
        if pin and not public_key and pin.get("public_key"):
            try:
                public_key = bytes.fromhex(pin["public_key"])
            except ValueError:
                r.fail("the pin's public key is not valid hex")
        hashes: list[str] = []
        if self.log_path.exists():
            lines, rest = _lines(self.log_path.read_bytes())
            if rest:
                r.fail("the log ends with an incomplete line (an interrupted write, or a damaged file)")
            prev = GENESIS
            for i, line in enumerate(lines, 1):
                try:
                    e = parse_entry(line)
                except AuditIntegrityError as exc:
                    r.fail(f"line {i}: {exc}")
                    break
                if e["seq"] != i:
                    r.fail(f"line {i} has sequence number {e['seq']} (entries removed or reordered)")
                    break
                if e["prev"] != prev:
                    r.fail(f"entry {i} does not follow entry {i - 1} (chain broken)")
                    break
                if entry_hash(e) != e["hash"]:
                    r.fail(f"entry {i} was changed after it was written")
                    break
                hashes.append(e["hash"])
                prev = e["hash"]
        r.entries = len(hashes)
        r.head_seq, r.head_hash = len(hashes), (hashes[-1] if hashes else GENESIS)

        unsigned = unchecked = 0
        if self.checkpoint_path.exists():
            lines, rest = _lines(self.checkpoint_path.read_bytes())
            if rest:
                r.fail("the checkpoint file ends with an incomplete line")
            last_seq = 0
            for i, line in enumerate(lines, 1):
                try:
                    cp = parse_checkpoint(line)
                except AuditIntegrityError as exc:
                    r.fail(f"checkpoint line {i}: {exc}")
                    continue
                r.checkpoints += 1
                if cp["seq"] < last_seq:
                    r.fail(f"checkpoint line {i} goes backwards (seq {cp['seq']} after {last_seq})")
                last_seq = max(last_seq, cp["seq"])
                if cp["seq"] > len(hashes):
                    r.fail(f"checkpoint {i} covers entry {cp['seq']} but only {len(hashes)} verified entries exist "
                           "(entries were removed from the end, or the chain is broken)")
                    continue
                expected = hashes[cp["seq"] - 1] if cp["seq"] else GENESIS
                if cp["hash"] != expected:
                    r.fail(f"checkpoint {i} does not match entry {cp['seq']} (the log was changed after it was sealed)")
                    continue
                if cp["alg"] == "none":
                    unsigned += 1
                elif cp["alg"] != keys.ALG:
                    r.fail(f"checkpoint {i} uses an unknown algorithm {cp['alg']!r}")
                elif public_key is None:
                    unchecked += 1
                elif cp["key_id"] != keys.key_id(public_key):
                    r.fail(f"checkpoint {i} was signed by a different key ({cp['key_id']})")
                else:
                    try:
                        sig = bytes.fromhex(cp["sig"])
                    except ValueError:
                        sig = b""
                    if keys.verify(public_key, checkpoint_message(cp["seq"], cp["hash"], cp["ts"]), sig):
                        r.signed_checkpoints += 1
                    else:
                        r.fail(f"checkpoint {i} has an invalid signature")
        if unsigned:
            r.notes.append(f"{unsigned} checkpoint(s) are unsigned (no signing key was configured): they show the chain is "
                           "intact but cannot show who sealed it")
        if unchecked:
            r.notes.append(f"{unchecked} signature(s) not checked: give a public key (--pubkey) or a pin (--pin)")
        if not r.checkpoints and r.entries:
            r.notes.append("no checkpoints: the chain is intact, but nothing seals its end")

        if pin is not None:
            r.pin_checked = True
            try:
                pseq, phash = int(pin["seq"]), str(pin["hash"])
            except (KeyError, TypeError, ValueError):
                r.fail("the pin is malformed")
            else:
                if pseq > len(hashes):
                    r.fail(f"the pin covers entry {pseq} but the log now has only {len(hashes)} verified entries")
                elif (hashes[pseq - 1] if pseq else GENESIS) != phash:
                    r.fail(f"entry {pseq} no longer matches the pin (the log was rewritten)")
                if pin.get("alg") == keys.ALG and public_key is not None:
                    try:
                        ok = keys.verify(public_key, checkpoint_message(pseq, phash, pin["ts"]), bytes.fromhex(pin["sig"]))
                    except (KeyError, ValueError):
                        ok = False
                    if not ok:
                        r.fail("the pin's own signature is invalid")
        return r
