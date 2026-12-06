"""ML-DSA-65 (FIPS 204) signing keys for audit checkpoints, wrapping the optional `pqcrypto` package.

Keys are stored as hex text in a key directory that must be kept OUTSIDE the audit log directory: anyone who
can read the secret key can sign a rewritten log. `verify()` never raises, so a bad key or signature only ever
means "not valid" (fail closed).
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

ALG = "ml-dsa-65"
PUBLIC_KEY_SIZE, SECRET_KEY_SIZE, SIGNATURE_SIZE = 1952, 4032, 3309


def available() -> bool:
    try:
        from pqcrypto.sign import ml_dsa_65  # noqa: F401
    except Exception:
        return False
    return True


def key_id(public_key: bytes) -> str:
    return hashlib.sha256(public_key).hexdigest()[:16]


class MLDSASigner:
    alg = ALG

    def __init__(self, secret_key: bytes, public_key: bytes):
        if len(secret_key) != SECRET_KEY_SIZE or len(public_key) != PUBLIC_KEY_SIZE:
            raise ValueError("invalid ML-DSA-65 key pair")
        self._sk, self.public_key = bytes(secret_key), bytes(public_key)
        self.key_id = key_id(self.public_key)

    def sign(self, message: bytes) -> bytes:
        from pqcrypto.sign import ml_dsa_65
        return bytes(ml_dsa_65.sign(self._sk, bytes(message)))

    def __repr__(self) -> str:          # never print the secret key
        return f"MLDSASigner(key_id={self.key_id})"


def verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    try:
        if len(public_key) != PUBLIC_KEY_SIZE or len(signature) != SIGNATURE_SIZE:
            return False
        from pqcrypto.sign import ml_dsa_65
        return ml_dsa_65.verify(bytes(public_key), bytes(message), bytes(signature)) is True
    except Exception:
        return False


def _read_hex(path: Path) -> bytes:
    return bytes.fromhex(path.read_text(encoding="ascii").strip())


def load_public_key(path: str | os.PathLike, name: str = "audit-signing") -> bytes:
    """A public key file (hex). Accepts the key directory too."""
    p = Path(path)
    if p.is_dir():
        p = p / f"{name}.pub"
    pk = _read_hex(p)
    if len(pk) != PUBLIC_KEY_SIZE:
        raise ValueError(f"{p} is not an ML-DSA-65 public key")
    return pk


def load_or_create(key_dir: str | os.PathLike, name: str = "audit-signing") -> MLDSASigner:
    """Load the `name` key pair from `key_dir`, creating it on first use (audit-signing, ticket-issuer, ...)."""
    from pqcrypto.sign import ml_dsa_65

    d = Path(key_dir)
    sk_path, pk_path = d / f"{name}.key", d / f"{name}.pub"
    if sk_path.exists() and pk_path.exists():
        signer = MLDSASigner(_read_hex(sk_path), _read_hex(pk_path))
        signer.key_dir = d
        return signer
    if sk_path.exists() or pk_path.exists():
        raise ValueError(f"{d} holds only half of a key pair; refusing to overwrite it")
    d.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(d, 0o700)
    pk, sk = ml_dsa_65.generate_keypair()
    fd = os.open(sk_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(bytes(sk).hex())
    pk_path.write_text(bytes(pk).hex(), encoding="ascii")
    signer = MLDSASigner(bytes(sk), bytes(pk))
    signer.key_dir = d
    return signer
