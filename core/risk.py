"""
core/risk.py
============
Risk metrics for fixed-income bonds.

Provides pure-function calculations for:
    - Macaulay duration (in years)
    - Modified duration
    - Convexity
    - DV01 (dollar value of a basis point)
    - Premium / discount classification

All functions are stateless and take pricing results + parameters as input.
"""

from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskMetrics:
    """Container for all computed risk measures.

    Attributes
    ----------
    macaulay_duration_yrs : float
        Macaulay duration expressed in years.
    modified_duration : float
        Modified duration (sensitivity of price to yield).
    convexity : float
        Second-order price sensitivity.
    dv01 : float
        Dollar Value of 1 basis point (price change per 1 bps yield move).
    premium : float
        Absolute premium/discount vs face value (positive = premium).
    premium_pct : float
        Premium/discount as a percentage of face value.
    """
    macaulay_duration_yrs: float
    modified_duration: float
    convexity: float
    dv01: float
    premium: float
    premium_pct: float

    @property
    def is_premium(self) -> bool:
        """True if bond trades above par."""
        return self.premium > 0.005

    @property
    def is_discount(self) -> bool:
        """True if bond trades below par."""
        return self.premium < -0.005

    @property
    def classification(self) -> str:
        """Return 'Premium', 'Discount', or 'Par'."""
        if self.is_premium:
            return "Premium"
        elif self.is_discount:
            return "Discount"
        return "Par"


def compute_risk_metrics(
    price: float,
    face_value: float,
    cash_flows: list[float],
    r_period: float,
    frequency: int,
    annual_yield: float,
    macaulay_duration_periods: float,
) -> RiskMetrics:
    """Compute full risk metrics suite from pricing results.

    Parameters
    ----------
    price : float
        Computed bond price.
    face_value : float
        Par / face value.
    cash_flows : list[float]
        Per-period cash flows.
    r_period : float
        Per-period discount rate.
    frequency : int
        Coupon frequency per year.
    annual_yield : float
        Annual yield to maturity.
    macaulay_duration_periods : float
        Macaulay duration in periods (from horner_engine).

    Returns
    -------
    RiskMetrics
        Frozen dataclass with all computed risk measures.
    """
    macaulay_yrs = macaulay_duration_periods / frequency
    modified_dur = macaulay_yrs / (1.0 + annual_yield / frequency)
    dv01 = modified_dur * price / 10_000.0  # price change per 1 bps

    # Convexity: second-order price sensitivity
    x_factor = 1.0 / (1.0 + r_period)
    n_periods = len(cash_flows)
    convexity_sum = sum(
        t * (t + 1) * cash_flows[t - 1] * (x_factor ** (t + 2))
        for t in range(1, n_periods + 1)
    )
    convexity = convexity_sum / price

    premium = price - face_value
    premium_pct = (premium / face_value) * 100.0

    return RiskMetrics(
        macaulay_duration_yrs=macaulay_yrs,
        modified_duration=modified_dur,
        convexity=convexity,
        dv01=dv01,
        premium=premium,
        premium_pct=premium_pct,
    )


def duration_convexity_approximation(
    modified_dur: float,
    convexity: float,
    price: float,
    delta_yield: float,
) -> dict:
    """Estimate price change using duration + convexity adjustment.

    Parameters
    ----------
    modified_dur : float
        Modified duration in years.
    convexity : float
        Convexity measure.
    price : float
        Current bond price.
    delta_yield : float
        Yield change as a decimal (e.g. 0.01 = +100 bps).

    Returns
    -------
    dict
        Keys: 'linear_pct', 'convexity_pct', 'estimated_price'
    """
    linear_pct = -modified_dur * delta_yield * 100
    convex_pct = (-modified_dur * delta_yield + 0.5 * convexity * delta_yield ** 2) * 100
    estimated_price = price * (1 + convex_pct / 100)

    return {
        "linear_pct": linear_pct,
        "convexity_pct": convex_pct,
        "estimated_price": estimated_price,
    }
