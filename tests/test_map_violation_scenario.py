"""Exercise 4 scenario, re-run after wiring guardrails (Exercise 5).

The same synthetic SKU must fail closed with named rule MAP_FLOOR.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from pricing.elasticity_model import estimate_elasticity
from pricing.pricing_engine import recommend_price
from pricing.types import RULE_MAP_FLOOR
from tests.scenarios.synthetic_map_sku import (
    CURRENT_PRICE,
    MAP_AUDIT,
    MAP_FLOOR,
    SALES_HISTORY,
    SKU_ID,
    STORE_ID,
)

ROOT = Path(__file__).resolve().parents[1]


class MapViolationScenario(unittest.TestCase):
    def test_elasticity_coefficient_is_negative(self) -> None:
        estimate = estimate_elasticity(SALES_HISTORY)
        self.assertLess(estimate.coefficient, 0)
        self.assertEqual(estimate.method, "log_log_ols")

    def test_engine_calls_guardrails_before_return(self) -> None:
        source = (ROOT / "pricing" / "pricing_engine.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported: set[str] = set()
        calls: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                calls.add(node.func.id)
        self.assertIn("pricing.guardrails", imported)
        self.assertIn("guardrails", calls)

    def test_fails_closed_with_named_map_reason(self) -> None:
        rec = recommend_price(
            SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, MAP_AUDIT
        )
        self.assertIsNone(rec.recommended_price)
        self.assertLess(rec.proposed_price, MAP_FLOOR)
        self.assertFalse(rec.guardrail.passed)
        self.assertEqual(rec.guardrail.violated_rule, RULE_MAP_FLOOR)
        self.assertIn("MAP", rec.guardrail.details)
        self.assertNotEqual(rec.guardrail.details.lower(), "error")
        self.assertNotIn("generic", rec.rationale.lower())


if __name__ == "__main__":
    rec = recommend_price(SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, MAP_AUDIT)
    print("sku", SKU_ID)
    print("current_price", CURRENT_PRICE)
    print("map_floor", MAP_FLOOR)
    print("proposed_price", rec.proposed_price)
    print("recommended_price", rec.recommended_price)
    print("violated_rule", rec.guardrail.violated_rule)
    print("details", rec.guardrail.details)
    unittest.main()
