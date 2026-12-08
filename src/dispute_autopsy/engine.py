"""Deterministic Visa CE 3.0 assembler and subscription revenue-leak autopsy engine."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from typing import Any

from .models import (
    AutopsyReport,
    CE3EvidenceBundle,
    CE3MatchDetail,
    LeakCategory,
    LeakFinding,
    Severity,
    TransactionFootprint,
)

RULE_ENGINE_VERSION = "1.0.0"

RULES_EVALUATED: tuple[str, ...] = (
    "CE3-ELIG-01",
    "CE3-MATCH-02",
    "LEAK-DUN-03",
    "LEAK-EXP-04",
    "LEAK-DUP-05",
    "LEAK-TAXFX-06",
    "AUDIT-SHA-07",
)

CE3_MIN_DAYS = 120
CE3_MAX_DAYS = 365
CE3_ELIGIBLE_REASONS: frozenset[str] = frozenset({"10.4", "fraudulent", "Fraud"})
CE3_FOOTPRINT_ATTRS: tuple[str, ...] = (
    "ip_address",
    "device_id",
    "account_id",
    "shipping_address",
)


def _sha256_canonical(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _parse_footprint(raw: dict[str, Any]) -> TransactionFootprint:
    return TransactionFootprint(
        tx_id=str(raw.get("tx_id", "")),
        tx_date=str(raw.get("tx_date", "")),
        amount_cents=int(raw.get("amount_cents", 0)),
        currency=str(raw.get("currency", "USD")).upper(),
        payment_method_id=str(raw.get("payment_method_id", "")),
        ip_address=str(raw["ip_address"]) if raw.get("ip_address") else None,
        device_id=str(raw["device_id"]) if raw.get("device_id") else None,
        account_id=str(raw["account_id"]) if raw.get("account_id") else None,
        shipping_address=str(raw["shipping_address"]) if raw.get("shipping_address") else None,
        undisputed=bool(raw.get("undisputed", True)),
    )


def assemble_ce3_evidence(payload: dict[str, Any]) -> CE3EvidenceBundle:
    """Assemble Visa Compelling Evidence 3.0 (CE 3.0) package from dispute + prior history."""
    provider = str(payload.get("provider", "stripe")).lower()
    reason_code = str(payload.get("reason_code", ""))
    dispute_raw = payload.get("disputed_transaction")
    history_raw = payload.get("prior_transactions", [])

    if not isinstance(dispute_raw, dict):
        receipt = _sha256_canonical({"error": "missing_disputed_transaction"})
        return CE3EvidenceBundle(
            eligible=False,
            provider=provider,
            reason_code=reason_code,
            disputed_tx_id="",
            qualifying_matches=(),
            reasons=("Missing disputed_transaction object",),
            receipt_sha256=receipt,
        )

    dispute = _parse_footprint(dispute_raw)
    reasons: list[str] = []

    if reason_code not in CE3_ELIGIBLE_REASONS:
        reasons.append(
            f"Reason code '{reason_code}' is not CE 3.0 eligible (requires Visa 10.4 / Fraud)"
        )

    try:
        dispute_dt = dt.date.fromisoformat(dispute.tx_date[:10])
    except ValueError:
        reasons.append(f"Invalid disputed transaction date '{dispute.tx_date}'")
        dispute_dt = dt.date(1970, 1, 1)

    qualifying: list[CE3MatchDetail] = []
    if isinstance(history_raw, list):
        for item in history_raw:
            if not isinstance(item, dict):
                continue
            hist = _parse_footprint(item)
            if not hist.undisputed:
                continue
            if hist.payment_method_id != dispute.payment_method_id:
                continue
            try:
                hist_dt = dt.date.fromisoformat(hist.tx_date[:10])
            except ValueError:
                continue
            delta_days = (dispute_dt - hist_dt).days
            if not (CE3_MIN_DAYS <= delta_days <= CE3_MAX_DAYS):
                continue

            matched_attrs: list[str] = []
            for attr in CE3_FOOTPRINT_ATTRS:
                d_val = getattr(dispute, attr)
                h_val = getattr(hist, attr)
                if d_val is not None and h_val is not None and d_val == h_val:
                    matched_attrs.append(attr)

            has_anchor = "ip_address" in matched_attrs or "device_id" in matched_attrs
            if len(matched_attrs) >= 2 and has_anchor:
                qualifying.append(
                    CE3MatchDetail(
                        tx_id=hist.tx_id,
                        tx_date=hist.tx_date,
                        days_before_dispute=delta_days,
                        matched_attributes=tuple(matched_attrs),
                    )
                )

    if len(qualifying) < 2:
        reasons.append(
            f"Visa CE 3.0 requires >=2 qualifying prior undisputed transactions (120-365 days, "
            f">=2 matching attributes including ip_address/device_id); found {len(qualifying)}"
        )

    eligible = len(reasons) == 0 and len(qualifying) >= 2
    receipt = _sha256_canonical(
        {
            "engine_version": RULE_ENGINE_VERSION,
            "provider": provider,
            "reason_code": reason_code,
            "disputed_tx_id": dispute.tx_id,
            "eligible": eligible,
            "qualifying_matches": [m.to_dict() for m in qualifying],
        }
    )
    return CE3EvidenceBundle(
        eligible=eligible,
        provider=provider,
        reason_code=reason_code,
        disputed_tx_id=dispute.tx_id,
        qualifying_matches=tuple(qualifying),
        reasons=tuple(reasons),
        receipt_sha256=receipt,
    )


def run_revenue_leak_autopsy(ledger: dict[str, Any]) -> AutopsyReport:
    """Run deterministic subscription revenue-leak autopsy across invoices, refunds & FX."""
    findings: list[LeakFinding] = []
    breakdown: dict[str, int] = {cat.value: 0 for cat in LeakCategory}
    inspected = 0

    invoices = ledger.get("invoices", [])
    if isinstance(invoices, list):
        for inv in invoices:
            if not isinstance(inv, dict):
                continue
            inspected += 1
            inv_id = str(inv.get("invoice_id", f"inv-{inspected}"))
            status = str(inv.get("status", "")).lower()
            currency = str(inv.get("currency", "USD")).upper()
            amount_cents = int(inv.get("amount_cents", 0))
            dunning_attempts = int(inv.get("dunning_attempts", 0))
            failure_code = str(inv.get("failure_code", "")).lower()
            updater_attempted = bool(inv.get("account_updater_attempted", False))
            canceled_involuntary = bool(inv.get("involuntary_churn", False))

            # LEAK-DUN-03: Failed dunning & involuntary churn
            if status in {"past_due", "unpaid", "open"} and dunning_attempts < 3:
                findings.append(
                    LeakFinding(
                        rule_id="LEAK-DUN-03",
                        category=LeakCategory.FAILED_DUNNING,
                        severity=Severity.ERROR,
                        record_id=inv_id,
                        recoverable_cents=max(0, amount_cents),
                        currency=currency,
                        message=(
                            f"Invoice {inv_id} unpaid with only {dunning_attempts} dunning attempts"
                        ),
                    )
                )
                breakdown[LeakCategory.FAILED_DUNNING.value] += max(0, amount_cents)

            if canceled_involuntary and dunning_attempts < 4:
                findings.append(
                    LeakFinding(
                        rule_id="LEAK-DUN-03",
                        category=LeakCategory.INVOLUNTARY_CHURN,
                        severity=Severity.WARNING,
                        record_id=inv_id,
                        recoverable_cents=max(0, amount_cents),
                        currency=currency,
                        message=f"Subscription for {inv_id} churned involuntarily before 4 retries",
                    )
                )
                breakdown[LeakCategory.INVOLUNTARY_CHURN.value] += max(0, amount_cents)

            # LEAK-EXP-04: Expired card without account updater / network token
            if failure_code == "expired_card" and not updater_attempted:
                findings.append(
                    LeakFinding(
                        rule_id="LEAK-EXP-04",
                        category=LeakCategory.EXPIRED_CARD,
                        severity=Severity.ERROR,
                        record_id=inv_id,
                        recoverable_cents=max(0, amount_cents),
                        currency=currency,
                        message=(
                            f"Expired card failure on {inv_id} without Network Token/Updater retry"
                        ),
                    )
                )
                breakdown[LeakCategory.EXPIRED_CARD.value] += max(0, amount_cents)

            # LEAK-TAXFX-06: Tax arithmetic & FX settlement check
            if "subtotal_cents" in inv and "tax_cents" in inv:
                subtotal = int(inv["subtotal_cents"])
                tax = int(inv["tax_cents"])
                discount = int(inv.get("discount_cents", 0))
                expected_total = subtotal + tax - discount
                if abs(expected_total - amount_cents) > 2:
                    delta = abs(expected_total - amount_cents)
                    findings.append(
                        LeakFinding(
                            rule_id="LEAK-TAXFX-06",
                            category=LeakCategory.TAX_FX_MISMATCH,
                            severity=Severity.ERROR,
                            record_id=inv_id,
                            recoverable_cents=delta,
                            currency=currency,
                            message=(
                                f"Invoice {inv_id} tax arithmetic mismatch: "
                                f"expected {expected_total}, got {amount_cents}"
                            ),
                        )
                    )
                    breakdown[LeakCategory.TAX_FX_MISMATCH.value] += delta

            if "expected_settled_cents" in inv and "actual_settled_cents" in inv:
                exp_s = int(inv["expected_settled_cents"])
                act_s = int(inv["actual_settled_cents"])
                if exp_s > 0 and abs(exp_s - act_s) / exp_s > 0.015:
                    loss = max(0, exp_s - act_s)
                    findings.append(
                        LeakFinding(
                            rule_id="LEAK-TAXFX-06",
                            category=LeakCategory.TAX_FX_MISMATCH,
                            severity=Severity.WARNING,
                            record_id=inv_id,
                            recoverable_cents=loss,
                            currency=currency,
                            message=(
                                f"Invoice {inv_id} FX settlement drift: "
                                f"expected {exp_s}, settled {act_s}"
                            ),
                        )
                    )
                    breakdown[LeakCategory.TAX_FX_MISMATCH.value] += loss

    # LEAK-DUP-05: Duplicate or over-refunds
    charges = ledger.get("charges", [])
    if isinstance(charges, list):
        for chg in charges:
            if not isinstance(chg, dict):
                continue
            inspected += 1
            chg_id = str(chg.get("charge_id", f"chg-{inspected}"))
            chg_amt = int(chg.get("amount_cents", 0))
            currency = str(chg.get("currency", "USD")).upper()
            refunds = chg.get("refunds", [])
            if isinstance(refunds, list) and refunds:
                refund_sum = sum(
                    int(r.get("amount_cents", 0)) for r in refunds if isinstance(r, dict)
                )
                if len(refunds) > 1 or refund_sum > chg_amt:
                    over_amt = max(0, refund_sum - chg_amt)
                    findings.append(
                        LeakFinding(
                            rule_id="LEAK-DUP-05",
                            category=LeakCategory.DUPLICATE_REFUND,
                            severity=Severity.ERROR,
                            record_id=chg_id,
                            recoverable_cents=over_amt,
                            currency=currency,
                            message=(
                                f"Charge {chg_id} has {len(refunds)} refunds totaling "
                                f"{refund_sum} vs charge {chg_amt}"
                            ),
                        )
                    )
                    breakdown[LeakCategory.DUPLICATE_REFUND.value] += over_amt

    total_recoverable = sum(f.recoverable_cents for f in findings)
    ordered_findings = tuple(findings)
    receipt = _sha256_canonical(
        {
            "engine_version": RULE_ENGINE_VERSION,
            "total_records_inspected": inspected,
            "total_recoverable_cents": total_recoverable,
            "findings": [f.to_dict() for f in ordered_findings],
        }
    )
    return AutopsyReport(
        total_records_inspected=inspected,
        leak_count=len(ordered_findings),
        total_recoverable_cents=total_recoverable,
        breakdown_by_category=breakdown,
        findings=ordered_findings,
        receipt_sha256=receipt,
        rules_evaluated=RULES_EVALUATED,
    )


def verify_autopsy_receipt(ledger: dict[str, Any], expected_sha256: str) -> bool:
    """Recompute canonical SHA-256 autopsy receipt and compare."""
    cleaned = expected_sha256.strip().lower()
    if len(cleaned) != 64:
        return False
    report = run_revenue_leak_autopsy(ledger)
    return report.receipt_sha256 == cleaned
