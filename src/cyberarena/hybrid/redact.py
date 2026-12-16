"""Data minimisation before anything leaves the machine: swap IP addresses and user names for stable placeholders, and map them back afterwards.

The LLM is sent structured evidence, never raw logs, and with `standard` redaction it never sees a real address or account name.
It still gets what it needs to reason: whether an address is internal or external, and each account's role.
"""
from __future__ import annotations

import ipaddress
import re

_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_RFC1918 = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")]   # NOT is_private: that also covers 203.0.113.0/24 etc.


class Redactor:
    def __init__(self, level: str = "standard", internal_nets=None):
        self.level = level
        self.internal_nets = list(internal_nets) if internal_nets else _RFC1918
        self.fwd: dict[str, str] = {}
        self.back: dict[str, str] = {}
        self._n = {"user": 0, "ip-int": 0, "ip-ext": 0, "host": 0, "ticket": 0}
        self.roles: dict[str, str] = {}

    def _tok(self, real: str, kind: str, label: str) -> str:
        if real not in self.fwd:
            self._n[kind] += 1
            t = f"{label}-{self._n[kind]}"
            self.fwd[real], self.back[t] = t, real
        return self.fwd[real]

    def learn(self, users=(), roles: dict | None = None, hosts=(), tickets=()):
        """Register identifiers up front so they are masked even where they appear without context."""
        if self.level == "off":
            return
        for u in sorted({u for u in users if u}, key=len, reverse=True):
            t = self._tok(u, "user", "user")
            if roles and u in roles:
                self.roles[t] = roles[u]
        if self.level == "strict":
            for h in {h for h in hosts if h}:
                self._tok(h, "host", "host")
            for k in {k for k in tickets if k}:
                self._tok(k, "ticket", "ticket")

    def mask(self, text) -> str:
        if text is None or self.level == "off":
            return "" if text is None else str(text)
        s = str(text)

        def ip(m):
            raw = m.group(0)
            try:
                a = ipaddress.ip_address(raw)
            except ValueError:
                return raw
            inside = any(a in n for n in self.internal_nets)
            return self._tok(raw, "ip-int" if inside else "ip-ext", "internal-ip" if inside else "external-ip")
        s = _IP.sub(ip, s)
        for real in sorted(self.fwd, key=len, reverse=True):          # longest first so "s.iyer2" is not clipped by "s.iyer"
            if not _IP.fullmatch(real):
                s = re.sub(rf"(?<![\w.-]){re.escape(real)}(?![\w-])", self.fwd[real], s)
        return s

    def restore(self, text: str) -> str:
        if not text or self.level == "off":
            return text or ""
        out = text
        for t in sorted(self.back, key=len, reverse=True):
            out = re.sub(rf"(?<![\w-]){re.escape(t)}(?![\w-])", self.back[t], out)
        return out
