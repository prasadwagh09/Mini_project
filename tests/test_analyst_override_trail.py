"""Exercise 7: Pricing Analyst override trail — audit-ready recommendation."""

from __future__ import annotations

import unittest

from pricing.pricing_engine import apply_analyst_override, recommend_price
from pricing.types import (
    RULE_BRAND_BAND,
    RULE_CROSS_CHANNEL,
    RULE_MAP_FLOOR,
    GuardrailInputs,
    SaleObservation,
)
from tests.scenarios.synthetic_map_sku import (
    CURRENT_PRICE,
    MAP_AUDIT,
    MAP_FLOOR,
    SALES_HISTORY,
    SKU_ID,
    STORE_ID,
)


def _pass_inputs() -> GuardrailInputs:
    return GuardrailInputs(
        sku_id="SKU-100",
        map_floor=40.0,
        brand_band_min=40.0,
        brand_band_max=70.0,
        store_price=50.0,
        max_channel_delta_pct=0.25,
    )


def _pass_history() -> list[SaleObservation]:
    return [
        SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
        SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
        SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
        SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
    ]


class AnalystOverrideTrail(unittest.TestCase):
    def test_recommendation_exposes_full_audit_pack(self) -> None:
        rec = recommend_price("SKU-100", "ST-1", 50.0, _pass_history(), _pass_inputs())
        self.assertEqual(rec.current_price, 50.0)
        self.assertIsNotNone(rec.recommended_price)
        self.assertIsNotNone(rec.elasticity.coefficient)
        self.assertEqual(rec.elasticity.method, "log_log_ols")
        self.assertGreaterEqual(rec.elasticity.n_observations, 3)
        self.assertTrue(rec.competitor_prices)
        self.assertIsNotNone(rec.competitor_signal)
        checks = rec.guardrail_checks()
        self.assertEqual(
            set(checks),
            {RULE_MAP_FLOOR, RULE_BRAND_BAND, RULE_CROSS_CHANNEL},
        )
        self.assertTrue(all(isinstance(v, bool) for v in checks.values()))
        self.assertTrue(rec.guardrail.passed)
        self.assertIsNone(rec.override)

    def test_blocked_sku_still_shows_inputs_and_each_check(self) -> None:
        rec = recommend_price(SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, MAP_AUDIT)
        self.assertIsNone(rec.recommended_price)
        self.assertLess(rec.proposed_price, MAP_FLOOR)
        self.assertTrue(rec.competitor_prices)
        checks = rec.guardrail_checks()
        self.assertIn(RULE_MAP_FLOOR, checks)
        self.assertFalse(checks[RULE_MAP_FLOOR])
        self.assertEqual(rec.guardrail.violated_rule, RULE_MAP_FLOOR)

    def test_override_within_guardrails_is_accepted(self) -> None:
        rec = recommend_price("SKU-100", "ST-1", 50.0, _pass_history(), _pass_inputs())
        overridden = apply_analyst_override(
            rec, 51.0, analyst_id="PA-1", reason="Hold near store price"
        )
        self.assertEqual(overridden.recommended_price, 51.0)
        self.assertTrue(overridden.override.accepted)
        self.assertEqual(overridden.override.analyst_id, "PA-1")
        self.assertEqual(overridden.elasticity.coefficient, rec.elasticity.coefficient)
        self.assertEqual(overridden.competitor_prices, rec.competitor_prices)
        self.assertTrue(all(overridden.guardrail_checks().values()))

    def test_override_cannot_pass_map(self) -> None:
        rec = recommend_price(SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, MAP_AUDIT)
        overridden = apply_analyst_override(
            rec, 20.0, analyst_id="PA-1", reason="Match competitor anyway"
        )
        self.assertIsNone(overridden.recommended_price)
        self.assertFalse(overridden.override.accepted)
        self.assertEqual(overridden.guardrail.violated_rule, RULE_MAP_FLOOR)
        self.assertEqual(overridden.tie_break_persona, "Category Manager")
        self.assertEqual(overridden.elasticity.coefficient, rec.elasticity.coefficient)
