# dispute-leak-autopsy

Deterministic **Visa Compelling Evidence 3.0 (CE 3.0)** / Stripe / Adyen chargeback evidence assembler and **Subscription Revenue-Leak Autopsy Engine**.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library.
- **Visa CE 3.0 Assembler**: Validates 10.4 eligibility, 120-365 day prior transaction window, `>=2` undisputed historical transactions, and `>=2` footprint matches (including `ip_address` or `device_id`).
- **Subscription Revenue-Leak Autopsy**: Detects failed dunning, expired cards, involuntary churn, duplicate/over-refunds, and tax/FX settlement mismatches.
- **Canonical SHA-256 Audit Receipt**: Deterministic receipt generation and verification.
- **MCP 2026-07-28 Stdio Server**: 4 MiB payload guard, `initialize`, `ping`, `tools/list`, and `tools/call`.
- **Offline Commercial License Guard**: Free for `<200` employees and `<$10M` ARR; offline HMAC-SHA256 key for enterprise.

## Quick Start

```bash
PYTHONPATH=src python3 -m dispute_leak_autopsy.cli autopsy ledger.json
PYTHONPATH=src python3 -m dispute_leak_autopsy.mcp_server
PYTHONPATH=src pytest -W error
```

## License

Dual-licensed under Apache-2.0 (`LICENSE`) and Commercial Enterprise Terms (`LICENSE-COMMERCIAL.md`).
