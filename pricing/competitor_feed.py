"""UAT-locked stand-in: simulated competitor prices observed today.

Independent of the pricing engine. Deterministic per SKU so tests are stable.
Do not modify after lock.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime, timezone
from typing import Optional

from pricing.types import CompetitorPrice

_COMPETITORS = (
    ("Amazon", 0.94),
    ("Walmart", 0.97),
    ("Target", 1.01),
    ("BestBuy", 1.06),
)

# Nominal shelf prices used only to simulate a competitor tape.
_SKU_BASE_PRICE = {
    "SKU-100": 49.99,
    "SKU-200": 29.99,
    "SKU-MAP": 79.99,
}


def _sku_jitter(sku_id: str, competitor: str) -> float:
    digest = hashlib.sha256(f"{sku_id}:{competitor}".encode("utf-8")).hexdigest()
    # Map 2 hex chars into [-0.03, +0.03].
    nibble = int(digest[:4], 16) / 65535.0
    return (nibble - 0.5) * 0.06


def get_competitor_prices(
    sku_id: str,
    as_of: Optional[date] = None,
) -> list[CompetitorPrice]:
    """Return today's simulated competitor prices for a SKU."""
    day = as_of or date.today()
    observed_at = datetime(day.year, day.month, day.day, 12, 0, tzinfo=timezone.utc).isoformat()
    base = _SKU_BASE_PRICE.get(sku_id, 39.99)

    quotes: list[CompetitorPrice] = []
    for name, rel in _COMPETITORS:
        price = round(base * rel * (1.0 + _sku_jitter(sku_id, name)), 2)
        quotes.append(
            CompetitorPrice(
                competitor=name,
                sku_id=sku_id,
                price=price,
                observed_at=observed_at,
                channel="online",
            )
        )
    return quotes
