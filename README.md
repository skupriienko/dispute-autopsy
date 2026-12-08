# `dispute-autopsy`

![Version](https://img.shields.io/badge/version-0.1.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**Visa CE 3.0 & Chargeback Leak Autopsy** — Stop losing winnable Visa CE 3.0 chargebacks and silent subscription revenue leaks. Assembles deterministic CE 3.0 evidence bundles and audits Stripe/Adyen ledger leakage.

## Why This Exists

Merchants forfeit 30-50% of recoverable fraud disputes when they miss Visa Compelling Evidence 3.0 historical-footprint matching or fail to spot silent retry/dunning leaks in payment ledgers. Manual evidence assembly takes hours per case.

## Quickstart & Verified Examples

Install editable or from source in Python 3.11+:

```bash
pip install -e .
dispute-autopsy license --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`dispute-autopsy-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/dispute_autopsy/__init__.py`: Public Python API (14 exported symbols).
- `src/dispute_autopsy/cli.py`: CLI entrypoint supporting `assemble-ce3, autopsy, verify-receipt, license` subcommands.
- `src/dispute_autopsy/mcp_server.py`: Stdio MCP server entrypoint (`dispute-autopsy-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## When NOT to Use

- **Not a Payment Processor API Client:** Operates on exported transaction footprints and ledgers; it does not submit disputes directly to Visa, Stripe, or Adyen.
- **Not a Legal Arbitration Service:** Produces deterministic evidence bundles and leak diagnostics; card-network rules govern final dispute outcomes.
- **Not a Real-Time Fraud Blocker:** Designed for post-transaction dispute assembly and batch ledger autopsies.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/