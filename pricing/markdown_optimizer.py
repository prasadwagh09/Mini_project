"""EDITABLE stretch goal: discount depth/timing for aging inventory.

Each step is clipped to the MAP floor. Channel and brand-band checks stay
with guardrails — this module only sequences markdowns, it does not ship prices.
"""

from __future__ import annotations

from pricing.types import MarkdownStep


def plan_markdowns(
    sku_id: str,
    current_price: float,
    days_of_supply: float,
    target_days_of_supply: float,
    weeks_to_clear: int,
    map_floor: float,
) -> list[MarkdownStep]:
    """Build a weekly markdown cadence that never goes below MAP.

    Overstock (days_of_supply > target) gets deeper, earlier cuts. If already
    at or below target cover, the plan holds price.
    """
    if weeks_to_clear < 1:
        raise ValueError("weeks_to_clear must be >= 1")
    if current_price <= 0:
        raise ValueError("current_price must be positive")

    if days_of_supply <= target_days_of_supply:
        return [
            MarkdownStep(
                week=0,
                price=round(current_price, 2),
                discount_pct=0.0,
                reason=f"{sku_id} cover is at or below target; no markdown.",
            )
        ]

    overstock_ratio = min(
        0.35, (days_of_supply - target_days_of_supply) / max(target_days_of_supply, 1.0)
    )
    steps: list[MarkdownStep] = []
    for week in range(weeks_to_clear):
        progress = (week + 1) / weeks_to_clear
        raw = current_price * (1.0 - overstock_ratio * progress)
        price = round(max(raw, map_floor), 2)
        discount_pct = (current_price - price) / current_price
        hit_map = price <= map_floor + 1e-9 and raw < map_floor
        reason = (
            f"Week {week}: {discount_pct:.0%} off to clear {days_of_supply:.0f} DOS"
            + (" (clipped to MAP)" if hit_map else "")
        )
        steps.append(
            MarkdownStep(
                week=week,
                price=price,
                discount_pct=round(discount_pct, 4),
                reason=reason,
            )
        )
        if hit_map:
            break
    return steps
