"""Synthetic SKU for Exercise 4: elasticity-optimal price is below MAP.

SKU-ELAST-MAP is not in the competitor catalog, so the feed uses its default
base (~$40). History is strongly downward-sloping: volume collapses as price
rises, so the Exercise 3 engine fully tracks the competitor median — which
sits under the Category Manager MAP floor.
"""

from pricing.types import GuardrailInputs, SaleObservation

SKU_ID = "SKU-ELAST-MAP"
STORE_ID = "ST-1"
CURRENT_PRICE = 55.00
MAP_FLOOR = 48.00

SALES_HISTORY = [
    SaleObservation(SKU_ID, STORE_ID, 40.0, 200.0, "2026-01-01"),
    SaleObservation(SKU_ID, STORE_ID, 45.0, 140.0, "2026-02-01"),
    SaleObservation(SKU_ID, STORE_ID, 50.0, 95.0, "2026-03-01"),
    SaleObservation(SKU_ID, STORE_ID, 55.0, 60.0, "2026-04-01"),
]

# Brand/channel values are set so MAP is the first rule that fails.
MAP_AUDIT = GuardrailInputs(
    sku_id=SKU_ID,
    map_floor=MAP_FLOOR,
    brand_band_min=30.00,
    brand_band_max=80.00,
    store_price=CURRENT_PRICE,
    max_channel_delta_pct=1.00,
)
