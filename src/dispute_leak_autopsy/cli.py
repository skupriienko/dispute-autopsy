"""CLI entrypoint for dispute-leak-autopsy."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .engine import (
    assemble_ce3_evidence,
    run_revenue_leak_autopsy,
    verify_autopsy_receipt,
)
from .license_guard import check_license_status


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dispute-leak-autopsy",
        description="Visa CE 3.0 Chargeback Assembler & Subscription Revenue-Leak Autopsy Engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ce3 = sub.add_parser("assemble-ce3", help="Assemble Visa CE 3.0 evidence bundle")
    p_ce3.add_argument("json_file", type=Path)
    p_ce3.add_argument("--format", choices=["json", "text"], default="json")

    p_aut = sub.add_parser("autopsy", help="Run subscription revenue-leak autopsy")
    p_aut.add_argument("json_file", type=Path)
    p_aut.add_argument("--format", choices=["json", "text"], default="json")

    p_rec = sub.add_parser("verify-receipt", help="Verify canonical SHA-256 autopsy receipt")
    p_rec.add_argument("json_file", type=Path)
    p_rec.add_argument("sha256")

    p_lic = sub.add_parser("license", help="Check offline commercial/community license status")
    p_lic.add_argument("--license-key", default=None)
    p_lic.add_argument("--employees", type=int, default=None)
    p_lic.add_argument("--arr-usd", type=int, default=None)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run CLI and return POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "assemble-ce3":
        path: Path = args.json_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        payload = json.loads(path.read_text(encoding="utf-8"))
        bundle = assemble_ce3_evidence(payload)
        if args.format == "json":
            print(json.dumps(bundle.to_dict(), indent=2))
        else:
            status = "ELIGIBLE" if bundle.eligible else "INELIGIBLE"
            print(
                f"{status} matches={len(bundle.qualifying_matches)} "
                f"receipt={bundle.receipt_sha256}"
            )
        return 0 if bundle.eligible else 1

    if args.command == "autopsy":
        path = args.json_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        ledger = json.loads(path.read_text(encoding="utf-8"))
        report = run_revenue_leak_autopsy(ledger)
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(
                f"leaks={report.leak_count} recoverable_cents={report.total_recoverable_cents} "
                f"receipt={report.receipt_sha256}"
            )
            for finding in report.findings:
                print(
                    f"  - [{finding.severity.value}] {finding.rule_id} "
                    f"({finding.record_id}): {finding.message}"
                )
        return 0

    if args.command == "verify-receipt":
        path = args.json_file
        if not path.is_file():
            print(json.dumps({"error": f"File not found: {path}"}), file=sys.stderr)
            return 2
        ledger = json.loads(path.read_text(encoding="utf-8"))
        matched = verify_autopsy_receipt(ledger, args.sha256)
        print(json.dumps({"matched": matched, "expected": args.sha256}))
        return 0 if matched else 1

    if args.command == "license":
        lic = check_license_status(
            license_key=args.license_key,
            employees=args.employees,
            arr_usd=args.arr_usd,
        )
        print(json.dumps(lic.to_dict(), indent=2))
        return 0 if lic.licensed else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
