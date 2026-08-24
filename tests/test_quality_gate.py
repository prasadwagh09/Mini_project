"""Quality gate: a recommendation is valid only if (a)+(b)+(c) hold."""

from __future__ import annotations

import unittest

from pricing.pricing_engine import recommend_price
from pricing.types import (
    PERSONA_FOR_RULE,
    REQUIRED_GUARDRAIL_RULES,
    RULE_CROSS_CHANNEL,
    RULE_MAP_FLOOR,
    GuardrailInputs,
    GuardrailResult,
    PriceRecommendation,
    SaleObservation,
)
from tests.scenarios.synthetic_channel_sku import (
    CHANNEL_AUDIT,
    CURRENT_PRICE as CHANNEL_CURRENT,
    SALES_HISTORY as CHANNEL_HISTORY,
    SKU_ID as CHANNEL_SKU,
    STORE_ID as CHANNEL_STORE,
)
from tests.scenarios.synthetic_map_sku import (
    CURRENT_PRICE as MAP_CURRENT,
    MAP_AUDIT,
    SALES_HISTORY as MAP_HISTORY,
    SKU_ID as MAP_SKU,
    STORE_ID as MAP_STORE,
)


def _pass_history() -> list[SaleObservation]:
    return [
        SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
        SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
        SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
        SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
    ]


class QualityGate(unittest.TestCase):
    def test_a_every_rule_has_pass_fail_on_pass_and_fail_paths(self) -> None:
        ok = recommend_price(
            "SKU-100",
            "ST-1",
            50.0,
            _pass_history(),
            GuardrailInputs(
                sku_id="SKU-100",
                map_floor=40.0,
                brand_band_min=40.0,
                brand_band_max=70.0,
                store_price=50.0,
                max_channel_delta_pct=0.25,
            ),
        )
        blocked = recommend_price(
            MAP_SKU, MAP_STORE, MAP_CURRENT, MAP_HISTORY, MAP_AUDIT
        )
        for rec in (ok, blocked):
            self.assertEqual(set(rec.guardrail_checks()), set(REQUIRED_GUARDRAIL_RULES))
            self.assertTrue(all(isinstance(v, bool) for v in rec.guardrail_checks().values()))
            self.assertTrue(rec.is_valid())

    def test_b_fails_closed_never_returns_price_on_guardrail_fail(self) -> None:
        rec = recommend_price(
            MAP_SKU, MAP_STORE, MAP_CURRENT, MAP_HISTORY, MAP_AUDIT
        )
        self.assertFalse(rec.guardrail.passed)
        self.assertIsNone(rec.recommended_price)
        self.assertTrue(rec.is_valid())

    def test_c_map_vs_match_traces_to_category_manager(self) -> None:
        rec = recommend_price(
            MAP_SKU, MAP_STORE, MAP_CURRENT, MAP_HISTORY, MAP_AUDIT
        )
        self.assertGreaterEqual(len(rec.failed_rules()), 1)
        self.assertEqual(rec.tie_break_persona, PERSONA_FOR_RULE[RULE_MAP_FLOOR])
        self.assertEqual(rec.tie_break_persona, "Category Manager")
        self.assertIn("Category Manager", rec.rationale)

    def test_c_channel_vs_match_traces_to_merchandiser(self) -> None:
        rec = recommend_price(
            CHANNEL_SKU, CHANNEL_STORE, CHANNEL_CURRENT, CHANNEL_HISTORY, CHANNEL_AUDIT
        )
        self.assertTrue(rec.guardrail.checks[RULE_MAP_FLOOR])
        self.assertFalse(rec.guardrail.checks[RULE_CROSS_CHANNEL])
        self.assertEqual(rec.guardrail.violated_rule, RULE_CROSS_CHANNEL)
        self.assertEqual(rec.tie_break_persona, PERSONA_FOR_RULE[RULE_CROSS_CHANNEL])
        self.assertEqual(rec.tie_break_persona, "E-commerce Merchandiser")
        self.assertIsNone(rec.recommended_price)
        self.assertTrue(rec.is_valid())

    def test_invalid_object_fails_quality_gate(self) -> None:
        elasticity = recommend_price(
            "SKU-100",
            "ST-1",
            50.0,
            _pass_history(),
            GuardrailInputs(
                sku_id="SKU-100",
                map_floor=40.0,
                brand_band_min=40.0,
                brand_band_max=70.0,
                store_price=50.0,
                max_channel_delta_pct=0.25,
            ),
        ).elasticity
        bogus = PriceRecommendation(
            sku_id="X",
            store_id="ST-1",
            current_price=50.0,
            recommended_price=10.0,
            proposed_price=10.0,
            elasticity=elasticity,
            competitor_prices=(),
            competitor_signal=None,
            guardrail_inputs=MAP_AUDIT,
            guardrail=GuardrailResult(
                passed=False,
                violated_rule=RULE_MAP_FLOOR,
                details="below MAP",
                checks={RULE_MAP_FLOOR: False},
            ),
            rationale="ship anyway",
            tie_break_persona=None,
        )
        errors = " ".join(bogus.quality_gate_errors())
        self.assertFalse(bogus.is_valid())
        self.assertIn("(a)", errors)
        self.assertIn("(b)", errors)
        self.assertIn("(c)", errors)
        with self.assertRaises(ValueError):
            bogus._require_quality_gate()
