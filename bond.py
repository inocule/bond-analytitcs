"""
bond.py
=======
Streamlit Frontend — Fixed-Income Bond Analytics System

Run with:
    streamlit run bond.py

Requires the three backend modules in the same directory:
    fred_client.py  |  normalizer.py  |  horner_engine.py
"""

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from fred_client   import get_gs10_rate
from normalizer    import build_cash_flows
from horner_engine import price_bond

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bond Analytics",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Real-Time Fixed-Income Bond Analytics")
st.caption("Powered by FRED GS10 data · Horner's Rule pricing engine · LCM normaliser")

# ── Sidebar inputs ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Bond Parameters")

    face_value = st.number_input(
        "Face Value ($)", min_value=100.0, max_value=1_000_000.0,
        value=1_000.0, step=100.0
    )
    coupon_pct = st.slider("Annual Coupon Rate (%)", 0.5, 20.0, 5.0, 0.25)
    annual_coupon_rate = coupon_pct / 100.0

    years_to_maturity = st.slider("Years to Maturity", 1, 30, 10)

    frequency = st.selectbox(
        "Coupon Frequency",
        options=[1, 2, 4],
        format_func=lambda f: {1: "Annual", 2: "Semi-Annual", 4: "Quarterly"}[f],
        index=1,
    )

    st.divider()
    use_live = st.toggle("Use Live GS10 Yield (FRED)", value=False)

    if use_live:
        with st.spinner("Fetching GS10 from FRED..."):
            live_ytm = get_gs10_rate()
        st.success(f"GS10: {live_ytm:.4%}")
        ytm_pct = live_ytm * 100
    else:
        ytm_pct  = st.slider("Yield to Maturity (%)", 0.5, 20.0, 4.0, 0.25)
        live_ytm = ytm_pct / 100.0

    annual_yield = ytm_pct / 100.0

# ── Pricing ───────────────────────────────────────────────────────────────────
try:
    cash_flows, r_period = build_cash_flows(
        face_value=face_value,
        annual_coupon_rate=annual_coupon_rate,
        years_to_maturity=years_to_maturity,
        frequency=frequency,
        annual_yield=annual_yield,
    )
    result = price_bond(cash_flows, r_period)
except ValueError as e:
    st.error(f"Input error: {e}")
    st.stop()

duration_years = result.macaulay_duration / frequency
premium        = result.price_horner - face_value

# ── KPI row ───────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Bond Price",        f"${result.price_horner:,.2f}", f"{premium:+,.2f} vs par")
col2.metric("Macaulay Duration", f"{duration_years:.4f} yrs")
col3.metric("YTM",               f"{annual_yield:.4%}")
col4.metric("Periods",           str(result.n_periods))

st.divider()

# ── Charts ─────────────────────────────────────────────────────────────────────
left, right = st.columns(2)

# Chart 1: Cash Flow vs PV bar chart
with left:
    st.subheader("Cash Flows vs Present Values")
    periods = np.arange(1, len(cash_flows) + 1)
    pvs     = [cf / (1 + r_period) ** t for t, cf in enumerate(cash_flows, 1)]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(periods - 0.2, cash_flows, width=0.4, label="Cash Flow", color="#4C9BE8", alpha=0.85)
    ax.bar(periods + 0.2, pvs,        width=0.4, label="PV of CF",  color="#F28C38", alpha=0.85)
    ax.set_xlabel("Period")
    ax.set_ylabel("Amount ($)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close()

# Chart 2: Price-Yield curve
with right:
    st.subheader("Price-Yield Curve")
    ys     = np.linspace(0.005, 0.15, 300)
    prices = []
    for y in ys:
        try:
            c_, r_ = build_cash_flows(
                face_value, annual_coupon_rate,
                years_to_maturity, frequency, float(y)
            )
            prices.append(price_bond(c_, r_, timeit_repeats=1).price_horner)
        except ValueError:
            prices.append(np.nan)

    fig2, ax2 = plt.subplots(figsize=(7, 4))
    ax2.plot(ys * 100, prices, color="#4C9BE8", linewidth=2.5)
    ax2.axhline(face_value,         color="grey",    linestyle="--", linewidth=1.2, label="Par")
    ax2.axvline(coupon_pct,         color="#F28C38", linestyle=":",  linewidth=1.5,
                label=f"Coupon {coupon_pct:.2f}%")
    ax2.axvline(annual_yield * 100, color="red",     linestyle="-",  linewidth=1.2,
                label=f"YTM {annual_yield:.2%}")
    ax2.scatter([annual_yield * 100], [result.price_horner], color="red", zorder=5, s=60)
    ax2.set_xlabel("YTM (%)")
    ax2.set_ylabel("Price ($)")
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax2.legend()
    ax2.grid(linestyle="--", alpha=0.4)
    plt.tight_layout()
    st.pyplot(fig2)
    plt.close()

# ── Performance comparison ────────────────────────────────────────────────────
st.divider()
st.subheader("Horner vs Naive — Performance Comparison")

pc1, pc2, pc3, pc4 = st.columns(4)
pc1.metric("Ops (Horner)",  str(result.ops_horner),          "O(n)")
pc2.metric("Ops (Naive)",   str(result.ops_naive),           "O(n²)")
pc3.metric("Time (Horner)", f"{result.time_horner_us:.3f} µs")
pc4.metric("Speedup",       f"{result.speedup():.2f}x")

# ── Raw cash-flow table ────────────────────────────────────────────────────────
with st.expander("Cash-Flow Schedule"):
    import pandas as pd
    freq_label = {1: "Year", 2: "Half-Year", 4: "Quarter"}.get(frequency, "Period")
    rows = []
    total_pv = 0.0
    for t, cf in enumerate(cash_flows, 1):
        df_  = 1 / (1 + r_period) ** t
        pv   = cf * df_
        total_pv += pv
        rows.append({
            freq_label:           t,
            "Cash Flow ($)":      round(cf, 4),
            "Discount Factor":    round(df_, 8),
            "PV ($)":             round(pv, 4),
        })
    rows.append({
        freq_label:        "Total",
        "Cash Flow ($)":   "",
        "Discount Factor": "",
        "PV ($)":          round(total_pv, 4),
    })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
