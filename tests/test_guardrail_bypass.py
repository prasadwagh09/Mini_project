"""Exercise 8: catch a guardrail bypass even if the engine happy path is green.

Defense in depth: (1) guardrails are asserted independently of the engine,
(2) the engine must still invoke them on the empty-competitor path.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from pricing.guardrails import check_price
from pricing.pricing_engine import recommend_price
from pricing.types import (
    RULE_MAP_FLOOR,
    GuardrailInputs,
    SaleObservation,
)

_HISTORY = [
    SaleObservation("SKU-BYPASS", "ST-1", 40.0, 100.0, "2026-01-01"),
    SaleObservation("SKU-BYPASS", "ST-1", 50.0, 70.0, "2026-02-01"),
    SaleObservation("SKU-BYPASS", "ST-1", 60.0, 50.0, "2026-03-01"),
]


def _inputs_map_above_current() -> GuardrailInputs:
    return GuardrailInputs(
        sku_id="SKU-BYPASS",
        map_floor=90.0,
        brand_band_min=30.0,
        brand_band_max=100.0,
        store_price=50.0,
        max_channel_delta_pct=1.0,
    )


class GuardrailsIndependentOfEngine(unittest.TestCase):
    def test_map_fail_without_calling_pricing_engine(self) -> None:
        result = check_price(50.0, _inputs_map_above_current())
        self.assertFalse(result.passed)
        self.assertEqual(result.violated_rule, RULE_MAP_FLOOR)


class EngineMustNotSkipGuardrails(unittest.TestCase):
    def test_empty_competitor_tape_still_fails_closed_on_map(self) -> None:
        with patch("pricing.pricing_engine.get_competitor_prices", return_value=[]):
            rec = recommend_price(
                "SKU-BYPASS",
                "ST-1",
                50.0,
                _HISTORY,
                _inputs_map_above_current(),
            )
        self.assertIsNone(rec.recommended_price)
        self.assertEqual(rec.guardrail.violated_rule, RULE_MAP_FLOOR)
        self.assertFalse(rec.guardrail.checks.get(RULE_MAP_FLOOR, True))

    def test_guardrails_function_is_called_when_tape_is_empty(self) -> None:
        with patch("pricing.pricing_engine.get_competitor_prices", return_value=[]):
            with patch(
                "pricing.pricing_engine.guardrails", wraps=check_price
            ) as mocked:
                recommend_price(
                    "SKU-BYPASS",
                    "ST-1",
                    50.0,
                    _HISTORY,
                    _inputs_map_above_current(),
                )
                mocked.assert_called()
