"""Property-based invariant tests for CE 3.0 window and autopsy determinism."""

from __future__ import annotations

import datetime as dt
import random

from dispute_leak_autopsy.engine import assemble_ce3_evidence, run_revenue_leak_autopsy
from tests.unit.test_dla_rules import SAMPLE_LEDGER, VALID_CE3_PAYLOAD


def test_property_autopsy_receipt_determinism() -> None:
    first = run_revenue_leak_autopsy(SAMPLE_LEDGER)
    for _ in range(10):
        nxt = run_revenue_leak_autopsy(SAMPLE_LEDGER)
        assert nxt.receipt_sha256 == first.receipt_sha256
        assert nxt.total_recoverable_cents == first.total_recoverable_cents


def test_property_ce3_120_to_365_day_window_invariant() -> None:
    dispute_dt = dt.date(2026, 6, 1)
    rng = random.Random(3030)
    for _ in range(20):
        d1 = rng.randint(120, 365)
        d2 = rng.randint(120, 365)
        payload = {
            "provider": "visa",
            "reason_code": "10.4",
            "disputed_transaction": VALID_CE3_PAYLOAD["disputed_transaction"],
            "prior_transactions": [
                {
                    "tx_id": "h1",
                    "tx_date": (dispute_dt - dt.timedelta(days=d1)).isoformat(),
                    "amount_cents": 1000,
                    "currency": "USD",
                    "payment_method_id": "pm_card_abc",
                    "ip_address": "203.0.113.42",
                    "account_id": "acct_77",
                    "undisputed": True,
                },
                {
                    "tx_id": "h2",
                    "tx_date": (dispute_dt - dt.timedelta(days=d2)).isoformat(),
                    "amount_cents": 1000,
                    "currency": "USD",
                    "payment_method_id": "pm_card_abc",
                    "device_id": "dev_9911",
                    "shipping_address": "100 Main St",
                    "undisputed": True,
                },
            ],
        }
        assert assemble_ce3_evidence(payload).eligible is True


def test_property_total_recoverable_equals_sum_of_findings() -> None:
    report = run_revenue_leak_autopsy(SAMPLE_LEDGER)
    assert report.total_recoverable_cents == sum(f.recoverable_cents for f in report.findings)
