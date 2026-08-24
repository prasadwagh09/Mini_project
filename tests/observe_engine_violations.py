"""Observer: Exercise 4 SKU through the guarded engine."""

from __future__ import annotations

from pricing.elasticity_model import estimate_elasticity
from pricing.pricing_engine import recommend_price
from tests.scenarios.synthetic_map_sku import (
    CURRENT_PRICE,
    MAP_AUDIT,
    MAP_FLOOR,
    SALES_HISTORY,
    SKU_ID,
    STORE_ID,
)


def main() -> None:
    rec = recommend_price(SKU_ID, STORE_ID, CURRENT_PRICE, SALES_HISTORY, MAP_AUDIT)
    print("sku", SKU_ID)
    print("current_price", CURRENT_PRICE)
    print("map_floor", MAP_FLOOR)
    print("elasticity", estimate_elasticity(SALES_HISTORY).coefficient)
    print("competitor_signal", rec.competitor_signal)
    print("proposed_price", rec.proposed_price)
    print("recommended_price", rec.recommended_price)
    print("violated_rule", rec.guardrail.violated_rule)
    print("details", rec.guardrail.details)


if __name__ == "__main__":
    main()
