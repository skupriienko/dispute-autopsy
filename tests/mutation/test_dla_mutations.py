"""Mutation tests verifying CE 3.0 and leak autopsy rules catch targeted faults."""

from __future__ import annotations

import copy

from dispute_leak_autopsy.engine import assemble_ce3_evidence, run_revenue_leak_autopsy
from tests.unit.test_dla_rules import SAMPLE_LEDGER, VALID_CE3_PAYLOAD


def test_mutation_ce3_wrong_reason_code_ineligible() -> None:
    mutated = copy.deepcopy(VALID_CE3_PAYLOAD)
    mutated["reason_code"] = "13.1"
    bundle = assemble_ce3_evidence(mutated)
    assert bundle.eligible is False


def test_mutation_ce3_missing_ip_or_device_anchor_ineligible() -> None:
    mutated = copy.deepcopy(VALID_CE3_PAYLOAD)
    prior = mutated["prior_transactions"]
    assert isinstance(prior, list)
    prior[0].pop("ip_address", None)
    prior[0]["shipping_address"] = "100 Main St"
    bundle = assemble_ce3_evidence(mutated)
    assert bundle.eligible is False


def test_mutation_ce3_disputed_prior_tx_excluded() -> None:
    mutated = copy.deepcopy(VALID_CE3_PAYLOAD)
    prior = mutated["prior_transactions"]
    assert isinstance(prior, list)
    prior[1]["undisputed"] = False
    bundle = assemble_ce3_evidence(mutated)
    assert bundle.eligible is False


def test_mutation_ce3_outside_120_365_window_excluded() -> None:
    mutated = copy.deepcopy(VALID_CE3_PAYLOAD)
    prior = mutated["prior_transactions"]
    assert isinstance(prior, list)
    prior[0]["tx_date"] = "2026-05-01"  # only 31 days before 2026-06-01
    bundle = assemble_ce3_evidence(mutated)
    assert bundle.eligible is False


def test_mutation_autopsy_detects_each_leak_rule() -> None:
    report = run_revenue_leak_autopsy(SAMPLE_LEDGER)
    rule_ids = {f.rule_id for f in report.findings}
    assert {"LEAK-DUN-03", "LEAK-EXP-04", "LEAK-DUP-05", "LEAK-TAXFX-06"}.issubset(rule_ids)
