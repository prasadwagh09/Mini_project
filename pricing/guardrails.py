"""UAT-locked stand-in: independent safety net for a proposed price.

Checks MAP floor, brand pricing band, and cross-channel delta.
Must not import or depend on pricing_engine. Do not modify after lock.

Tie-break when reporting a single violated_rule (Category Manager first):
MAP_FLOOR, then BRAND_PRICING_BAND, then CROSS_CHANNEL_DELTA.
"""

from __future__ import annotations

from pricing.types import (
    RULE_BRAND_BAND,
    RULE_CROSS_CHANNEL,
    RULE_MAP_FLOOR,
    GuardrailInputs,
    GuardrailResult,
)


def _channel_delta_pct(proposed: float, store_price: float) -> float:
    if store_price <= 0:
        return float("inf") if proposed != store_price else 0.0
    return abs(proposed - store_price) / store_price


def check_price(proposed_price: float, inputs: GuardrailInputs) -> GuardrailResult:
    """Return pass/fail plus the specific rule violated, if any.

    All three rules are always evaluated so an analyst can see every check.
    The first failed Category Manager rule is the reported violation; channel
    consistency is reported only if MAP and brand band both pass.
    """
    map_ok = proposed_price >= inputs.map_floor
    brand_ok = inputs.brand_band_min <= proposed_price <= inputs.brand_band_max
    delta = _channel_delta_pct(proposed_price, inputs.store_price)
    channel_ok = delta <= inputs.max_channel_delta_pct

    checks = {
        RULE_MAP_FLOOR: map_ok,
        RULE_BRAND_BAND: brand_ok,
        RULE_CROSS_CHANNEL: channel_ok,
    }

    if not map_ok:
        return GuardrailResult(
            passed=False,
            violated_rule=RULE_MAP_FLOOR,
            details=(
                f"Proposed {proposed_price:.2f} is below MAP floor "
                f"{inputs.map_floor:.2f} for {inputs.sku_id}."
            ),
            checks=checks,
        )
    if not brand_ok:
        return GuardrailResult(
            passed=False,
            violated_rule=RULE_BRAND_BAND,
            details=(
                f"Proposed {proposed_price:.2f} is outside brand band "
                f"[{inputs.brand_band_min:.2f}, {inputs.brand_band_max:.2f}] "
                f"for {inputs.sku_id}."
            ),
            checks=checks,
        )
    if not channel_ok:
        return GuardrailResult(
            passed=False,
            violated_rule=RULE_CROSS_CHANNEL,
            details=(
                f"Proposed {proposed_price:.2f} vs store {inputs.store_price:.2f} "
                f"is a {delta:.2%} gap; max allowed is "
                f"{inputs.max_channel_delta_pct:.2%} for {inputs.sku_id}."
            ),
            checks=checks,
        )

    return GuardrailResult(
        passed=True,
        violated_rule=None,
        details="All guardrails passed.",
        checks=checks,
    )
