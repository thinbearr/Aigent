"""The site's own rules, in plain English, generated from the site configuration (no hand-written policy to fit to a test set).

Used as context for the AI tasks (ticket reader, review note, explainer). A new site gets the same treatment from its own site.yaml:
who is who (accounts and roles), what each role may operate, what needs a ticket, which changes are routine, the engineering limits, and a
glossary of parameter names. Add a `parameters:` section to site.yaml to teach the ticket reader your plant's words (see docs/CONFIG.md).
"""
from __future__ import annotations

DEFAULT_DESCRIPTIONS = {"temp_sp": "temperature target", "conveyor_sp": "conveyor speed target", "pump_speed_sp": "feed pump speed"}


def parameter_glossary(site) -> dict[str, str]:
    """Parameter name -> plain description, from site.yaml `parameters:` plus every parameter that has an engineering limit."""
    out = {}
    declared = (site.raw or {}).get("parameters") or {}
    for name in site.limits:
        lo, hi = site.limits[name]
        out[name] = declared.get(name) or f"{DEFAULT_DESCRIPTIONS.get(name, name)} (engineering limits {lo} to {hi})"
    for name, text in declared.items():
        out.setdefault(name, str(text))
    return out


def site_policy_text(site) -> str:
    L = [f"Site: {site.name}.", ""]
    by_role: dict[str, list[str]] = {}
    for user, a in sorted(site.accounts.items()):
        by_role.setdefault(a.get("role", "unknown"), []).append(user + (" (shared account)" if a.get("shared") else "") + (" (default account)" if a.get("default") else ""))
    L.append("Accounts and roles:")
    for role, users in sorted(by_role.items()):
        ops = sorted(site.roles.get(role, []))
        L.append(f"- {role}: {', '.join(users)}" + (f". May operate: {', '.join(ops)}." if ops else "."))
    if site.ticket_roles:
        L.append(f"- Roles that are authorised ONLY while holding a change ticket: {', '.join(sorted(site.ticket_roles))}.")
    L.append("")
    r = site.routine or {}
    if r.get("operators") and r.get("max_delta") is not None:
        L.append(f"Routine changes that need NO ticket: a setpoint change of at most {r['max_delta']} by {', '.join(r['operators'])}"
                 + (f" from {', '.join(r['sources'])}" if r.get("sources") else "") + ". Anything larger, or by anyone else, needs an approved ticket that covers it.")
    if site.limits:
        L.append("Engineering limits (a value outside these is never acceptable): " + "; ".join(f"{k} {lo} to {hi}" for k, (lo, hi) in site.limits.items()) + ".")
    if site.remote_gateways:
        L.append(f"Remote access comes through {', '.join(sorted(site.remote_gateways))}; remote logins are expected to use a second authentication factor.")
    L.append("A change ticket authorises a named person to make a described change on a named asset inside a time window, up to the stated maximum value. It does not authorise other people, other assets, other kinds of change or larger values.")
    return "\n".join(L)
