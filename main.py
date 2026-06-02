"""
main.py
=======
Bond Analytics System — Orchestrator

Wires together:
    1. fred_client   → fetch live GS10 yield from FRED
    2. normalizer    → build LCM-normalised cash-flow series
    3. horner_engine → price bond via Horner's Rule + naive benchmarking

Run:
    python main.py
"""

import sys
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

from fred_client import get_gs10_rate
from normalizer import build_cash_flows, describe_cash_flows
from horner_engine import price_bond, PricingResult


# ---------------------------------------------------------------------------
# Report printer
# ---------------------------------------------------------------------------

def print_bond_report(
    label: str,
    face_value: float,
    annual_coupon_rate: float,
    years_to_maturity: int,
    frequency: int,
    annual_yield: float,
    expected_price: float | None = None,
) -> PricingResult:
    """Run the full pipeline for a single bond and print a detailed report.

    Parameters
    ----------
    label : str
        Human-readable name for this bond (printed in header).
    face_value : float
        Par value in dollars.
    annual_coupon_rate : float
        Annual coupon rate as decimal.
    years_to_maturity : int
        Years until maturity.
    frequency : int
        Coupon frequency per year (1, 2, or 4).
    annual_yield : float
        Required annual yield as decimal.
    expected_price : float | None
        Optional expected price for validation.

    Returns
    -------
    PricingResult
        Full result dataclass.
    """
    freq_label = {1: "Annual", 2: "Semi-Annual", 4: "Quarterly"}.get(frequency, str(frequency))

    print("\n" + "╔" + "═" * 58 + "╗")
    print(f"║  {label:<56}║")
    print("╠" + "═" * 58 + "╣")
    print(f"║  Face Value        : ${face_value:>10,.2f}{'':>23}║")
    print(f"║  Coupon Rate       : {annual_coupon_rate:.2%}{'':>35}║")
    print(f"║  Maturity          : {years_to_maturity} years{'':>35}║")
    print(f"║  Frequency         : {freq_label}{'':>38}║")
    print(f"║  Market Yield (YTM): {annual_yield:.4%}{'':>33}║")
    print("╚" + "═" * 58 + "╝")

    # Step 1: Build cash flows
    cash_flows, r_period = build_cash_flows(
        face_value=face_value,
        annual_coupon_rate=annual_coupon_rate,
        years_to_maturity=years_to_maturity,
        frequency=frequency,
        annual_yield=annual_yield,
    )

    print(f"\n  [Step 1] Cash-Flow Schedule ({len(cash_flows)} periods, r_period={r_period:.6f})")
    describe_cash_flows(cash_flows, r_period, frequency)

    # Step 2: Price via Horner engine
    print("\n  [Step 2] Pricing Engine")
    result = price_bond(cash_flows, r_period)
    print(result)

    # Step 3: Macaulay duration in years
    periods_per_year = frequency
    duration_years = result.macaulay_duration / periods_per_year
    print(f"\n  Macaulay Duration  : {result.macaulay_duration:.4f} periods  "
          f"= {duration_years:.4f} years")

    # Step 4: Validation (if expected price provided)
    if expected_price is not None:
        delta = abs(result.price_horner - expected_price)
        ok = delta < 0.015
        status = "✓ PASS" if ok else "✗ FAIL"
        print(f"\n  Validation vs ${expected_price:.2f}: {status}  (Δ = ${delta:.6f})")

    return result


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the bond analytics pipeline."""

    print("\n" + "★" * 62)
    print("   REAL-TIME FIXED-INCOME BOND ANALYTICS SYSTEM")
    print("★" * 62)

    # ── 1. Fetch live GS10 rate from FRED ──────────────────────────────────
    print("\n[Module 1] Fetching live GS10 yield from FRED …")
    live_yield = get_gs10_rate()
    print(f"  → Live GS10 yield: {live_yield:.4%}")

    # ── 2. Validation bond ─────────────────────────────────────────────────
    # 10-year, 5% annual coupon, $1000 face, 4% yield → expected ≈ $1,081.11
    print_bond_report(
        label="Validation Bond: 10Y | 5% Annual Coupon | 4% YTM",
        face_value=1000.0,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=1,
        annual_yield=0.04,
        expected_price=1081.11,
    )

    # ── 3. Live-yield bond (semi-annual, using GS10 rate) ──────────────────
    print_bond_report(
        label=f"Live Market Bond: 10Y | 5% Semi-Annual | {live_yield:.2%} YTM",
        face_value=1000.0,
        annual_coupon_rate=0.05,
        years_to_maturity=10,
        frequency=2,
        annual_yield=live_yield,
    )

    # ── 4. Quarterly coupon bond (stress test) ─────────────────────────────
    print_bond_report(
        label="Quarterly Coupon: 5Y | 6% Quarterly | 5% YTM",
        face_value=1000.0,
        annual_coupon_rate=0.06,
        years_to_maturity=5,
        frequency=4,
        annual_yield=0.05,
    )

    print("\n" + "★" * 62)
    print("   Analysis complete.")
    print("★" * 62 + "\n")


if __name__ == "__main__":
    main()
