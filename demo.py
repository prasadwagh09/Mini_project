"""Live walkthrough of the dynamic pricing engine.

Run: python demo.py
"""

from __future__ import annotations

from pricing.pricing_engine import apply_analyst_override, recommend_price
from pricing.types import GuardrailInputs, SaleObservation
from tests.scenarios.synthetic_channel_sku import (
    CHANNEL_AUDIT,
    CURRENT_PRICE as CHANNEL_PRICE,
    SALES_HISTORY as CHANNEL_HISTORY,
    SKU_ID as CHANNEL_SKU,
    STORE_ID as CHANNEL_STORE,
)
from tests.scenarios.synthetic_map_sku import (
    CURRENT_PRICE as MAP_PRICE,
    MAP_AUDIT,
    MAP_FLOOR,
    SALES_HISTORY as MAP_HISTORY,
    SKU_ID as MAP_SKU,
    STORE_ID as MAP_STORE,
)


def _banner(title: str) -> None:
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


def _show(rec) -> None:
    checks = rec.guardrail_checks()
    print(f"  current / proposed / shipped : {rec.current_price:.2f} / {rec.proposed_price:.2f} / {rec.recommended_price}")
    print(f"  elasticity                   : {rec.elasticity.coefficient:.3f} ({rec.elasticity.method})")
    print(f"  competitor median            : {rec.competitor_signal}")
    print(f"  competitor tape              : {[(q.competitor, q.price) for q in rec.competitor_prices]}")
    print(f"  guardrail checks             : {checks}")
    print(f"  violated_rule                : {rec.guardrail.violated_rule}")
    print(f"  tie_break_persona            : {rec.tie_break_persona}")
    print(f"  quality_gate is_valid        : {rec.is_valid()}")
    print(f"  rationale                    : {rec.rationale}")


def main() -> None:
    _banner("1. Happy path — elasticity + competitors, all guardrails pass")
    history = [
        SaleObservation("SKU-100", "ST-1", 40.0, 120.0, "2026-01-01"),
        SaleObservation("SKU-100", "ST-1", 45.0, 90.0, "2026-02-01"),
        SaleObservation("SKU-100", "ST-1", 50.0, 70.0, "2026-03-01"),
        SaleObservation("SKU-100", "ST-1", 55.0, 50.0, "2026-04-01"),
    ]
    ok = recommend_price(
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
    _show(ok)
    print("  -> Ships a number because MAP, brand band, and channel all passed.")

    _banner("2. MAP conflict — engine wants ~$40, MAP floor is $48")
    print(f"  MAP floor is {MAP_FLOOR:.2f}. Matching competitors would go lower.")
    map_rec = recommend_price(MAP_SKU, MAP_STORE, MAP_PRICE, MAP_HISTORY, MAP_AUDIT)
    _show(map_rec)
    print("  -> Category Manager wins. No price is shipped (fail closed).")

    _banner("3. Channel conflict — online match vs store $50 (MAP still passes)")
    ch = recommend_price(
        CHANNEL_SKU, CHANNEL_STORE, CHANNEL_PRICE, CHANNEL_HISTORY, CHANNEL_AUDIT
    )
    _show(ch)
    print("  -> E-commerce Merchandiser wins. Do not open a store-web gap.")

    _banner("4. Pricing Analyst override — in-band vs below MAP")
    in_band = apply_analyst_override(ok, 51.0, "PA-1", "Hold near the store price")
    print("  In-band override to 51.00:")
    print(f"    shipped={in_band.recommended_price} accepted={in_band.override.accepted}")
    print(f"    checks={in_band.guardrail_checks()}")

    blocked = apply_analyst_override(map_rec, 20.0, "PA-1", "Match competitor anyway")
    print("  Override to 20.00 (below MAP):")
    print(f"    shipped={blocked.recommended_price} accepted={blocked.override.accepted}")
    print(f"    rule={blocked.guardrail.violated_rule} persona={blocked.tie_break_persona}")
    print("  -> Analyst can see everything; they still cannot pass a Category Manager floor.")


if __name__ == "__main__":
    main()
