"""
normalizer.py
=============
LCM Normalizer — converts bond parameters into a uniform per-period cash-flow
series using the Least Common Multiple of the coupon frequency.

For a bond paying semi-annual coupons the LCM of {2} is simply 2, giving
periods of length 0.5 years. For quarterly coupons (frequency=4) the period
length is 0.25 years, and so on. The approach generalises naturally to any
combination of whole-number frequencies.

Usage:
    from normalizer import build_cash_flows
    cash_flows, r_period = build_cash_flows(
        face_value=1000,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=2,           # semi-annual
        annual_yield=0.04,
    )
"""

import math
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _lcm(a: int, b: int) -> int:
    """Return the Least Common Multiple of two positive integers."""
    return abs(a * b) // math.gcd(a, b)


def _lcm_of_list(values: List[int]) -> int:
    """Return the LCM of a list of positive integers."""
    result = values[0]
    for v in values[1:]:
        result = _lcm(result, v)
    return result


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def build_cash_flows(
    face_value: float,
    annual_coupon_rate: float,
    years_to_maturity: int,
    frequency: int,
    annual_yield: float,
) -> Tuple[List[float], float]:
    """Build a uniform per-period cash-flow series using LCM normalisation.

    The LCM of the coupon frequency determines the number of compounding
    sub-periods per year. Each period length is ``1 / lcm_freq`` years.

    Parameters
    ----------
    face_value : float
        Par / principal value of the bond (e.g. 1000.0).
    annual_coupon_rate : float
        Annual coupon rate as a decimal (e.g. 0.05 for 5 %).
    years_to_maturity : int
        Number of years until the bond matures.
    frequency : int
        Coupon payments per year:
            1  = annual
            2  = semi-annual
            4  = quarterly
    annual_yield : float
        Required annual yield / market rate as a decimal (e.g. 0.04 for 4 %).

    Returns
    -------
    cash_flows : List[float]
        Sequence of cash flows CF_1, CF_2, …, CF_n.
        The *last* element includes the face-value repayment.
    r_period : float
        Per-period discount rate corresponding to the LCM sub-period length.

    Raises
    ------
    ValueError
        If any parameter is out of an acceptable range.

    Examples
    --------
    >>> cfs, r = build_cash_flows(1000, 0.05, 10, 1, 0.04)
    >>> len(cfs)
    10
    >>> cfs[-1]   # last CF includes face-value
    1050.0
    >>> round(r, 6)
    0.04
    """
    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    if face_value <= 0:
        raise ValueError(f"face_value must be positive, got {face_value}")
    if not (0.0 < annual_coupon_rate < 1.0):
        raise ValueError(f"annual_coupon_rate must be in (0, 1), got {annual_coupon_rate}")
    if years_to_maturity <= 0:
        raise ValueError(f"years_to_maturity must be positive, got {years_to_maturity}")
    if frequency not in (1, 2, 4, 12):
        raise ValueError(f"frequency must be 1, 2, 4, or 12; got {frequency}")
    if annual_yield <= 0:
        raise ValueError(f"annual_yield must be positive, got {annual_yield}")

    # ------------------------------------------------------------------ #
    # LCM normalisation
    # ------------------------------------------------------------------ #
    # For a single coupon frequency f, LCM({f}) = f.
    # This structure easily extends when blending multiple frequencies.
    lcm_freq: int = _lcm_of_list([frequency])

    periods_per_year: int = lcm_freq                        # e.g. 2 for semi-annual
    total_periods: int    = years_to_maturity * periods_per_year

    # Coupon amount per actual payment divided across LCM sub-periods
    # If freq == lcm_freq, each sub-period gets exactly one coupon payment.
    annual_coupon_amount: float = face_value * annual_coupon_rate
    coupon_per_period: float    = annual_coupon_amount / periods_per_year

    # Per-period discount rate (simple compounding split)
    r_period: float = annual_yield / periods_per_year

    # ------------------------------------------------------------------ #
    # Build cash-flow series
    # ------------------------------------------------------------------ #
    cash_flows: List[float] = [coupon_per_period] * total_periods
    # Final period: coupon + face value repayment
    cash_flows[-1] += face_value

    return cash_flows, r_period


def describe_cash_flows(
    cash_flows: List[float],
    r_period: float,
    frequency: int,
) -> None:
    """Pretty-print the cash-flow schedule to stdout.

    Parameters
    ----------
    cash_flows : List[float]
        Output from :func:`build_cash_flows`.
    r_period : float
        Per-period discount rate.
    frequency : int
        Coupon frequency used to derive the period length label.
    """
    period_label = {1: "Year", 2: "Half-Year", 4: "Quarter", 12: "Month"}.get(frequency, "Period")
    header = f"{'Period':>8}  {'Cash Flow':>12}  {'Discount Factor':>16}  {'PV':>12}"
    print(header)
    print("-" * len(header))
    total_pv = 0.0
    for i, cf in enumerate(cash_flows, start=1):
        df = 1 / (1 + r_period) ** i
        pv = cf * df
        total_pv += pv
        print(f"{period_label+' '+str(i):>8}  {cf:>12.4f}  {df:>16.8f}  {pv:>12.4f}")
    print("-" * len(header))
    print(f"{'Total PV':>8}  {'':>12}  {'':>16}  {total_pv:>12.4f}")


# ---------------------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("LCM Normalizer — Standalone Test")
    print("=" * 60)

    # Validation bond: 10yr, 5% annual coupon, $1000 face, 4% yield
    cfs, r = build_cash_flows(
        face_value=1000,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=1,
        annual_yield=0.04,
    )
    print(f"\nAnnual bond  →  {len(cfs)} periods,  r_period = {r:.6f}")
    describe_cash_flows(cfs, r, frequency=1)

    print()

    # Semi-annual coupon bond
    cfs2, r2 = build_cash_flows(
        face_value=1000,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=2,
        annual_yield=0.04,
    )
    print(f"\nSemi-annual bond  →  {len(cfs2)} periods,  r_period = {r2:.6f}")
    describe_cash_flows(cfs2, r2, frequency=2)
