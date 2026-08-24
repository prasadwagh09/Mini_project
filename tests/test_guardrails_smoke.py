"""Smoke-test guardrails with no other stand-ins or engine."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from pricing.guardrails import check_price
from pricing.types import (
    RULE_BRAND_BAND,
    RULE_CROSS_CHANNEL,
    RULE_MAP_FLOOR,
    GuardrailInputs,
)

ROOT = Path(__file__).resolve().parents[1]


class GuardrailsIndependentSmoke(unittest.TestCase):
    def setUp(self) -> None:
        self.inputs = GuardrailInputs(
            sku_id="SKU-100",
            map_floor=40.0,
            brand_band_min=42.0,
            brand_band_max=60.0,
            store_price=50.0,
            max_channel_delta_pct=0.02,
        )

    def test_does_not_import_siblings_or_engine(self) -> None:
        tree = ast.parse((ROOT / "pricing" / "guardrails.py").read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
        self.assertNotIn("pricing.elasticity_model", imported)
        self.assertNotIn("pricing.competitor_feed", imported)
        self.assertNotIn("pricing.pricing_engine", imported)

    def test_pass_inside_all_rules(self) -> None:
        result = check_price(50.0, self.inputs)
        self.assertTrue(result.passed)
        self.assertIsNone(result.violated_rule)
        self.assertTrue(all(result.checks.values()))

    def test_map_named_failure(self) -> None:
        result = check_price(10.0, self.inputs)
        self.assertFalse(result.passed)
        self.assertEqual(result.violated_rule, RULE_MAP_FLOOR)

    def test_brand_band_named_failure(self) -> None:
        result = check_price(41.0, self.inputs)
        self.assertEqual(result.violated_rule, RULE_BRAND_BAND)

    def test_channel_delta_named_failure(self) -> None:
        result = check_price(55.0, self.inputs)
        self.assertEqual(result.violated_rule, RULE_CROSS_CHANNEL)


if __name__ == "__main__":
    unittest.main()
