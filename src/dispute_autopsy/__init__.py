"""Visa CE 3.0 chargeback evidence assembler & subscription revenue-leak autopsy."""

from __future__ import annotations

from .engine import (
    assemble_ce3_evidence,
    run_revenue_leak_autopsy,
    verify_autopsy_receipt,
)
from .license_guard import LicenseStatus, check_license_status, create_license_key
from .models import (
    AutopsyReport,
    CE3EvidenceBundle,
    CE3MatchDetail,
    LeakCategory,
    LeakFinding,
    Severity,
    TransactionFootprint,
)

__version__ = "0.1.2"

__all__ = [
    "AutopsyReport",
    "CE3EvidenceBundle",
    "CE3MatchDetail",
    "LeakCategory",
    "LeakFinding",
    "LicenseStatus",
    "Severity",
    "TransactionFootprint",
    "__version__",
    "assemble_ce3_evidence",
    "check_license_status",
    "create_license_key",
    "run_revenue_leak_autopsy",
    "verify_autopsy_receipt",
]
