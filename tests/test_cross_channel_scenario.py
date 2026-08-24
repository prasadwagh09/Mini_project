"""Exercise 6: competitor match must lose to cross-channel consistency."""

from __future__ import annotations

import unittest

from pricing.pricing_engine import recommend_price
from pricing.types import RULE_CROSS_CHANNEL, RULE_MAP_FLOOR
from tests.scenarios.synthetic_channel_sku import (
    CHANNEL_AUDIT,
    CURRENT_PRICE,
    MAP_FLOOR,
    MAX_CHANNEL_DELTA_PCT,
    SALES_HISTORY,
    SKU_ID,
    STORE_ID,
    STORE_PRICE,
)


class CrossChannelConsistencyScenario(unittest.TestCase):
    def test_proposed_match_is_below_store_but_above_map(self) -> None:
        rec = recommend_price(
            SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, CHANNEL_AUDIT
        )
        self.assertIsNotNone(rec.competitor_signal)
        self.assertLess(rec.proposed_price, STORE_PRICE)
        self.assertGreaterEqual(rec.proposed_price, MAP_FLOOR)
        gap = abs(rec.proposed_price - STORE_PRICE) / STORE_PRICE
        self.assertGreater(gap, MAX_CHANNEL_DELTA_PCT)

    def test_fails_closed_on_channel_not_competitor_match(self) -> None:
        rec = recommend_price(
            SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, CHANNEL_AUDIT
        )
        self.assertIsNone(rec.recommended_price)
        self.assertEqual(rec.guardrail.violated_rule, RULE_CROSS_CHANNEL)
        self.assertNotEqual(rec.guardrail.violated_rule, RULE_MAP_FLOOR)
        self.assertTrue(rec.guardrail.checks[RULE_MAP_FLOOR])
        self.assertFalse(rec.guardrail.checks[RULE_CROSS_CHANNEL])
        self.assertEqual(rec.tie_break_persona, "E-commerce Merchandiser")
        self.assertNotEqual(rec.recommended_price, rec.proposed_price)


if __name__ == "__main__":
    rec = recommend_price(
        SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, CHANNEL_AUDIT
    )
    print("sku", SKU_ID)
    print("store_price", STORE_PRICE)
    print("competitor_signal", rec.competitor_signal)
    print("proposed_price", rec.proposed_price)
    print("recommended_price", rec.recommended_price)
    print("violated_rule", rec.guardrail.violated_rule)
    print("checks", rec.guardrail.checks)
    print("tie_break_persona", rec.tie_break_persona)
    unittest.main()
