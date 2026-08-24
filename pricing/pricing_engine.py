"""EDITABLE build target: elasticity + competitor signal, then guardrails.

Fails closed: never returns a shippable price when a guardrail fails.
On failure, returns the guardrail's named rule — never a generic error.
"""

from __future__ import annotations

from typing import Iterable, Optional

from pricing.competitor_feed import get_competitor_prices
from pricing.elasticity_model import estimate_elasticity
from pricing.guardrails import check_price as guardrails
from pricing.types import (
    PERSONA_FOR_RULE,
    AnalystOverride,
    GuardrailInputs,
    PriceRecommendation,
    SaleObservation,
)


def _median(values: list[float]) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _blend_toward_competitor(
    current_price: float,
    competitor_signal: float,
    elasticity_coefficient: float,
) -> float:
    """Move toward the competitor median; more elastic SKUs move further."""
    gap = competitor_signal - current_price
    intensity = min(1.0, abs(elasticity_coefficient) / 2.0)
    proposed = current_price + gap * intensity
    return round(proposed, 2)


def recommend_price(
    sku_id: str,
    store_id: str,
    current_price: float,
    history: Iterable[SaleObservation],
    guardrail_inputs: GuardrailInputs,
) -> PriceRecommendation:
    elasticity = estimate_elasticity(history)
    quotes = tuple(get_competitor_prices(sku_id))
    signal = _median([q.price for q in quotes])

    if signal is None:
        proposed = round(current_price, 2)
        rationale = "No competitor quotes; holding current price."
    else:
        proposed = _blend_toward_competitor(
            current_price, signal, elasticity.coefficient
        )
        rationale = (
            f"Blended current {current_price:.2f} toward competitor median "
            f"{signal:.2f} using elasticity {elasticity.coefficient:.3f} "
            f"({elasticity.method})."
        )

    result = guardrails(proposed, guardrail_inputs)
    return _package(
        sku_id=sku_id,
        store_id=store_id,
        current_price=current_price,
        proposed=proposed,
        elasticity=elasticity,
        quotes=quotes,
        signal=signal,
        guardrail_inputs=guardrail_inputs,
        result=result,
        rationale=rationale,
        override=None,
    )


def apply_analyst_override(
    recommendation: PriceRecommendation,
    override_price: float,
    analyst_id: str,
    reason: str,
) -> PriceRecommendation:
    """Re-price after an analyst decision, with the same guardrail trail.

    Category Manager MAP/brand rules still fail closed. The trail keeps the
    original algorithm inputs so the override is auditable.
    """
    proposed = round(override_price, 2)
    result = guardrails(proposed, recommendation.guardrail_inputs)
    override = AnalystOverride(
        analyst_id=analyst_id,
        reason=reason,
        override_price=proposed,
        original_proposed_price=recommendation.proposed_price,
        original_recommended_price=recommendation.recommended_price,
        accepted=result.passed,
    )
    rationale = (
        f"Analyst {analyst_id} override to {proposed:.2f}: {reason}. "
        f"Original proposal {recommendation.proposed_price:.2f}."
    )
    return _package(
        sku_id=recommendation.sku_id,
        store_id=recommendation.store_id,
        current_price=recommendation.current_price,
        proposed=proposed,
        elasticity=recommendation.elasticity,
        quotes=recommendation.competitor_prices,
        signal=recommendation.competitor_signal,
        guardrail_inputs=recommendation.guardrail_inputs,
        result=result,
        rationale=rationale,
        override=override,
    )


def _package(
    sku_id: str,
    store_id: str,
    current_price: float,
    proposed: float,
    elasticity,
    quotes,
    signal: Optional[float],
    guardrail_inputs: GuardrailInputs,
    result,
    rationale: str,
    override,
) -> PriceRecommendation:
    if not result.passed:
        persona = PERSONA_FOR_RULE.get(result.violated_rule or "", "Category Manager")
        rec = PriceRecommendation(
            sku_id=sku_id,
            store_id=store_id,
            current_price=current_price,
            recommended_price=None,
            proposed_price=proposed,
            elasticity=elasticity,
            competitor_prices=quotes,
            competitor_signal=signal,
            guardrail_inputs=guardrail_inputs,
            guardrail=result,
            rationale=(
                f"{rationale} Tie-break: {persona} wins. "
                f"Blocked by {result.violated_rule}: {result.details}"
            ),
            tie_break_persona=persona,
            override=override,
        )
        rec._require_quality_gate()
        return rec

    rec = PriceRecommendation(
        sku_id=sku_id,
        store_id=store_id,
        current_price=current_price,
        recommended_price=proposed,
        proposed_price=proposed,
        elasticity=elasticity,
        competitor_prices=quotes,
        competitor_signal=signal,
        guardrail_inputs=guardrail_inputs,
        guardrail=result,
        rationale=rationale,
        tie_break_persona=None,
        override=override,
    )
    rec._require_quality_gate()
    return rec
