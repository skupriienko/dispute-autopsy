# `dispute-autopsy` Specification (v0.1.1)

## Overview

Stop losing winnable Visa CE 3.0 chargebacks and silent subscription revenue leaks. Assembles deterministic CE 3.0 evidence bundles and audits Stripe/Adyen ledger leakage.

## Problem Statement

Merchants forfeit 30-50% of recoverable fraud disputes when they miss Visa Compelling Evidence 3.0 historical-footprint matching or fail to spot silent retry/dunning leaks in payment ledgers. Manual evidence assembly takes hours per case.

## Public Python API (`dispute_autopsy`)

- `AutopsyReport`
- `CE3EvidenceBundle`
- `CE3MatchDetail`
- `LeakCategory`
- `LeakFinding`
- `LicenseStatus`
- `Severity`
- `TransactionFootprint`
- `__version__`
- `assemble_ce3_evidence`
- `check_license_status`
- `create_license_key`
- `run_revenue_leak_autopsy`
- `verify_autopsy_receipt`

## CLI Interface

Primary entrypoint: `dispute-autopsy`

Subcommands:

- `assemble-ce3`
- `autopsy`
- `verify-receipt`
- `license`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `dispute-autopsy-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.
