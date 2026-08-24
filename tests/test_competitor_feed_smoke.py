"""Smoke-test competitor_feed with no other stand-ins or engine."""

from __future__ import annotations

import ast
import unittest
from datetime import date
from pathlib import Path

from pricing.competitor_feed import get_competitor_prices

ROOT = Path(__file__).resolve().parents[1]


class CompetitorFeedIndependentSmoke(unittest.TestCase):
    def test_does_not_import_siblings_or_engine(self) -> None:
        tree = ast.parse((ROOT / "pricing" / "competitor_feed.py").read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
        self.assertNotIn("pricing.elasticity_model", imported)
        self.assertNotIn("pricing.guardrails", imported)
        self.assertNotIn("pricing.pricing_engine", imported)

    def test_returns_stable_quotes_for_sku(self) -> None:
        first = get_competitor_prices("SKU-100", as_of=date(2026, 8, 24))
        second = get_competitor_prices("SKU-100", as_of=date(2026, 8, 24))
        self.assertEqual(len(first), 4)
        self.assertEqual(first, second)
        self.assertTrue(all(q.price > 0 for q in first))
        self.assertTrue(all(q.sku_id == "SKU-100" for q in first))
        self.assertTrue(all(q.observed_at.startswith("2026-08-24") for q in first))


if __name__ == "__main__":
    unittest.main()
