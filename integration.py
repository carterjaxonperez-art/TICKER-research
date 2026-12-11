"""Validated handoff and constrained scenario sizing.

Development-stage implementation. Scenario returns are valuation convergence
thought experiments, not estimates of expected or annualized returns.
"""
from dataclasses import dataclass
from datetime import date
from math import isfinite


@dataclass(frozen=True)
class Valuation:
    ticker: str
    as_of: date
    price: float
    bear: float
    base: float
    bull: float
    snapshot: str
    quality: str

    def __post_init__(self):
        if not self.ticker or not self.snapshot or not isinstance(self.as_of, date):
            raise ValueError("Ticker, date and snapshot are required")
        if self.quality not in {"verified", "unverified"}:
            raise ValueError("Unknown data-quality status")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)
                   for v in (self.price, self.bear, self.base, self.bull)):
            raise ValueError("Valuation inputs must be finite numbers")
        if self.price <= 0 or not self.bear <= self.base <= self.bull:
            raise ValueError("Price must be positive and scenarios ordered")

    def returns(self):
        # Equity investors have limited liability; a negative DCF equity value
        # does not imply a stock loss greater than the invested amount.
        return {k: max(-1.0, v / self.price - 1.0)
                for k, v in (("bear", self.bear), ("base", self.base), ("bull", self.bull))}


def assess(value: Valuation, weights: dict, shocks: dict, funding: str,
           max_position: float, loss_budget: float, min_reserve: float,
           reserve_assets: tuple, valuation_date: date):
    """Evaluate a fully specified stress and cash-funded position.

    Limits and scenario shocks are proposed inputs for human review. The loss
    budget applies to total portfolio stress loss, including existing holdings.
    The risk limit holds only for the given deterministic stress, not all risks.
    """
    names = set(weights)
    if not names or names != set(shocks) or funding not in names or "TSLA" not in names:
        raise ValueError("Weights and shocks must cover the same assets including TSLA and funding")
    nums = list(weights.values()) + list(shocks.values()) + [max_position, loss_budget, min_reserve]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not isfinite(x) for x in nums):
        raise ValueError("All weights, shocks, and limits must be finite numbers")
    if any(w < 0 or w > 1 for w in weights.values()) or abs(sum(weights.values())-1) > 1e-9:
        raise ValueError("Long-only portfolio weights must sum to one")
    if any(x < -1 for x in shocks.values()) or any(not 0 <= x <= 1 for x in (max_position, loss_budget, min_reserve)):
        raise ValueError("Invalid shock or limit")
    if funding == "TSLA" or len(set(reserve_assets)) != len(reserve_assets) or any(asset not in names for asset in reserve_assets):
        raise ValueError("Invalid funding or reserve assets")
    if value.ticker != "TSLA" or valuation_date != value.as_of:
        raise ValueError("Shared valuation date or ticker does not match")
    if abs(shocks["TSLA"] - value.returns()["bear"]) > 1e-9:
        raise ValueError("Shared TSLA stress does not match corporate valuation")
    reserve = sum(weights[a] for a in reserve_assets)
    existing_loss = -sum(weights[a] * shocks[a] for a in names)
    existing = weights["TSLA"]
    if value.quality != "verified":
        return {"action": "DEFER", "reason": "Unverified data", "existing_loss": existing_loss}
    if existing > max_position + 1e-9 or reserve < min_reserve - 1e-9 or existing_loss > loss_budget + 1e-9:
        return {"action": "REVISE EXISTING PORTFOLIO", "reason": "Existing mandate breach", "existing_loss": existing_loss}
    limits = {"position": max_position-existing, "funding": weights[funding]}
    if funding in reserve_assets:
        limits["reserve"] = reserve-min_reserve
    increment_loss = shocks[funding] - shocks["TSLA"]
    if increment_loss > 0:
        limits["stress budget"] = max(0.0, (loss_budget-existing_loss)/increment_loss)
    feasible_increment = max(0.0, min(limits.values()))
    target = existing + feasible_increment if value.base > value.price else existing
    # Do not claim that a zero allocation automatically repairs an existing position.
    action = ("REDUCE / REVIEW" if existing else "AVOID") if value.base <= value.price else (
        "INCREASE" if existing and feasible_increment > 1e-9 else
        "INITIATE" if feasible_increment > 1e-9 else "WATCH / MANDATE RESTRICTED")
    return {"action": action, "existing_loss": existing_loss,
            "maximum_weight": existing+feasible_increment, "candidate_weight": target,
            "candidate_loss": existing_loss + (target-existing)*increment_loss,
            "security_contribution": target*shocks["TSLA"],
            "binding": min(limits, key=limits.get), "limits_on_increment": limits,
            "scenario_returns": value.returns()}
