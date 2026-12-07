"""Unit tests for Visa CE 3.0 assembler and subscription revenue-leak autopsy."""

from __future__ import annotations

from dispute_leak_autopsy.engine import (
    assemble_ce3_evidence,
    run_revenue_leak_autopsy,
    verify_autopsy_receipt,
)

VALID_CE3_PAYLOAD = {
    "provider": "stripe",
    "reason_code": "10.4",
    "disputed_transaction": {
        "tx_id": "ch_dispute_001",
        "tx_date": "2026-06-01",
        "amount_cents": 19900,
        "currency": "USD",
        "payment_method_id": "pm_card_abc",
        "ip_address": "203.0.113.42",
        "device_id": "dev_9911",
        "account_id": "acct_77",
        "shipping_address": "100 Main St",
    },
    "prior_transactions": [
        {
            "tx_id": "ch_hist_1",
            "tx_date": "2026-01-15",
            "amount_cents": 19900,
            "currency": "USD",
            "payment_method_id": "pm_card_abc",
            "ip_address": "203.0.113.42",
            "account_id": "acct_77",
            "undisputed": True,
        },
        {
            "tx_id": "ch_hist_2",
            "tx_date": "2025-10-01",
            "amount_cents": 19900,
            "currency": "USD",
            "payment_method_id": "pm_card_abc",
            "device_id": "dev_9911",
            "shipping_address": "100 Main St",
            "undisputed": True,
        },
    ],
}

SAMPLE_LEDGER = {
    "invoices": [
        {
            "invoice_id": "inv_dun_1",
            "status": "past_due",
            "amount_cents": 4900,
            "currency": "USD",
            "dunning_attempts": 1,
            "involuntary_churn": True,
        },
        {
            "invoice_id": "inv_exp_2",
            "status": "open",
            "amount_cents": 9900,
            "currency": "USD",
            "dunning_attempts": 3,
            "failure_code": "expired_card",
            "account_updater_attempted": False,
        },
        {
            "invoice_id": "inv_tax_3",
            "status": "paid",
            "amount_cents": 10000,
            "subtotal_cents": 9000,
            "tax_cents": 1500,
            "discount_cents": 0,
            "expected_settled_cents": 10000,
            "actual_settled_cents": 9600,
            "currency": "USD",
        },
    ],
    "charges": [
        {
            "charge_id": "ch_dup_1",
            "amount_cents": 5000,
            "currency": "USD",
            "refunds": [{"amount_cents": 5000}, {"amount_cents": 5000}],
        }
    ],
}


def test_ce3_eligible_bundle() -> None:
    bundle = assemble_ce3_evidence(VALID_CE3_PAYLOAD)
    assert bundle.eligible is True
    assert len(bundle.qualifying_matches) == 2
    assert len(bundle.receipt_sha256) == 64


def test_revenue_leak_autopsy_all_categories() -> None:
    report = run_revenue_leak_autopsy(SAMPLE_LEDGER)
    assert report.total_records_inspected == 4
    assert report.leak_count == 6
    assert report.total_recoverable_cents > 0
    assert len(report.receipt_sha256) == 64
    assert verify_autopsy_receipt(SAMPLE_LEDGER, report.receipt_sha256) is True


def test_clean_ledger_has_zero_leaks() -> None:
    clean = {
        "invoices": [
            {
                "invoice_id": "inv_ok",
                "status": "paid",
                "amount_cents": 11000,
                "subtotal_cents": 10000,
                "tax_cents": 1000,
                "discount_cents": 0,
            }
        ],
        "charges": [
            {"charge_id": "ch_ok", "amount_cents": 11000, "refunds": [{"amount_cents": 2000}]}
        ],
    }
    report = run_revenue_leak_autopsy(clean)
    assert report.leak_count == 0
    assert report.total_recoverable_cents == 0
