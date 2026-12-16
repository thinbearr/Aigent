"""Change tickets / work orders / maintenance windows."""
from __future__ import annotations

from datetime import datetime, timedelta

from . import version
from .schema import Ticket


class TicketStore:
    def __init__(self, tickets: list[Ticket] | None = None):
        self.tickets = list(tickets or [])
        self.policy = None           # set once by integrity.tickets.enforce (signature policy)

    def rejected_covering(self, assets: list[str], at: datetime) -> list[Ticket]:
        """Tickets for this asset and time that the signature policy refused to trust."""
        return [t for t in self.tickets if t.rejected and t.asset in assets and t.start <= at <= t.end]

    @staticmethod
    def _reaches(t: Ticket, assets: list[str], exact: str | None) -> bool:
        """v3: a ticket that names no change type and lists no values (documentation, review) covers only its own asset;
        it does not extend through the site's asset aliases. Earlier versions let it cover every alias."""
        if t.asset not in assets:
            return False
        if version.v3() and exact and t.change_type == "none" and not t.approved:
            return t.asset == exact
        return True

    def covering(self, assets: list[str], at: datetime, user: str | None = None, exact: str | None = None) -> Ticket | None:
        cands = [t for t in self.tickets if t.valid and self._reaches(t, assets, exact) and t.start <= at <= t.end]
        if version.v1() and user:                      # v1: prefer the ticket assigned to the person acting
            mine = [t for t in cands if t.assigned_to == user]
            if mine:
                return mine[0]
        return cands[0] if cands else None

    def all_covering(self, assets: list[str], at: datetime, user: str | None = None, exact: str | None = None) -> list[Ticket]:
        """Every valid ticket covering the asset and time; the acting user's own tickets first."""
        cands = [t for t in self.tickets if t.valid and self._reaches(t, assets, exact) and t.start <= at <= t.end]
        return sorted(cands, key=lambda t: t.assigned_to != user)

    def held_by(self, user: str, assets: list[str] | None, at: datetime | None, slack_hours: int = 0, exact: str | None = None) -> list[Ticket]:
        """Valid tickets assigned to `user` (for `assets` if given) whose window is whose window covers `at` (plus optional slack)."""
        out = []
        for t in self.tickets:
            if not t.valid or t.assigned_to != user or (assets is not None and not self._reaches(t, assets, exact)):
                continue
            if at is None or (t.start - timedelta(hours=slack_hours) <= at <= t.end + timedelta(hours=slack_hours)):
                out.append(t)
        return out
