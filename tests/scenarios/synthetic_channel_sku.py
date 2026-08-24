"""Exercise 6: online competitive match vs store–web parity.

SKU-CHANNEL is unknown to the competitor catalog (default tape ~$40). Store
shelf is $50. MAP and brand band still pass at the competitor-matching price,
so the only hard miss is cross-channel delta.

Exercise 1 outcome: do not ship the online match. E-commerce Merchandiser
parity wins over competitive matching once Category Manager floors are OK.
"""

from pricing.types import GuardrailInputs, SaleObservation

SKU_ID = "SKU-CHANNEL"
STORE_ID = "ST-1"
CURRENT_PRICE = 50.00
STORE_PRICE = 50.00
MAP_FLOOR = 35.00
MAX_CHANNEL_DELTA_PCT = 0.02

SALES_HISTORY = [
    SaleObservation(SKU_ID, STORE_ID, 40.0, 180.0, "2026-01-01"),
    SaleObservation(SKU_ID, STORE_ID, 44.0, 130.0, "2026-02-01"),
    SaleObservation(SKU_ID, STORE_ID, 48.0, 95.0, "2026-03-01"),
    SaleObservation(SKU_ID, STORE_ID, 50.0, 80.0, "2026-04-01"),
]

CHANNEL_AUDIT = GuardrailInputs(
    sku_id=SKU_ID,
    map_floor=MAP_FLOOR,
    brand_band_min=35.00,
    brand_band_max=80.00,
    store_price=STORE_PRICE,
    max_channel_delta_pct=MAX_CHANNEL_DELTA_PCT,
)
