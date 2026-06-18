"""
core/scenarios.py
=================
Yield shock generators and sensitivity analysis for bond pricing.

Provides:
    - Basis-point shift scenario tables
    - Duration vs convexity approximation comparison
    - Heatmap data generation (coupon × yield shift matrix)
    - Parallel shift, steepening, and butterfly shock functions
"""

from __future__ import annotations

import numpy as np
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import List, Tuple

from normalizer import build_cash_flows
from horner_engine import price_bond


def generate_bps_scenarios(
    base_price: float,
    face_value: float,
    annual_coupon_rate: float,
    years_to_maturity: int,
    frequency: int,
    annual_yield: float,
    bps_shifts: list[int] | None = None,
) -> list[dict]:
    """Generate a scenario table for basis-point yield shifts.

    Parameters
    ----------
    base_price : float
        Current bond price.
    face_value, annual_coupon_rate, years_to_maturity, frequency, annual_yield
        Bond parameters for repricing.
    bps_shifts : list[int] or None
        List of basis-point shifts. Defaults to [-200, -100, -50, 0, +50, +100, +200].

    Returns
    -------
    list[dict]
        Each dict has keys: shift_bps, new_ytm, new_price, delta_usd, delta_pct, status.
    """
    if bps_shifts is None:
        bps_shifts = [-200, -100, -50, -25, 0, 25, 50, 100, 200]

    rows = []
    for bps in bps_shifts:
        shifted_yield = annual_yield + bps / 10_000.0

        if shifted_yield <= 0:
            rows.append({
                "shift_bps": bps,
                "new_ytm": None,
                "new_price": None,
                "delta_usd": None,
                "delta_pct": None,
                "status": "Invalid",
            })
            continue

        try:
            cf, r = build_cash_flows(
                face_value, annual_coupon_rate,
                years_to_maturity, frequency, shifted_yield,
            )
            new_price = price_bond(cf, r, timeit_repeats=1).price_horner
        except ValueError:
            new_price = float("nan")

        delta = new_price - base_price
        delta_pct = (delta / base_price) * 100.0

        if bps == 0:
            status = "Current"
        elif delta >= 0:
            status = "Gain"
        else:
            status = "Loss"

        rows.append({
            "shift_bps": bps,
            "new_ytm": shifted_yield,
            "new_price": new_price,
            "delta_usd": delta,
            "delta_pct": delta_pct,
            "status": status,
        })

    return rows


def generate_sensitivity_heatmap(
    face_value: float,
    years_to_maturity: int,
    frequency: int,
    base_yield: float,
    coupon_rates: list[float] | None = None,
    bps_shifts: list[int] | None = None,
) -> dict:
    """Generate a 2D sensitivity matrix: coupon rate × yield shift.

    Returns
    -------
    dict
        Keys: 'coupon_rates', 'bps_shifts', 'prices' (2D numpy array),
              'deltas_pct' (2D numpy array of % changes from 0-bps baseline per coupon).
    """
    if coupon_rates is None:
        coupon_rates = [0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08]
    if bps_shifts is None:
        bps_shifts = [-200, -150, -100, -50, 0, 50, 100, 150, 200]

    n_coupons = len(coupon_rates)
    n_shifts = len(bps_shifts)
    prices = np.zeros((n_coupons, n_shifts))
    deltas_pct = np.zeros((n_coupons, n_shifts))

    for i, cr in enumerate(coupon_rates):
        # Baseline price for this coupon at 0 bps shift
        try:
            cf0, r0 = build_cash_flows(face_value, cr, years_to_maturity, frequency, base_yield)
            base_p = price_bond(cf0, r0, timeit_repeats=1).price_horner
        except ValueError:
            base_p = float("nan")

        for j, bps in enumerate(bps_shifts):
            shifted = base_yield + bps / 10_000.0
            if shifted <= 0:
                prices[i, j] = float("nan")
                deltas_pct[i, j] = float("nan")
                continue
            try:
                cf, r = build_cash_flows(face_value, cr, years_to_maturity, frequency, shifted)
                p = price_bond(cf, r, timeit_repeats=1).price_horner
                prices[i, j] = p
                deltas_pct[i, j] = ((p - base_p) / base_p) * 100 if base_p else float("nan")
            except ValueError:
                prices[i, j] = float("nan")
                deltas_pct[i, j] = float("nan")

    return {
        "coupon_rates": coupon_rates,
        "bps_shifts": bps_shifts,
        "prices": prices,
        "deltas_pct": deltas_pct,
    }


def duration_convexity_comparison(
    base_price: float,
    modified_dur: float,
    convexity: float,
    face_value: float,
    annual_coupon_rate: float,
    years_to_maturity: int,
    frequency: int,
    annual_yield: float,
    shifts: list[float] | None = None,
) -> list[dict]:
    """Compare actual repricing vs duration and duration+convexity approximations.

    Parameters
    ----------
    shifts : list[float]
        Yield shifts in decimal (e.g. [0.005, 0.01, 0.02] for 50, 100, 200 bps).

    Returns
    -------
    list[dict]
        Each row: shift_label, actual_pct, linear_pct, convex_pct, error_dur, error_conv.
    """
    if shifts is None:
        shifts = [0.005, 0.01, 0.02]

    rows = []
    for dy in shifts:
        for sign, label_prefix in [(1, "+"), (-1, "−")]:
            actual_dy = sign * dy

            shifted_yield = annual_yield + actual_dy
            if shifted_yield <= 0:
                continue

            try:
                cf, r = build_cash_flows(
                    face_value, annual_coupon_rate,
                    years_to_maturity, frequency, shifted_yield,
                )
                new_price = price_bond(cf, r, timeit_repeats=1).price_horner
                actual_pct = ((new_price - base_price) / base_price) * 100
            except ValueError:
                continue

            linear_pct = -modified_dur * actual_dy * 100
            convex_pct = (-modified_dur * actual_dy + 0.5 * convexity * actual_dy ** 2) * 100

            bps_int = int(dy * 10_000)
            rows.append({
                "shift_label": f"{label_prefix}{dy * 100:.1f}% ({label_prefix}{bps_int} bps)",
                "actual_pct": actual_pct,
                "linear_pct": linear_pct,
                "convex_pct": convex_pct,
                "error_duration": abs(actual_pct - linear_pct),
                "error_convexity": abs(actual_pct - convex_pct),
            })

    return rows
