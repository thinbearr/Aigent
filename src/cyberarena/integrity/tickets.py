"""Signed change tickets: the Critic only trusts a ticket that the real ticket issuer signed.

The Critic clears "scary" changes that match an approved ticket. Without signatures it believes any row in the
tickets sheet, so one forged or edited row is enough to clear an attack. Here the ticket issuer (in a real plant,
the ticket system's export step) signs each ticket's fields with ML-DSA-65, and the site config lists the issuer
public keys to trust:

    ticket_signatures:
      policy: warn                  # off | warn | require   (no section at all = off)
      trusted_keys:                 # issuer public key files, relative to the site YAML
        - keys/ticket-issuer.pub

What each policy does with each ticket:

    status          meaning                                        off    warn               require
    valid           signed by a trusted key, fields unchanged      use    use                use
    unsigned        no signature                                   use    use, flag it       ignore
    unchecked       signed, but no trusted key is configured       use    use, flag it       (config error)
    invalid         signature does not match the fields            use    ignore + evidence  ignore + evidence
    untrusted_key   signed by a key that is not trusted            use    ignore + evidence  ignore + evidence

A ticket that is ignored simply does not count for the maintenance, authorisation and scope checks. A broken or
foreign signature is also evidence of tampering. Limits: a signature shows who issued the ticket and that it was
not changed since; it does not show the change was a good idea, and a stolen issuer key signs forgeries too.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import keys
from .log import canonical

POLICIES = ("off", "warn", "require")
PREFIX = b"cyberarena-ticket/v1|"
REJECT = {"off": set(), "warn": {"invalid", "untrusted_key"}, "require": {"invalid", "untrusted_key", "unsigned", "unchecked"}}
TAMPER = {"invalid", "untrusted_key"}
ISSUER_KEY = "ticket-issuer"


def ticket_message(t) -> bytes:
    """The exact bytes an issuer signs: every field the Critic relies on, after parsing (so CSV formatting does not
    matter, but any change of meaning does)."""
    body = dict(id=t.id, asset=t.asset, assigned_to=t.assigned_to, requested_by=t.requested_by, approved_by=t.approved_by,
                start=t.start.isoformat(), end=t.end.isoformat(), change_type=t.change_type, status=t.status,
                description=t.description, approved={k: float(v) for k, v in sorted(t.approved.items())})
    return PREFIX + canonical(body)


def sign_ticket(t, signer) -> None:
    t.signature, t.signed_by = signer.sign(ticket_message(t)).hex(), signer.key_id


@dataclass
class TicketPolicy:
    policy: str = "off"
    trusted: dict[str, bytes] = field(default_factory=dict)     # key id -> public key

    @property
    def active(self) -> bool:
        return self.policy != "off"

    @classmethod
    def from_site(cls, site) -> "TicketPolicy":
        cfg = (site.raw or {}).get("ticket_signatures")
        if not cfg:
            return cls()
        policy = str(cfg.get("policy", "warn")).lower()
        if policy not in POLICIES:
            raise ValueError(f"ticket_signatures.policy must be one of {POLICIES}, not {policy!r}")
        trusted = {}
        for k in cfg.get("trusted_keys") or []:
            k = str(k).strip()
            if len(k) == 2 * keys.PUBLIC_KEY_SIZE and all(c in "0123456789abcdefABCDEF" for c in k):
                pk = bytes.fromhex(k)
            else:
                p = Path(k)
                if not p.is_absolute() and site.base_dir is not None:
                    p = site.base_dir / p
                pk = keys.load_public_key(p, ISSUER_KEY)
            trusted[keys.key_id(pk)] = pk
        if policy == "require" and not trusted:
            raise ValueError("ticket_signatures.policy 'require' needs at least one trusted_keys entry")
        return cls(policy, trusted)


def check(t, pol: TicketPolicy) -> str:
    if not t.signature:
        return "unsigned"
    if not pol.trusted:
        return "unchecked"
    pk = pol.trusted.get(t.signed_by)
    if pk is None:
        return "untrusted_key"
    try:
        sig = bytes.fromhex(t.signature)
    except ValueError:
        return "invalid"
    return "valid" if keys.verify(pk, ticket_message(t), sig) else "invalid"


def enforce(site, store) -> TicketPolicy:
    """Apply the site's signature policy to every ticket in the store, once. Without a `ticket_signatures` section
    this does nothing, so existing sites and the frozen benchmark behave exactly as before."""
    if store.policy is not None:
        return store.policy
    pol = TicketPolicy.from_site(site)
    store.policy = pol
    if pol.active:
        for t in store.tickets:
            t.sig_status = check(t, pol)
            t.rejected = f"signature {t.sig_status.replace('_', ' ')}" if t.sig_status in REJECT[pol.policy] else ""
    return pol


def summary(store) -> dict | None:
    """For the report: the policy and what it decided about each ticket."""
    pol = store.policy
    if pol is None or not pol.active:
        return None
    counts: dict[str, int] = {}
    for t in store.tickets:
        counts[t.sig_status] = counts.get(t.sig_status, 0) + 1
    return dict(policy=pol.policy, trusted_keys=sorted(pol.trusted), counts=counts,
                rejected=[dict(ticket=t.id, asset=t.asset, reason=t.rejected) for t in store.tickets if t.rejected])
