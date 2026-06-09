"""
bond.py
=======
Fixed-Income Bond Analytics Suite — Modernized Streamlit Dashboard

Run with:
    streamlit run bond.py

Requires the three backend modules in the same directory:
    fred_client.py  |  normalizer.py  |  horner_engine.py
"""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from fred_client   import get_gs10_rate, get_gs10_historical
from normalizer    import build_cash_flows
from horner_engine import price_bond

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bond Analytics Suite",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Caching API Fetches to Optimize Performance ────────────────────────────────
@st.cache_data(ttl=3600)
def fetch_live_gs10_rate():
    """Fetch and cache live GS10 yield from FRED API."""
    return get_gs10_rate()

@st.cache_data(ttl=3600)
def fetch_gs10_historical(limit=250):
    """Fetch and cache historical GS10 yield data from FRED API."""
    return get_gs10_historical(limit=limit)

# ── Injected CSS — Modern Dark Dashboard Theme (Stripe/Google Analytics inspired)
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

  /* Global Typography */
  html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color: #f8fafc;
  }

  /* Main background & margins */
  .stApp {
    background-color: #0b0f19;
    min-height: 100vh;
  }

  .block-container {
    padding-top: 1.0rem !important;
    padding-bottom: 1.0rem !important;
  }

  [data-testid="stHeader"] {
    background: transparent !important;
  }

  /* Sidebar styling */
  [data-testid="stSidebar"] {
    background-color: #0f172a;
    border-right: 1px solid #1e293b;
  }
  
  [data-testid="stSidebar"] .stMarkdown h1,
  [data-testid="stSidebar"] .stMarkdown h2,
  [data-testid="stSidebar"] .stMarkdown h3 {
    color: #3b82f6;
  }

  /* Metric cards - clean flat design */
  [data-testid="metric-container"] {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 16px 20px !important;
    box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1);
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }
  
  [data-testid="metric-container"]:hover {
    border-color: #475569;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1);
  }
  
  [data-testid="stMetricValue"] {
    font-size: 1.5rem !important;
    font-weight: 700 !important;
    color: #f8fafc !important;
  }
  
  [data-testid="stMetricLabel"] {
    color: #94a3b8 !important;
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em !important;
    text-transform: uppercase !important;
  }
  
  [data-testid="stMetricDelta"] {
    font-size: 0.8rem !important;
    font-weight: 500 !important;
  }

  /* Custom section headers */
  .dashboard-section-header {
    font-size: 1.1rem;
    font-weight: 600;
    color: #f8fafc;
    letter-spacing: 0.025em;
    margin-top: 1.5rem;
    margin-bottom: 0.75rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #1e293b;
  }

  /* Custom table styling override */
  .stDataFrame div {
    border-color: #1e293b !important;
  }

  /* Expander styling */
  [data-testid="stExpander"] {
    background-color: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 8px;
  }

  /* Dashboard Header */
  .dashboard-header {
    padding: 1.5rem 0;
    border-bottom: 1px solid #1e293b;
    margin-bottom: 2.0rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .dashboard-title {
    font-size: 1.75rem;
    font-weight: 700;
    color: #f8fafc;
    margin: 0;
    letter-spacing: -0.025em;
  }
  
  .dashboard-subtitle {
    color: #94a3b8;
    font-size: 0.875rem;
    margin-top: 0.25rem;
  }

  .status-badge {
    display: inline-flex;
    align-items: center;
    padding: 4px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 500;
    background-color: rgba(16, 185, 129, 0.1);
    color: #10b981;
    border: 1px solid rgba(16, 185, 129, 0.2);
  }
  
  .status-badge-offline {
    display: inline-flex;
    align-items: center;
    padding: 4px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 500;
    background-color: rgba(148, 163, 184, 0.1);
    color: #94a3b8;
    border: 1px solid rgba(148, 163, 184, 0.2);
  }

  /* Tabs styling */
  .stTabs [data-baseweb="tab-list"] {
    gap: 24px;
    border-bottom: 1px solid #1e293b;
  }
  
  .stTabs [data-baseweb="tab"] {
    height: 40px;
    white-space: pre-wrap;
    background-color: transparent;
    border: none;
    color: #94a3b8;
    font-weight: 500;
    font-size: 0.875rem;
    padding: 0 4px;
    transition: color 0.15s ease;
  }
  
  .stTabs [data-baseweb="tab"]:hover {
    color: #f8fafc;
  }
  
  .stTabs [aria-selected="true"] {
    color: #3b82f6 !important;
    border-bottom: 2px solid #3b82f6 !important;
    font-weight: 600 !important;
  }
</style>
""", unsafe_allow_html=True)

# ── Sidebar inputs ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## Bond Parameters")

    face_value = st.number_input(
        "Face Value (USD)", min_value=100.0, max_value=1_000_000.0,
        value=1_000.0, step=100.0,
    )

    coupon_pct = st.slider("Annual Coupon Rate (%)", 0.5, 20.0, 5.0, 0.25)
    annual_coupon_rate = coupon_pct / 100.0

    years_to_maturity = st.slider("Years to Maturity", 1, 30, 10)

    frequency = st.selectbox(
        "Coupon Frequency",
        options=[1, 2, 4, 12],
        format_func=lambda f: {1: "Annual", 2: "Semi-Annual", 4: "Quarterly", 12: "Monthly"}[f],
        index=1,
    )

    st.divider()
    st.markdown("##### Benchmark Settings")
    timeit_reps = st.select_slider(
        "Timing Repeats",
        options=[1_000, 5_000, 10_000, 50_000],
        value=10_000,
    )

# ── Header Layout (Title + FRED Control Box) ───────────────────────────────────
col_title, col_controls = st.columns([1.8, 1.2])

with col_title:
    st.markdown("""
    <div style="margin-top: 5px;">
      <h1 class="dashboard-title" style="margin-top: 0px; margin-bottom: 5px;">Bond Analytics Suite</h1>
      <p class="dashboard-subtitle" style="margin-top: 0px; margin-bottom: 0px;">
        Fixed-Income Valuation Engine &bull; Horner's Rule O(n) &bull; Portfolio Metrics
      </p>
    </div>
    """, unsafe_allow_html=True)

with col_controls:
    # Interactive yield control panel
    with st.container(border=True):
        c_toggle, c_status = st.columns([1.6, 1.0])
        with c_toggle:
            use_live = st.toggle("Live FRED GS10 Yield", value=False)
        with c_status:
            # We will show the connection status badge
            if use_live:
                try:
                    # Test fetch
                    fetch_live_gs10_rate()
                    st.markdown('<div style="text-align:right;"><span class="status-badge">FRED: Connected</span></div>', unsafe_allow_html=True)
                except Exception:
                    st.markdown('<div style="text-align:right;"><span class="status-badge-offline">FRED: Offline</span></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="text-align:right;"><span class="status-badge-offline">FRED: Manual</span></div>', unsafe_allow_html=True)
        
        if use_live:
            try:
                with st.spinner("Fetching GS10..."):
                    live_ytm = fetch_live_gs10_rate()
                st.markdown(f"FRED GS10 Rate: **{live_ytm:.4%}**")
                annual_yield = live_ytm
                ytm_pct = live_ytm * 100
            except Exception:
                st.error("FRED API call failed. Using fallback 4.50%")
                annual_yield = 0.045
                ytm_pct = 4.5
        else:
            ytm_pct = st.slider("Yield to Maturity (YTM) (%)", 0.5, 20.0, 4.0, 0.25)
            annual_yield = ytm_pct / 100.0

st.divider()

# ── Core Pricing Execution ─────────────────────────────────────────────────────
try:
    cash_flows, r_period = build_cash_flows(
        face_value=face_value,
        annual_coupon_rate=annual_coupon_rate,
        years_to_maturity=years_to_maturity,
        frequency=frequency,
        annual_yield=annual_yield,
    )
    result = price_bond(cash_flows, r_period, timeit_repeats=timeit_reps)
except ValueError as e:
    st.error(f"Input configuration error: {e}")
    st.stop()

# ── Derived Metrics ────────────────────────────────────────────────────────────
macaulay_yrs   = result.macaulay_duration / frequency
modified_dur   = macaulay_yrs / (1 + annual_yield / frequency)
dollar_dur     = modified_dur * result.price_horner / 100.0   # DV01 proxy
premium        = result.price_horner - face_value
premium_pct    = (premium / face_value) * 100.0

# Convexity — second-order price sensitivity
x_factor = 1.0 / (1.0 + r_period)
n_periods = len(cash_flows)
convexity_sum = sum(
    t * (t + 1) * cash_flows[t - 1] * (x_factor ** (t + 2))
    for t in range(1, n_periods + 1)
)
convexity = convexity_sum / result.price_horner

# ── Helper function to customize Plotly styling uniformly ──────────────────────
def customize_plotly_layout(fig, title_text, xaxis_title, yaxis_title, height=350):
    fig.update_layout(
        title=dict(
            text=title_text,
            font=dict(color="#f8fafc", size=14, family="Inter")
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.01)",
        font=dict(color="#94a3b8", family="Inter"),
        legend=dict(
            bgcolor="rgba(15,23,42,0.6)",
            bordercolor="#1e293b",
            borderwidth=1,
            font=dict(color="#f8fafc", size=11)
        ),
        xaxis=dict(
            title=dict(text=xaxis_title, font=dict(color="#94a3b8", size=12)),
            gridcolor="#1e293b",
            zerolinecolor="#1e293b",
            tickfont=dict(color="#94a3b8")
        ),
        yaxis=dict(
            title=dict(text=yaxis_title, font=dict(color="#94a3b8", size=12)),
            gridcolor="#1e293b",
            zerolinecolor="#1e293b",
            tickfont=dict(color="#94a3b8")
        ),
        height=height,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig

# ── Tab Navigation ─────────────────────────────────────────────────────────────
tab_overview, tab_cashflow, tab_scenario, tab_performance = st.tabs([
    "Overview", 
    "Cash Flows", 
    "Scenario Analysis", 
    "Performance Benchmarks"
])

# ───────────────────────────────────────────────────────────────────────────────
# 1. OVERVIEW TAB
# ───────────────────────────────────────────────────────────────────────────────
with tab_overview:
    # KPI row
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric(
        "Bond Price", 
        f"${result.price_horner:,.2f}",
        f"{premium:+,.2f} ({premium_pct:+.2f}%)"
    )
    c2.metric("Macaulay Duration", f"{macaulay_yrs:.4f} yrs")
    c3.metric(
        "Modified Duration", 
        f"{modified_dur:.4f} yrs",
        f"DV01: ${dollar_dur:.2f}"
    )
    c4.metric("Convexity", f"{convexity:.4f}")
    c5.metric("YTM", f"{annual_yield:.4%}")
    c6.metric(
        "Periods (n)", 
        str(result.n_periods),
        f"{frequency} payments/yr"
    )

    st.markdown('<div class="dashboard-section-header">Market Analysis & Curves</div>', unsafe_allow_html=True)
    left, right = st.columns(2)

    # Chart 1: Price-Yield Curve
    with left:
        ys = np.linspace(0.005, 0.15, 300)
        py_prices = []
        for y in ys:
            try:
                c_, r_ = build_cash_flows(face_value, annual_coupon_rate,
                                          years_to_maturity, frequency, float(y))
                py_prices.append(price_bond(c_, r_, timeit_repeats=1).price_horner)
            except ValueError:
                py_prices.append(np.nan)

        fig_py = go.Figure()
        fig_py.add_trace(go.Scatter(
            x=ys * 100, y=py_prices, mode="lines", name="Price",
            line=dict(color="#3b82f6", width=2.5),
        ))
        # Determine non-overlapping positions for YTM and Coupon labels
        if annual_yield * 100 > coupon_pct:
            coupon_pos = "top left"
            ytm_pos = "bottom right"
        else:
            coupon_pos = "top right"
            ytm_pos = "bottom left"

        fig_py.add_hline(
            y=face_value, 
            line=dict(color="rgba(148,163,184,0.4)", dash="dash"),
            annotation_text="Par Value", 
            annotation_font_color="#94a3b8",
            annotation_position="bottom right",
            annotation_bgcolor="rgba(15, 23, 42, 0.85)",
            annotation_bordercolor="#334155",
            annotation_borderwidth=1,
            annotation_borderpad=4
        )
        fig_py.add_vline(
            x=coupon_pct, 
            line=dict(color="rgba(245,158,11,0.4)", dash="dot"),
            annotation_text=f"Coupon: {coupon_pct:.2f}%",
            annotation_font_color="#f59e0b",
            annotation_position=coupon_pos,
            annotation_bgcolor="rgba(15, 23, 42, 0.85)",
            annotation_bordercolor="rgba(245, 158, 11, 0.3)",
            annotation_borderwidth=1,
            annotation_borderpad=4
        )
        fig_py.add_vline(
            x=annual_yield * 100, 
            line=dict(color="rgba(239,68,68,0.5)", dash="solid"),
            annotation_text=f"YTM: {annual_yield:.2%}",
            annotation_font_color="#ef4444",
            annotation_position=ytm_pos,
            annotation_bgcolor="rgba(15, 23, 42, 0.85)",
            annotation_bordercolor="rgba(239, 68, 68, 0.3)",
            annotation_borderwidth=1,
            annotation_borderpad=4
        )
        fig_py.add_trace(go.Scatter(
            x=[annual_yield * 100], y=[result.price_horner],
            mode="markers", name="Current State",
            marker=dict(color="#ef4444", size=10, symbol="circle",
                        line=dict(color="#ffffff", width=1.5)),
        ))
        
        customize_plotly_layout(fig_py, "Price-Yield Relationship", "YTM (%)", "Price (USD)")
        st.plotly_chart(fig_py, width="stretch")

    # Chart 2: Historical Yield (GS10) Trend
    with right:
        # Load historical yield data
        historical_obs = fetch_gs10_historical(limit=250)
        
        if historical_obs:
            df_hist = pd.DataFrame(historical_obs)
            
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Scatter(
                x=df_hist["date"], y=df_hist["value"] * 100,
                mode="lines", name="GS10 Yield",
                line=dict(color="#818cf8", width=2)
            ))
            
            # Horizontal line for current YTM selection
            fig_hist.add_hline(
                y=annual_yield * 100,
                line=dict(color="rgba(239,68,68,0.5)", dash="dash"),
                annotation_text=f"Selected YTM: {annual_yield:.2%}",
                annotation_font_color="#ef4444",
                annotation_position="top right",
                annotation_bgcolor="rgba(15, 23, 42, 0.85)",
                annotation_bordercolor="rgba(239, 68, 68, 0.3)",
                annotation_borderwidth=1,
                annotation_borderpad=4
            )
            
            customize_plotly_layout(
                fig_hist, 
                "Federal Reserve 10-Year Treasury Yield (GS10) Trend", 
                "Date", 
                "Yield (%)"
            )
            st.plotly_chart(fig_hist, width="stretch")
        else:
            # Fallback if API key is missing or offline
            st.info("Historical GS10 data is unavailable because the FRED API key is not configured or network requests are offline. Enable Live GS10 Yield in the sidebar to check connection status.")
            
            # Show a mockup placeholder curve with static data
            mock_dates = [f"2025-0{i}-01" for i in range(1, 10)] + ["2025-10-01", "2025-11-01", "2025-12-01"]
            mock_yields = [3.8, 3.9, 4.1, 4.0, 4.2, 4.3, 4.25, 4.4, 4.5, 4.45, 4.55, 4.48]
            
            fig_mock = go.Figure()
            fig_mock.add_trace(go.Scatter(
                x=mock_dates, y=mock_yields,
                mode="lines", name="Historical Trend (Mock)",
                line=dict(color="rgba(129, 140, 248, 0.4)", width=2, dash="dot")
            ))
            
            customize_plotly_layout(
                fig_mock, 
                "Historical Yield Trend (Reference)", 
                "Timeline", 
                "Yield (%)"
            )
            st.plotly_chart(fig_mock, width="stretch")

# ───────────────────────────────────────────────────────────────────────────────
# 2. CASH FLOWS TAB
# ───────────────────────────────────────────────────────────────────────────────
with tab_cashflow:
    st.markdown('<div class="dashboard-section-header">Cash Flow Distribution</div>', unsafe_allow_html=True)
    
    periods = list(range(1, n_periods + 1))
    pvs = [cf * (x_factor ** t) for t, cf in enumerate(cash_flows, 1)]

    fig_cf = go.Figure()
    fig_cf.add_trace(go.Bar(
        x=periods, y=cash_flows, name="Nominal Cash Flow",
        marker_color="rgba(59, 130, 246, 0.75)",
        marker_line=dict(color="#3b82f6", width=1),
    ))
    fig_cf.add_trace(go.Bar(
        x=periods, y=pvs, name="Present Value of Cash Flow",
        marker_color="rgba(129, 140, 248, 0.75)",
        marker_line=dict(color="#818cf8", width=1),
    ))
    
    customize_plotly_layout(
        fig_cf, 
        "Cash Flows (Nominal vs Present Value)", 
        "Payment Period", 
        "Amount (USD)", 
        height=380
    )
    fig_cf.update_layout(barmode="group")
    st.plotly_chart(fig_cf, width="stretch")

    st.markdown('<div class="dashboard-section-header">Full Cash Flow Schedule</div>', unsafe_allow_html=True)
    
    freq_label = {1: "Year", 2: "Half-Year", 4: "Quarter", 12: "Month"}.get(frequency, "Period")
    rows = []
    total_pv = 0.0
    for t, cf in enumerate(cash_flows, 1):
        df_ = 1.0 / (1.0 + r_period) ** t
        pv = cf * df_
        total_pv += pv
        rows.append({
            freq_label: t,
            "Cash Flow (USD)": round(cf, 4),
            "Discount Factor": round(df_, 8),
            "PV (USD)": round(pv, 4),
            "Cumulative PV (USD)": round(total_pv, 4),
        })

    cf_df = pd.DataFrame(rows)
    st.dataframe(cf_df, width="stretch", hide_index=True)

    csv_bytes = cf_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Cash-Flow Schedule (CSV)",
        data=csv_bytes,
        file_name=f"bond_cashflows_fv{int(face_value)}_c{coupon_pct}_y{int(years_to_maturity)}yr.csv",
        mime="text/csv",
    )

# ───────────────────────────────────────────────────────────────────────────────
# 3. SCENARIO ANALYSIS TAB
# ───────────────────────────────────────────────────────────────────────────────
with tab_scenario:
    st.markdown('<div class="dashboard-section-header">Yield Shift Sensitivity Matrix</div>', unsafe_allow_html=True)
    
    bps_shifts = [-200, -100, -50, 0, +50, +100, +200]
    scenario_rows = []
    for bps in bps_shifts:
        shifted_yield = annual_yield + bps / 10_000.0
        if shifted_yield <= 0:
            scenario_rows.append({
                "Yield Shift":   f"{bps:+d} bps",
                "New YTM":       "N/A",
                "Bond Price":    "—",
                "Price Delta (USD)":   "—",
                "Price Delta (%)":   "—",
                "Status":         "Invalid Yield",
            })
            continue
        try:
            sc, sr = build_cash_flows(face_value, annual_coupon_rate,
                                      years_to_maturity, frequency, shifted_yield)
            sp = price_bond(sc, sr, timeit_repeats=1).price_horner
        except ValueError:
            sp = np.nan

        delta = sp - result.price_horner
        delta_pct = (delta / result.price_horner) * 100

        status = "Current" if bps == 0 else (
            "Price Increase" if delta >= 0 else "Price Decrease"
        )

        scenario_rows.append({
            "Yield Shift":  f"{bps:+d} bps",
            "New YTM":      f"{shifted_yield:.4%}",
            "Bond Price":   f"${sp:,.2f}",
            "Price Delta (USD)":  f"{delta:+,.2f}" if bps != 0 else "—",
            "Price Delta (%)":  f"{delta_pct:+.3f}%" if bps != 0 else "—",
            "Status":        status,
        })

    scenario_df = pd.DataFrame(scenario_rows)
    st.dataframe(
        scenario_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Yield Shift":  st.column_config.TextColumn("Yield Shift"),
            "New YTM":      st.column_config.TextColumn("New YTM"),
            "Bond Price":   st.column_config.TextColumn("Bond Price"),
            "Price Delta (USD)":  st.column_config.TextColumn("Price Delta (USD)"),
            "Price Delta (%)":  st.column_config.TextColumn("Price Delta (%)"),
            "Status":        st.column_config.TextColumn("Impact"),
        }
    )

    st.markdown('<div class="dashboard-section-header">Second-Order Sensitivity (Convexity)</div>', unsafe_allow_html=True)
    st.markdown(
        f"The second-order derivative of the Price-Yield curve represents the curvature of the bond price. "
        f"The calculated convexity of **{convexity:.6f}** shows that for significant interest rate fluctuations, "
        f"the duration approximation will understate the new price. For instance, for a yield shift of $\\Delta y$, the estimated price change is:"
    )
    st.latex(r"\Delta P \approx -D_{Mod} \cdot P \cdot \Delta y + \frac{1}{2} \cdot C \cdot P \cdot (\Delta y)^2")
    
    # Let's show the manual calculation of the shifts using duration vs convexity
    shifts_percentage = [0.01, 0.02]
    comp_rows = []
    for dy in shifts_percentage:
        # positive shift
        actual_up, _ = build_cash_flows(face_value, annual_coupon_rate, years_to_maturity, frequency, annual_yield + dy)
        price_up = price_bond(actual_up, (annual_yield + dy) / frequency, 1).price_horner
        pct_actual_up = (price_up - result.price_horner) / result.price_horner * 100
        
        linear_up = -modified_dur * dy * 100
        convex_up = ( -modified_dur * dy + 0.5 * convexity * (dy ** 2) ) * 100
        
        # negative shift
        actual_dn, _ = build_cash_flows(face_value, annual_coupon_rate, years_to_maturity, frequency, annual_yield - dy)
        price_dn = price_bond(actual_dn, (annual_yield - dy) / frequency, 1).price_horner
        pct_actual_dn = (price_dn - result.price_horner) / result.price_horner * 100
        
        linear_dn = -modified_dur * (-dy) * 100
        convex_dn = ( -modified_dur * (-dy) + 0.5 * convexity * ((-dy) ** 2) ) * 100
        
        comp_rows.append({
            "Yield Shift": f"+{dy*100:.1f}% (+{int(dy*10000)} bps)",
            "Actual Price Change (%)": f"{pct_actual_up:+.4f}%",
            "Duration Approximation (%)": f"{linear_up:+.4f}%",
            "Duration + Convexity (%)": f"{convex_up:+.4f}%"
        })
        comp_rows.append({
            "Yield Shift": f"-{dy*100:.1f}% (-{int(dy*10000)} bps)",
            "Actual Price Change (%)": f"{pct_actual_dn:+.4f}%",
            "Duration Approximation (%)": f"{linear_dn:+.4f}%",
            "Duration + Convexity (%)": f"{convex_dn:+.4f}%"
        })
        
    comp_df = pd.DataFrame(comp_rows)
    st.dataframe(comp_df, width="stretch", hide_index=True)

# ───────────────────────────────────────────────────────────────────────────────
# 4. PERFORMANCE & COMPLEXITY TAB
# ───────────────────────────────────────────────────────────────────────────────
with tab_performance:
    st.markdown('<div class="dashboard-section-header">Horner vs Naive Algorithm Benchmark</div>', unsafe_allow_html=True)
    
    perf_l, perf_r = st.columns([1, 1])
    
    with perf_l:
        pc1, pc2 = st.columns(2)
        pc1.metric(
            "Operations (Horner)", 
            str(result.ops_horner),
            "O(n) - Linear"
        )
        pc2.metric(
            "Operations (Naive)", 
            str(result.ops_naive),
            "O(n2) - Quadratic",
            delta_color="inverse"
        )
        
        pc3, pc4 = st.columns(2)
        pc3.metric("Execution Time (Horner)", f"{result.time_horner_us:.3f} microseconds")
        pc4.metric(
            "Algorithmic Speedup", 
            f"{result.speedup():.2f}x",
            f"{((result.speedup()-1)*100):.1f}% faster"
        )
        
    with perf_r:
        fig_bench = go.Figure()
        fig_bench.add_trace(go.Bar(
            x=["Horner O(n)", "Naive O(n2)"],
            y=[result.time_horner_us, result.time_naive_us],
            marker_color=["rgba(59, 130, 246, 0.8)", "rgba(239, 68, 68, 0.8)"],
            marker_line=dict(color=["#3b82f6", "#ef4444"], width=1.5),
            text=[f"{result.time_horner_us:.3f} microseconds", f"{result.time_naive_us:.3f} microseconds"],
            textposition="outside",
            textfont=dict(color="#f8fafc", size=12),
        ))
        
        customize_plotly_layout(
            fig_bench, 
            f"Execution Time Comparison (n={result.n_periods} periods)", 
            "Algorithm", 
            "Time (microseconds)", 
            height=280
        )
        fig_bench.update_layout(showlegend=False)
        st.plotly_chart(fig_bench, width="stretch")

    st.markdown('<div class="dashboard-section-header">Mathematical Complexity Derivation</div>', unsafe_allow_html=True)
    
    st.markdown(r"""
### Bond Pricing as a Polynomial Evaluation

A coupon-bearing bond's price is the sum of discounted cash flows:

$$P = \sum_{t=1}^{n} \frac{CF_t}{(1 + r)^t}$$

Let the per-period discount factor be $x = \frac{1}{1 + r}$. The price expression expands to:

$$P = CF_1 x^1 + CF_2 x^2 + CF_3 x^3 + \dots + CF_n x^n$$

---

### Horner's Rule — Nested Factorisation

Instead of computing each $x^t$ individually (which takes $\mathcal{O}(n^2)$ total multiplications under naive summation), we nest the polynomial:

$$P = x \left( CF_1 + x \left( CF_2 + x \left( CF_3 + \dots + x \left( CF_{n-1} + x \cdot CF_n \right) \dots \right) \right) \right)$$

Evaluating **right-to-left** in a single pass:

1. Initialize accumulator: $acc = 0$
2. For $i$ from $n$ down to $1$: $acc \leftarrow acc \cdot x + CF_i$
3. Complete final discount: $P \leftarrow acc \cdot x$

---

### Complexity Analysis

| Metric | Naive Summation | Horner's Rule | Complexity Reduction |
| :--- | :--- | :--- | :--- |
| **Multiplications** | $\frac{n(n+1)}{2}$ | $n + 1$ | $\mathcal{O}(n^2) \rightarrow \mathcal{O}(n)$ |
| **Additions** | $n$ | $n$ | Equivalent |

For the selected configuration:
- **Horner's Rule**: Evaluated in """ + str(result.ops_horner) + r""" mathematical operations.
- **Naive Summation**: Evaluated in """ + str(result.ops_naive) + r""" mathematical operations.
- This represents a workload reduction of **""" + f"{((result.ops_naive - result.ops_horner)/result.ops_naive)*100:.2f}" + r"""%**.
""")
