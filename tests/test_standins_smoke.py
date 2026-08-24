"""Independent smoke tests for UAT-locked stand-ins and editable modules."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from pricing.competitor_feed import get_competitor_prices
from pricing.elasticity_model import estimate_elasticity
from pricing.guardrails import check_price
from pricing.markdown_optimizer import plan_markdowns
from pricing.pricing_engine import recommend_price
from pricing.types import (
    RULE_BRAND_BAND,
    RULE_CROSS_CHANNEL,
    RULE_MAP_FLOOR,
    GuardrailInputs,
    SaleObservation,
)

ROOT = Path(__file__).resolve().parents[1]


def _imports_of(module_file: str) -> set[str]:
    tree = ast.parse((ROOT / "pricing" / module_file).read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
            names.add(node.module)
    return names


class ElasticityModelSmoke(unittest.TestCase):
    def test_log_log_is_negative_when_higher_price_sells_less(self) -> None:
        history = [
            SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
            SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
            SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
            SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
        ]
        estimate = estimate_elasticity(history)
        self.assertEqual(estimate.method, "log_log_ols")
        self.assertLess(estimate.coefficient, 0)

    def test_empty_history_returns_default(self) -> None:
        estimate = estimate_elasticity([])
        self.assertEqual(estimate.method, "default_insufficient_history")
        self.assertEqual(estimate.coefficient, -1.0)


class CompetitorFeedSmoke(unittest.TestCase):
    def test_returns_stable_quotes_for_sku(self) -> None:
        first = get_competitor_prices("SKU-100")
        second = get_competitor_prices("SKU-100")
        self.assertEqual(len(first), 4)
        self.assertEqual(first, second)
        self.assertTrue(all(q.price > 0 for q in first))
        self.assertTrue(all(q.sku_id == "SKU-100" for q in first))


class GuardrailsSmoke(unittest.TestCase):
    def setUp(self) -> None:
        self.inputs = GuardrailInputs(
            sku_id="SKU-100",
            map_floor=40.0,
            brand_band_min=42.0,
            brand_band_max=60.0,
            store_price=50.0,
            max_channel_delta_pct=0.02,
        )

    def test_pass_inside_all_rules(self) -> None:
        result = check_price(50.0, self.inputs)
        self.assertTrue(result.passed)
        self.assertIsNone(result.violated_rule)
        self.assertTrue(all(result.checks.values()))

    def test_map_wins_over_other_failures(self) -> None:
        result = check_price(10.0, self.inputs)
        self.assertFalse(result.passed)
        self.assertEqual(result.violated_rule, RULE_MAP_FLOOR)

    def test_brand_band_named(self) -> None:
        result = check_price(41.0, self.inputs)
        self.assertEqual(result.violated_rule, RULE_BRAND_BAND)

    def test_channel_delta_named(self) -> None:
        result = check_price(55.0, self.inputs)
        self.assertEqual(result.violated_rule, RULE_CROSS_CHANNEL)

    def test_does_not_import_pricing_engine(self) -> None:
        imported = _imports_of("guardrails.py")
        self.assertNotIn("pricing_engine", imported)
        self.assertNotIn("pricing.pricing_engine", imported)


class PricingEngineSmoke(unittest.TestCase):
    def test_fails_closed_below_map_with_named_reason(self) -> None:
        history = [
            SaleObservation("SKU-MAP", "ST-1", 80.0, 40.0, "2026-01-01"),
            SaleObservation("SKU-MAP", "ST-1", 85.0, 30.0, "2026-02-01"),
            SaleObservation("SKU-MAP", "ST-1", 90.0, 22.0, "2026-03-01"),
        ]
        rec = recommend_price(
            "SKU-MAP",
            "ST-1",
            90.0,
            history,
            GuardrailInputs(
                sku_id="SKU-MAP",
                map_floor=85.0,
                brand_band_min=70.0,
                brand_band_max=120.0,
                store_price=90.0,
                max_channel_delta_pct=0.50,
            ),
        )
        self.assertIsNone(rec.recommended_price)
        self.assertFalse(rec.guardrail.passed)
        self.assertEqual(rec.guardrail.violated_rule, RULE_MAP_FLOOR)


class MarkdownOptimizerSmoke(unittest.TestCase):
    def test_never_goes_below_map(self) -> None:
        steps = plan_markdowns(
            sku_id="SKU-100",
            current_price=50.0,
            days_of_supply=90,
            target_days_of_supply=30,
            weeks_to_clear=4,
            map_floor=45.0,
        )
        self.assertTrue(steps)
        self.assertTrue(all(step.price >= 45.0 for step in steps))


if __name__ == "__main__":
    unittest.main()
