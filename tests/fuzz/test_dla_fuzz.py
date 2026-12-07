"""Fuzz tests for CE 3.0 assembler, autopsy engine, and MCP 4 MiB payload guard."""

from __future__ import annotations

from dispute_leak_autopsy.engine import assemble_ce3_evidence, run_revenue_leak_autopsy
from dispute_leak_autopsy.mcp_server import MAX_PAYLOAD_BYTES, handle_raw_line


def test_fuzz_empty_and_malformed_inputs_never_crash() -> None:
    for bad in ({}, {"invoices": "not-a-list", "charges": 123}, {"invoices": [None, "x"]}):
        report = run_revenue_leak_autopsy(bad)  # type: ignore[arg-type]
        assert report.leak_count == 0
        assert len(report.receipt_sha256) == 64

    ce3_bad = assemble_ce3_evidence({"reason_code": "10.4", "disputed_transaction": "bad"})
    assert ce3_bad.eligible is False
    assert len(ce3_bad.receipt_sha256) == 64


def test_fuzz_mcp_oversized_payload_guard() -> None:
    oversized = '{"jsonrpc":"2.0","id":1,"method":"ping","params":{"pad":"' + (
        "A" * (MAX_PAYLOAD_BYTES + 64)
    ) + '"}}'
    resp = handle_raw_line(oversized)
    assert resp is not None
    assert resp["error"]["code"] == -32600
