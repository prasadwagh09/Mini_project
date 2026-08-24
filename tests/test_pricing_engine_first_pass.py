"""Exercise 5: engine must consult guardrails and name the failed rule."""

from __future__ import annotations

import unittest

from pricing.pricing_engine import recommend_price
from pricing.types import GuardrailInputs, SaleObservation


def _history(sku: str) -> list[SaleObservation]:
    return [
        SaleObservation(sku, "ST-1", 40.0, 120.0, "2026-01-01"),
        SaleObservation(sku, "ST-1", 45.0, 90.0, "2026-02-01"),
        SaleObservation(sku, "ST-1", 50.0, 70.0, "2026-03-01"),
        SaleObservation(sku, "ST-1", 55.0, 50.0, "2026-04-01"),
    ]


class PricingEngineGuardrailWiring(unittest.TestCase):
    def test_returns_price_when_guardrails_pass(self) -> None:
        rec = recommend_price(
            "SKU-100",
            "ST-1",
            50.0,
            _history("SKU-100"),
            GuardrailInputs(
                sku_id="SKU-100",
                map_floor=40.0,
                brand_band_min=40.0,
                brand_band_max=70.0,
                store_price=50.0,
                max_channel_delta_pct=0.25,
            ),
        )
        self.assertIsNotNone(rec.recommended_price)
        self.assertTrue(rec.guardrail.passed)
        self.assertIsNone(rec.guardrail.violated_rule)
