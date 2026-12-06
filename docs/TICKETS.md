# Signed change tickets (verifiable triage, part 2)

The Critic clears a "scary" change when an approved ticket covers it. Without signatures it believes any row in the
tickets sheet, so one forged or edited row is enough to clear an attack. With signed tickets, the ticket issuer
signs every ticket with ML-DSA-65 (FIPS 204), and the Critic only trusts tickets whose signature checks out against
an issuer key the site trusts. Signing needs the optional `verify` extra (`pip install cyberarena[verify]`).

## Set it up

```bash
cyberarena tickets keygen --key-dir issuer-keys            # once, on the ticket issuer's side
cyberarena tickets sign   --tickets tickets.xlsx --key-dir issuer-keys --out tickets-signed.csv
cyberarena tickets verify --tickets tickets-signed.csv --pubkey issuer-keys   # exit 1 if any ticket was changed
```

`sign` writes a copy of the sheet with two extra columns, `signature` and `signed_by`. In a real plant this step
belongs in the ticket system's export, run by whoever owns the issuer key, never by the people whose changes the
tickets approve. `issuer-keys/ticket-issuer.key` stays with the issuer; only `ticket-issuer.pub` is shared.

Then tell the site which issuer keys to trust (paths relative to the site YAML, or the key in hex):

```yaml
ticket_signatures:
  policy: warn              # off | warn | require
  trusted_keys:
    - keys/ticket-issuer.pub
```

Without a `ticket_signatures` section nothing changes: existing sites and the frozen benchmark behave exactly as
before (checked: identical results on all 160 benchmark cases).

## What the policy does

| ticket | `off` | `warn` (recommended start) | `require` |
|---|---|---|---|
| signed by a trusted key, unchanged | used | used, report says "signature verified" | used |
| not signed | used | used, report says "NOT signed" | ignored (counts as no ticket) |
| signed, but no trusted key configured | used | used, flagged | config error |
| signature does not match its fields | used | **ignored + evidence of tampering** | **ignored + evidence of tampering** |
| signed by an untrusted key | used | **ignored + evidence of tampering** | **ignored + evidence of tampering** |

* The signature covers every field the Critic uses: ticket id, asset, assignee, requester, approver, window, change
  type, status, description and approved values, after parsing. Reformatting a cell (`temp_sp=74` vs
  `{"temp_sp": 74.0}`) keeps the signature valid; changing what it means breaks it.
* An ignored ticket no longer counts for the maintenance, authorisation or change-scope checks.
* A broken or foreign signature adds the evidence item `ticket_signature_invalid` (weight +1.0, hand-set like every
  other weight). An unsigned ticket ignored under `require` adds `ticket_unsigned_ignored` (weight 0, an explanation
  only), so the verdict is exactly what it would be with no ticket at all.
* Each report gets a **Ticket signatures** section: the policy, the trusted key ids, and which tickets were ignored.

On the example data, editing one field of the signed ticket (the requester) turns the planned temperature change
from "No incident" into "Security incident" under `warn` and `require`. An unsigned ticket under `require` gives the
same result as having no ticket: here that is still "No incident" (confidence 0.57, just under 0.6), because the
engineer is authorised for that PLC by role. `require` removes the ticket's vouching; it does not by itself make the
alert an incident.

## Limits (state these in the paper)

* A signature shows who issued a ticket and that it has not changed since. It does not show the change was wise or
  that the issuer was not fooled.
* Whoever holds the issuer key can sign forged tickets. Protect it like any signing key.
* Most plants do not sign tickets today, so `warn` adds a check without blocking work; `require` only makes sense
  once every ticket is signed.
* Tickets are signed at a point in time: a ticket whose status later changes must be re-signed by the issuer.
* The simulated range and the benchmark do not sign tickets yet. Forged-ticket scenarios belong in a new benchmark
  version, reported separately from the frozen results.
