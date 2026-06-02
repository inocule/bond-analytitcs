"""
horner_engine.py
================
Horner's-Rule Bond Pricing Engine

Evaluates a bond's fair price from a cash-flow series using two methods:

1. **Horner's Rule** (nested multiplication) — O(n), single linear pass.
2. **Naive power-summation** — O(n²) baseline for benchmarking.

The module also computes Macaulay duration, operation counts, and wall-clock
timings via :mod:`timeit`.

Horner's Rule derivation
------------------------
Let  x = 1 / (1 + r).  The price of a bond is:

    P = CF_1 * x^1 + CF_2 * x^2 + ... + CF_n * x^n

Factor out x:

    P = x * (CF_1 + x * (CF_2 + x * (CF_3 + ... + x * CF_n)...))

Evaluated right-to-left (reverse order) in a single pass:

    acc = 0
    for CF in reversed(cash_flows):
        acc = acc * x + CF
    P = acc * x

Usage:
    from horner_engine import price_bond
    result = price_bond(cash_flows, r_period)
    print(result)
"""

import timeit
from dataclasses import dataclass, field
from typing import List


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class PricingResult:
    """Full pricing report returned by :func:`price_bond`.

    Attributes
    ----------
    price_horner : float
        Bond price computed by Horner's Rule.
    price_naive : float
        Bond price computed by naive power summation.
    macaulay_duration : float
        Macaulay duration (in periods) based on Horner's Rule price.
    ops_horner : int
        Number of floating-point multiply-add operations (Horner's Rule).
    ops_naive : int
        Number of floating-point operations (naive method).
    time_horner_us : float
        Wall-clock time for Horner's Rule (microseconds, averaged over repeats).
    time_naive_us : float
        Wall-clock time for naive method (microseconds, averaged over repeats).
    n_periods : int
        Number of cash-flow periods.
    r_period : float
        Per-period discount rate used.
    """
    price_horner: float
    price_naive: float
    macaulay_duration: float
    ops_horner: int
    ops_naive: int
    time_horner_us: float
    time_naive_us: float
    n_periods: int
    r_period: float

    def speedup(self) -> float:
        """Return the speedup ratio (naive time / Horner time)."""
        if self.time_horner_us == 0:
            return float("inf")
        return self.time_naive_us / self.time_horner_us

    def __str__(self) -> str:  # noqa: D105
        lines = [
            "=" * 58,
            "  Horner Engine — Pricing Report",
            "=" * 58,
            f"  Periods (n)        : {self.n_periods}",
            f"  Per-period rate    : {self.r_period:.6f}",
            "-" * 58,
            f"  Price (Horner)     : ${self.price_horner:>12.6f}",
            f"  Price (Naive)      : ${self.price_naive:>12.6f}",
            f"  Δ Price            : ${abs(self.price_horner - self.price_naive):.2e}",
            "-" * 58,
            f"  Macaulay Duration  : {self.macaulay_duration:.6f} periods",
            "-" * 58,
            f"  Ops (Horner)       : {self.ops_horner}   [O(n)]",
            f"  Ops (Naive)        : {self.ops_naive}   [O(n²)]",
            f"  Time (Horner)      : {self.time_horner_us:.3f} µs",
            f"  Time (Naive)       : {self.time_naive_us:.3f} µs",
            f"  Speedup            : {self.speedup():.2f}×",
            "=" * 58,
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Core algorithms
# ---------------------------------------------------------------------------

def _horner_price(cash_flows: List[float], x: float) -> tuple[float, int]:
    """Evaluate bond price via Horner's Rule.

    Parameters
    ----------
    cash_flows : List[float]
        Ordered list CF_1, CF_2, …, CF_n.
    x : float
        Discount factor per period: ``1 / (1 + r)``.

    Returns
    -------
    price : float
        Bond price.
    ops : int
        Number of multiply-add operations performed.
    """
    acc = 0.0
    ops = 0
    for cf in reversed(cash_flows):
        acc = acc * x + cf    # one multiply + one add = 1 "operation"
        ops += 1
    price = acc * x           # final multiply to account for first-period discounting
    ops += 1                  # count the final multiply
    return price, ops


def _naive_price(cash_flows: List[float], x: float) -> tuple[float, int]:
    """Evaluate bond price via naive power summation.

    Each term requires computing  x^t  from scratch (via Python's ``**``),
    which internally performs O(log t) multiplications in CPython but is
    counted here as O(t) to represent the conceptual complexity.

    Parameters
    ----------
    cash_flows : List[float]
        Ordered list CF_1, CF_2, …, CF_n.
    x : float
        Discount factor per period.

    Returns
    -------
    price : float
        Bond price.
    ops : int
        Number of operations counted (t multiplies per term + 1 add = t+1 per period).
    """
    price = 0.0
    ops = 0
    for t, cf in enumerate(cash_flows, start=1):
        discount = x ** t          # t multiplications (conceptual)
        price += cf * discount     # 1 multiply + 1 add
        ops += t + 2               # t (for x^t) + 1 (multiply by CF) + 1 (add)
    return price, ops


def _macaulay_duration(
    cash_flows: List[float],
    x: float,
    price: float,
) -> float:
    """Compute the Macaulay duration (in periods).

    Duration = Σ [ t × PV(CF_t) ] / Price

    Parameters
    ----------
    cash_flows : List[float]
        Ordered list CF_1, …, CF_n.
    x : float
        Per-period discount factor ``1 / (1 + r)``.
    price : float
        Bond price (denominator).

    Returns
    -------
    float
        Macaulay duration in periods.
    """
    weighted_sum = 0.0
    for t, cf in enumerate(cash_flows, start=1):
        pv_t = cf * (x ** t)
        weighted_sum += t * pv_t
    return weighted_sum / price


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def price_bond(
    cash_flows: List[float],
    r_period: float,
    timeit_repeats: int = 10_000,
) -> PricingResult:
    """Price a bond using both Horner's Rule and naive power summation.

    Parameters
    ----------
    cash_flows : List[float]
        Per-period cash flows CF_1, …, CF_n (from :mod:`normalizer`).
    r_period : float
        Per-period discount rate as a decimal.
    timeit_repeats : int
        Number of repetitions passed to :func:`timeit.timeit` for timing.

    Returns
    -------
    PricingResult
        Dataclass containing price, duration, op counts, and timings.

    Examples
    --------
    >>> from normalizer import build_cash_flows
    >>> cfs, r = build_cash_flows(1000, 0.05, 10, 1, 0.04)
    >>> result = price_bond(cfs, r)
    >>> round(result.price_horner, 2)
    1081.11
    """
    if not cash_flows:
        raise ValueError("cash_flows must be a non-empty list.")
    if r_period <= 0:
        raise ValueError(f"r_period must be positive, got {r_period}")

    x: float = 1.0 / (1.0 + r_period)

    # ---- prices & op counts ------------------------------------------------
    price_h, ops_h = _horner_price(cash_flows, x)
    price_n, ops_n = _naive_price(cash_flows, x)

    # ---- duration ----------------------------------------------------------
    duration = _macaulay_duration(cash_flows, x, price_h)

    # ---- timing via timeit -------------------------------------------------
    # We must pass cash_flows and x as closures to avoid global-lookup overhead
    _cfs = cash_flows[:]   # local copy for timing

    time_h = timeit.timeit(
        stmt=lambda: _horner_price(_cfs, x),
        number=timeit_repeats,
    )
    time_n = timeit.timeit(
        stmt=lambda: _naive_price(_cfs, x),
        number=timeit_repeats,
    )

    # Convert total time → per-call microseconds
    us_h = (time_h / timeit_repeats) * 1_000_000
    us_n = (time_n / timeit_repeats) * 1_000_000

    return PricingResult(
        price_horner=price_h,
        price_naive=price_n,
        macaulay_duration=duration,
        ops_horner=ops_h,
        ops_naive=ops_n,
        time_horner_us=us_h,
        time_naive_us=us_n,
        n_periods=len(cash_flows),
        r_period=r_period,
    )


# ---------------------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    from normalizer import build_cash_flows

    # Validation: 10-year, 5% annual coupon, $1000 face, 4% yield → ~$1081.11
    cfs, r = build_cash_flows(
        face_value=1000,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=1,
        annual_yield=0.04,
    )

    result = price_bond(cfs, r)
    print(result)
    print(f"\n  Expected price ≈ $1,081.11  |  Got: ${result.price_horner:.2f}")
    ok = abs(result.price_horner - 1081.11) < 0.01
    print(f"  Validation: {'✓ PASS' if ok else '✗ FAIL'}")
