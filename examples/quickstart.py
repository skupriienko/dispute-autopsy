"""Quickstart example for dispute-autopsy."""

from dispute_autopsy import run_revenue_leak_autopsy


def main() -> None:
    ledger = {
        "currency": "USD",
        "charges": [
            {"id": "ch_1", "amount_cents": 4900, "status": "succeeded", "subscription_id": "sub_1"},
        ],
        "disputes": [
            {"id": "dp_1", "charge_id": "ch_1", "amount_cents": 4900, "reason": "fraudulent", "status": "needs_response"},
        ],
    }
    report = run_revenue_leak_autopsy(ledger)
    print(f"Findings: {len(report.findings)} | Report: {report.to_dict()}")


if __name__ == "__main__":
    main()
