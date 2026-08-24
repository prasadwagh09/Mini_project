"""Shared data shapes for stand-ins and the pricing engine.

None of the UAT-locked modules import the engine; they only depend on these types.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class SaleObservation:
    sku_id: str
    store_id: str
    price: float
    units: float
    date: str


@dataclass(frozen=True)
class ElasticityEstimate:
    sku_id: str
    store_id: str
    coefficient: float
    n_observations: int
    method: str


@dataclass(frozen=True)
class CompetitorPrice:
    competitor: str
    sku_id: str
    price: float
    observed_at: str
    channel: str = "online"


# Named rules returned by guardrails (specific, never a generic error).
RULE_MAP_FLOOR = "MAP_FLOOR"
RULE_BRAND_BAND = "BRAND_PRICING_BAND"
RULE_CROSS_CHANNEL = "CROSS_CHANNEL_DELTA"
REQUIRED_GUARDRAIL_RULES = (RULE_MAP_FLOOR, RULE_BRAND_BAND, RULE_CROSS_CHANNEL)

# Exercise 1: Category Manager floors beat merchandiser parity, which beats matching.
PERSONA_FOR_RULE = {
    RULE_MAP_FLOOR: "Category Manager",
    RULE_BRAND_BAND: "Category Manager",
    RULE_CROSS_CHANNEL: "E-commerce Merchandiser",
}


@dataclass(frozen=True)
class GuardrailInputs:
    """Everything the safety net needs except the proposed price itself."""

    sku_id: str
    map_floor: float
    brand_band_min: float
    brand_band_max: float
    store_price: float
    max_channel_delta_pct: float = 0.02


@dataclass(frozen=True)
class GuardrailResult:
    passed: bool
    violated_rule: Optional[str]
    details: str
    checks: dict = field(default_factory=dict)


@dataclass(frozen=True)
class AnalystOverride:
    analyst_id: str
    reason: str
    override_price: float
    original_proposed_price: float
    original_recommended_price: Optional[float]
    accepted: bool


@dataclass(frozen=True)
class PriceRecommendation:
    sku_id: str
    store_id: str
    current_price: float
    recommended_price: Optional[float]
    proposed_price: float
    elasticity: ElasticityEstimate
    competitor_prices: tuple
    competitor_signal: Optional[float]
    guardrail_inputs: GuardrailInputs
    guardrail: GuardrailResult
    rationale: str
    tie_break_persona: Optional[str] = None
    override: Optional[AnalystOverride] = None

    def guardrail_checks(self) -> dict:
        """Pass/fail for every rule — required for an informed override."""
        return dict(self.guardrail.checks)

    def failed_rules(self) -> tuple:
        return tuple(
            rule
            for rule in REQUIRED_GUARDRAIL_RULES
            if self.guardrail.checks.get(rule) is False
        )

    def quality_gate_errors(self) -> list:
        """Sheet 1 quality gate: (a) every rule, (b) fail closed, (c) persona on conflict."""
        errors: list[str] = []
        checks = self.guardrail.checks
        missing = [rule for rule in REQUIRED_GUARDRAIL_RULES if rule not in checks]
        if missing:
            errors.append(
                "(a) missing pass/fail for: " + ", ".join(missing)
            )
        non_bool = [
            rule
            for rule in REQUIRED_GUARDRAIL_RULES
            if rule in checks and not isinstance(checks[rule], bool)
        ]
        if non_bool:
            errors.append("(a) non-boolean checks: " + ", ".join(non_bool))

        if not self.guardrail.passed:
            if self.recommended_price is not None:
                errors.append(
                    "(b) fail-closed violated: recommended_price is "
                    f"{self.recommended_price} after a guardrail fail"
                )
            failed = self.failed_rules()
            if len(failed) >= 1 and not self.tie_break_persona:
                errors.append(
                    "(c) missing tie_break_persona for failed rules: "
                    + ", ".join(failed)
                )
            expected = PERSONA_FOR_RULE.get(self.guardrail.violated_rule or "")
            if expected and self.tie_break_persona != expected:
                errors.append(
                    f"(c) tie_break_persona {self.tie_break_persona!r} "
                    f"does not match {self.guardrail.violated_rule} "
                    f"(expected {expected})"
                )
        elif self.recommended_price is None:
            errors.append("(b) guardrails passed but recommended_price is None")

        return errors

    def is_valid(self) -> bool:
        return not self.quality_gate_errors()

    def _require_quality_gate(self) -> None:
        errors = self.quality_gate_errors()
        if errors:
            raise ValueError("Invalid recommendation: " + "; ".join(errors))


@dataclass(frozen=True)
class MarkdownStep:
    week: int
    price: float
    discount_pct: float
    reason: str
