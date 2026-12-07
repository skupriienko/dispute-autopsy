---
name: dispute-leak-autopsy
description: Visa Compelling Evidence 3.0 (CE 3.0) / Stripe / Adyen Chargeback Evidence Assembler and Subscription Revenue-Leak Autopsy Engine.
---

# dispute-leak-autopsy

Assemble Visa Compelling Evidence 3.0 (CE 3.0) packages for Reason Code 10.4 disputes and run deterministic subscription revenue-leak autopsies (failed dunning, expired cards, involuntary churn, duplicate refunds, tax/FX mismatches) with zero runtime dependencies.

## CLI Usage

```bash
# Assemble Visa CE 3.0 evidence bundle from dispute + history JSON
dispute-leak-autopsy assemble-ce3 dispute.json --format json

# Run subscription revenue-leak autopsy
dispute-leak-autopsy autopsy ledger.json --format json

# Verify canonical SHA-256 audit receipt
dispute-leak-autopsy verify-receipt ledger.json <sha256_hex>

# Start MCP stdio JSON-RPC 2.0 server (protocol 2026-07-28)
dispute-leak-autopsy-mcp
```

## Deterministic Rules

1. `CE3-ELIG-01`: Visa 10.4 eligibility, 120-365 day window, >=2 undisputed prior transactions.
2. `CE3-MATCH-02`: >=2 matching footprint attributes (`ip_address`, `device_id`, `account_id`, `shipping_address`) with >=1 being `ip_address` or `device_id`.
3. `LEAK-DUN-03`: Failed dunning (<3 retries) and involuntary churn revenue leak quantification.
4. `LEAK-EXP-04`: Expired card / unupdated payment method without network token / updater retry.
5. `LEAK-DUP-05`: Duplicate refund or over-refund (`sum(refunds) > charge_amount`) detection.
6. `LEAK-TAXFX-06`: Invoice tax arithmetic (`subtotal + tax - discount == total`) and FX settlement mismatch.
7. `AUDIT-SHA-07`: Deterministic canonical SHA-256 audit receipt generation and verification.

## MCP Tools (`2026-07-28`)

- `assemble_ce3_evidence`: Evaluate Visa CE 3.0 eligibility and build evidence bundle.
- `run_revenue_leak_autopsy`: Detect dunning, expired card, duplicate refund, and tax/FX leaks.
- `verify_audit_receipt`: Recompute and verify canonical SHA-256 receipt for a ledger autopsy.
- `check_license_status`: Inspect offline commercial/community license status.
