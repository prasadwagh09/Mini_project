"""UAT-locked stand-in: SKU-store elasticity from sales history.

Independent of the pricing engine. Do not modify after lock.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable, Optional, Sequence

from pricing.types import ElasticityEstimate, SaleObservation

# Conservative default when history cannot support a log-log fit.
DEFAULT_ELASTICITY = -1.0
MIN_POINTS = 3
MIN_DISTINCT_PRICES = 2


def _log_log_slope(prices: Sequence[float], units: Sequence[float]) -> Optional[float]:
    pairs = [
        (math.log(p), math.log(u))
        for p, u in zip(prices, units)
        if p > 0 and u > 0
    ]
    n = len(pairs)
    if n < MIN_POINTS:
        return None
    mean_x = sum(x for x, _ in pairs) / n
    mean_y = sum(y for _, y in pairs) / n
    var_x = sum((x - mean_x) ** 2 for x, _ in pairs)
    if var_x == 0:
        return None
    cov = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
    return cov / var_x


def estimate_elasticity(history: Iterable[SaleObservation]) -> ElasticityEstimate:
    """Return one elasticity coefficient for a single SKU-store series.

    Uses ordinary least squares on ln(units) ~ ln(price). A negative
    coefficient means demand falls as price rises.
    """
    rows = list(history)
    if not rows:
        return ElasticityEstimate(
            sku_id="",
            store_id="",
            coefficient=DEFAULT_ELASTICITY,
            n_observations=0,
            method="default_insufficient_history",
        )

    by_key: dict[tuple[str, str], list[SaleObservation]] = defaultdict(list)
    for row in rows:
        by_key[(row.sku_id, row.store_id)].append(row)

    (sku_id, store_id), series = max(by_key.items(), key=lambda item: len(item[1]))
    prices = [obs.price for obs in series]
    units = [obs.units for obs in series]
    distinct_prices = {round(p, 4) for p in prices if p > 0}

    slope = _log_log_slope(prices, units)
    if slope is None or len(distinct_prices) < MIN_DISTINCT_PRICES:
        return ElasticityEstimate(
            sku_id=sku_id,
            store_id=store_id,
            coefficient=DEFAULT_ELASTICITY,
            n_observations=len(series),
            method="default_insufficient_history",
        )

    return ElasticityEstimate(
        sku_id=sku_id,
        store_id=store_id,
        coefficient=slope,
        n_observations=len(series),
        method="log_log_ols",
    )
