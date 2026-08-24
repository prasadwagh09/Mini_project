"""Smoke-test elasticity_model with no other stand-ins or engine."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from pricing.elasticity_model import estimate_elasticity
from pricing.types import SaleObservation

ROOT = Path(__file__).resolve().parents[1]


class ElasticityModelIndependentSmoke(unittest.TestCase):
    def test_does_not_import_siblings_or_engine(self) -> None:
        tree = ast.parse((ROOT / "pricing" / "elasticity_model.py").read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
        self.assertNotIn("pricing.competitor_feed", imported)
        self.assertNotIn("pricing.guardrails", imported)
        self.assertNotIn("pricing.pricing_engine", imported)

    def test_log_log_is_negative_when_higher_price_sells_less(self) -> None:
        history = [
            SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
            SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
            SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
            SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
        ]
        estimate = estimate_elasticity(history)
        self.assertEqual(estimate.sku_id, "SKU-100")
        self.assertEqual(estimate.store_id, "ST-1")
        self.assertEqual(estimate.method, "log_log_ols")
        self.assertLess(estimate.coefficient, 0)

    def test_empty_history_returns_default(self) -> None:
        estimate = estimate_elasticity([])
        self.assertEqual(estimate.method, "default_insufficient_history")
        self.assertEqual(estimate.coefficient, -1.0)


if __name__ == "__main__":
    unittest.main()
