"""Smoke-run: python -m pricing"""

from __future__ import annotations

from pricing.competitor_feed import get_competitor_prices
from pricing.elasticity_model import estimate_elasticity
from pricing.markdown_optimizer import plan_markdowns
from pricing.pricing_engine import recommend_price
from pricing.types import GuardrailInputs, SaleObservation


def main() -> None:
    history = [
        SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
        SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
        SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
        SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
    ]
    e = estimate_elasticity(history)
    quotes = get_competitor_prices("SKU-100")
    rec = recommend_price(
        "SKU-100",
        "ST-1",
        50.0,
        history,
        GuardrailInputs(
            sku_id="SKU-100",
            map_floor=40.0,
            brand_band_min=40.0,
            brand_band_max=70.0,
            store_price=50.0,
            max_channel_delta_pct=0.25,
        ),
    )
    md = plan_markdowns("SKU-100", 50.0, 90, 30, 4, 40.0)
    print("elasticity", e.coefficient, e.method)
    print("competitors", [(q.competitor, q.price) for q in quotes])
    print("engine", rec.recommended_price, rec.guardrail.violated_rule, rec.rationale)
    print("markdown", [(s.week, s.price) for s in md])


if __name__ == "__main__":
    main()
