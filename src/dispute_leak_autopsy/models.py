"""Data models for dispute-leak-autopsy."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    """Finding severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class LeakCategory(StrEnum):
    """Subscription revenue-leak categories."""

    FAILED_DUNNING = "failed_dunning"
    EXPIRED_CARD = "expired_card"
    INVOLUNTARY_CHURN = "involuntary_churn"
    DUPLICATE_REFUND = "duplicate_refund"
    TAX_FX_MISMATCH = "tax_fx_mismatch"


@dataclass(frozen=True, slots=True)
class TransactionFootprint:
    """Normalized transaction record for Visa CE 3.0 matching."""

    tx_id: str
    tx_date: str
    amount_cents: int
    currency: str
    payment_method_id: str
    ip_address: str | None = None
    device_id: str | None = None
    account_id: str | None = None
    shipping_address: str | None = None
    undisputed: bool = True


@dataclass(frozen=True, slots=True)
class CE3MatchDetail:
    """Qualified historical transaction match for Visa CE 3.0."""

    tx_id: str
    tx_date: str
    days_before_dispute: int
    matched_attributes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Serialize match detail to dictionary."""
        return {
            "tx_id": self.tx_id,
            "tx_date": self.tx_date,
            "days_before_dispute": self.days_before_dispute,
            "matched_attributes": list(self.matched_attributes),
        }


@dataclass(frozen=True, slots=True)
class CE3EvidenceBundle:
    """Assembled Visa Compelling Evidence 3.0 package."""

    eligible: bool
    provider: str
    reason_code: str
    disputed_tx_id: str
    qualifying_matches: tuple[CE3MatchDetail, ...]
    reasons: tuple[str, ...]
    receipt_sha256: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize CE 3.0 bundle to dictionary."""
        return {
            "eligible": self.eligible,
            "provider": self.provider,
            "reason_code": self.reason_code,
            "disputed_tx_id": self.disputed_tx_id,
            "qualifying_match_count": len(self.qualifying_matches),
            "qualifying_matches": [m.to_dict() for m in self.qualifying_matches],
            "reasons": list(self.reasons),
            "receipt_sha256": self.receipt_sha256,
        }


@dataclass(frozen=True, slots=True)
class LeakFinding:
    """Single deterministic revenue-leak finding."""

    rule_id: str
    category: LeakCategory
    severity: Severity
    record_id: str
    recoverable_cents: int
    currency: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize leak finding to dictionary."""
        return {
            "rule_id": self.rule_id,
            "category": self.category.value,
            "severity": self.severity.value,
            "record_id": self.record_id,
            "recoverable_cents": self.recoverable_cents,
            "currency": self.currency,
            "message": self.message,
        }


@dataclass(frozen=True, slots=True)
class AutopsyReport:
    """Complete deterministic subscription revenue-leak autopsy report."""

    total_records_inspected: int
    leak_count: int
    total_recoverable_cents: int
    breakdown_by_category: dict[str, int]
    findings: tuple[LeakFinding, ...] = field(default_factory=tuple)
    receipt_sha256: str = ""
    rules_evaluated: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        """Serialize autopsy report to dictionary."""
        return {
            "total_records_inspected": self.total_records_inspected,
            "leak_count": self.leak_count,
            "total_recoverable_cents": self.total_recoverable_cents,
            "breakdown_by_category": dict(self.breakdown_by_category),
            "rules_evaluated": list(self.rules_evaluated),
            "findings": [f.to_dict() for f in self.findings],
            "receipt_sha256": self.receipt_sha256,
        }
