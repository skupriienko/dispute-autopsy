"""Integration tests for CLI, MCP 2026-07-28 stdio server, and offline license guard."""

from __future__ import annotations

import datetime as dt
import io
import json
from pathlib import Path

from dispute_leak_autopsy.cli import main as cli_main
from dispute_leak_autopsy.engine import run_revenue_leak_autopsy
from dispute_leak_autopsy.license_guard import check_license_status, create_license_key
from dispute_leak_autopsy.mcp_server import MCP_PROTOCOL_VERSION, serve_stdio
from tests.unit.test_dla_rules import SAMPLE_LEDGER, VALID_CE3_PAYLOAD


def test_integration_cli_end_to_end(tmp_path: Path) -> None:
    ce3_file = tmp_path / "ce3.json"
    ce3_file.write_text(json.dumps(VALID_CE3_PAYLOAD), encoding="utf-8")
    assert cli_main(["assemble-ce3", str(ce3_file), "--format", "json"]) == 0

    ledger_file = tmp_path / "ledger.json"
    ledger_file.write_text(json.dumps(SAMPLE_LEDGER), encoding="utf-8")
    assert cli_main(["autopsy", str(ledger_file), "--format", "json"]) == 0

    report = run_revenue_leak_autopsy(SAMPLE_LEDGER)
    assert cli_main(["verify-receipt", str(ledger_file), report.receipt_sha256]) == 0


def test_integration_mcp_stdio_2026_07_28() -> None:
    requests = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": MCP_PROTOCOL_VERSION},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "assemble_ce3_evidence",
                "arguments": VALID_CE3_PAYLOAD,
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "run_revenue_leak_autopsy",
                "arguments": SAMPLE_LEDGER,
            },
        },
    ]
    stdin_buf = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout_buf = io.StringIO()
    assert serve_stdio(stdin=stdin_buf, stdout=stdout_buf) == 0

    lines = [json.loads(line) for line in stdout_buf.getvalue().splitlines() if line.strip()]
    assert len(lines) == 5
    assert lines[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert len(lines[2]["result"]["tools"]) >= 4
    assert json.loads(lines[3]["result"]["content"][0]["text"])["eligible"] is True
    assert json.loads(lines[4]["result"]["content"][0]["text"])["leak_count"] == 6


def test_integration_offline_hmac_license_guard(tmp_path: Path) -> None:
    comm = check_license_status(employees=25, arr_usd=500_000, license_path=tmp_path / "no.key")
    assert comm.licensed is True
    assert comm.tier == "community"

    req_ent = check_license_status(
        employees=250, arr_usd=500_000, license_path=tmp_path / "no.key"
    )
    assert req_ent.licensed is False
    assert req_ent.tier == "enterprise_required"

    key = create_license_key("SaaS Billing Co", "2028-12-31", seats=300)
    lic_file = tmp_path / "license.key"
    lic_file.write_text(key, encoding="utf-8")
    ent = check_license_status(
        license_path=lic_file, employees=300, arr_usd=20_000_000, today=dt.date(2026, 6, 1)
    )
    assert ent.licensed is True
    assert ent.tier == "enterprise"
