"""
bond.py
=======
Bond Analytics Suite — Redesigned Dashboard

A fixed-income analytics terminal featuring:
    - Horner's Rule O(n) bond pricing engine
    - FRED API integration for live Treasury yields
    - Tabbed layout with Overview, Cash Flows, Scenarios, Performance
    - Terminal-grade data density with monospace tables
    - Hybrid slider + numeric input controls
    - 2D sensitivity heatmap (coupon × yield shift)

Run:
    streamlit run bond.py
"""

import streamlit as st
import numpy as np
import pandas as pd
import time as _time

from fred_client import get_gs10_rate, get_gs10_historical
from normalizer import build_cash_flows
from horner_engine import price_bond

from core.risk import compute_risk_metrics
from core.scenarios import (
    generate_bps_scenarios,
    generate_sensitivity_heatmap,
    duration_convexity_comparison as scenario_dur_conv_comparison,
)

from ui.theme import get_dashboard_css, COLORS
from ui.components import (
    render_hero_kpi,
    render_status_badge,
    render_section_header,
    render_terminal_table,
    render_mini_metric,
    colorize,
)
from ui.charts import (
    create_price_yield_curve,
    create_historical_yield_chart,
    create_cashflow_chart,
    create_benchmark_chart,
    create_sensitivity_heatmap,
)


# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bond Analytics Terminal",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject Theme CSS ──────────────────────────────────────────────────────────
st.markdown(get_dashboard_css(), unsafe_allow_html=True)


# ── Cached API Fetches ────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def fetch_live_gs10_rate():
    """Fetch and cache live GS10 yield from FRED API.

    Returns (rate_decimal, fetched_at_utc_str) so the UI can show
    when the data was last retrieved vs. served from cache.
    """
    import datetime
    rate = get_gs10_rate()
    fetched_at = datetime.datetime.utcnow().strftime("%H:%M UTC")
    return rate, fetched_at


@st.cache_data(ttl=3600)
def fetch_gs10_historical(limit=250):
    """Fetch and cache historical GS10 yield data from FRED API."""
    return get_gs10_historical(limit=limit)


# ── Bond Presets ──────────────────────────────────────────────────────────────
PRESETS = {
    "Custom": None,
    "US 10Y T-Note": {"face": 1000.0, "coupon": 4.25, "years": 10.0, "freq": 2, "currency": "USD"},
    "US 30Y T-Bond": {"face": 1000.0, "coupon": 4.50, "years": 30.0, "freq": 2, "currency": "USD"},
    "US 5Y T-Note":  {"face": 1000.0, "coupon": 4.00, "years": 5.0,  "freq": 2, "currency": "USD"},
    "Corp BBB 5Y":   {"face": 1000.0, "coupon": 5.75, "years": 5.0,  "freq": 2, "currency": "USD"},
    "Corp A 10Y":    {"face": 1000.0, "coupon": 5.00, "years": 10.0, "freq": 2, "currency": "USD"},
    # ── Philippine Government Securities (BSP, per-₱100 par convention) ──
    "─── PH Benchmark Bonds ───": None,
    "FXTN 07-65 (3.750%/2Y)":  {"face": 100.0, "coupon": 3.750, "years": 2.0,  "freq": 2, "currency": "PHP"},
    "FXTN 10-73 (6.375%/9Y)":  {"face": 100.0, "coupon": 6.375, "years": 9.0,  "freq": 2, "currency": "PHP"},
    "FXTN 07-71 (6.125%/4Y)":  {"face": 100.0, "coupon": 6.125, "years": 4.0,  "freq": 2, "currency": "PHP"},
    "FXTN 07-71 (6.625%/7Y)":  {"face": 100.0, "coupon": 6.625, "years": 7.0,  "freq": 2, "currency": "PHP"},
    "FXTN 20-20 (3.625%/7Y)":  {"face": 100.0, "coupon": 3.625, "years": 7.0,  "freq": 2, "currency": "PHP"},
    "FXTN 20-27 (6.875%/18Y)": {"face": 100.0, "coupon": 6.875, "years": 18.0, "freq": 2, "currency": "PHP"},
    "FXTN 25-12 (6.375%/23Y)": {"face": 100.0, "coupon": 6.375, "years": 23.0, "freq": 2, "currency": "PHP"},
}


# ── Session State Initialization ──────────────────────────────────────────────
if "preset_selection" not in st.session_state:
    st.session_state.preset_selection = "Custom"
if "currency" not in st.session_state:
    st.session_state.currency = "USD"
if "face_value" not in st.session_state:
    st.session_state.face_value = 1000.0
if "coupon_slider" not in st.session_state:
    st.session_state.coupon_slider = 5.0
if "coupon_input" not in st.session_state:
    st.session_state.coupon_input = 5.0
if "ym_slider" not in st.session_state:
    st.session_state.ym_slider = 10.0
if "ym_input" not in st.session_state:
    st.session_state.ym_input = 10.0
if "frequency" not in st.session_state:
    st.session_state.frequency = 2
if "ytm_slider" not in st.session_state:
    st.session_state.ytm_slider = 4.0
if "ytm_input" not in st.session_state:
    st.session_state.ytm_input = 4.0

# ── State Callbacks ───────────────────────────────────────────────────────────
def on_preset_change():
    preset = PRESETS[st.session_state.preset_selection]
    if preset is not None:
        st.session_state.face_value   = preset["face"]
        st.session_state.coupon_slider = preset["coupon"]
        st.session_state.coupon_input  = preset["coupon"]
        st.session_state.ym_slider     = float(preset["years"])
        st.session_state.ym_input      = float(preset["years"])
        st.session_state.frequency     = preset["freq"]
        st.session_state.currency      = preset.get("currency", "USD")
    else:
        # Divider row selected — treat as Custom, no changes
        st.session_state.preset_selection = "Custom"

def on_face_change():
    st.session_state.preset_selection = "Custom"

def on_currency_change():
    st.session_state.preset_selection = "Custom"

def on_bsp_mode_activate():
    """BSP Mode: set face=100, currency=PHP, freq=Semi.

    Note: preset_selection is NOT reset here — it is a widget-owned key
    and cannot be written outside of its on_change callback.
    """
    st.session_state.face_value = 100.0
    st.session_state.currency   = "PHP"
    st.session_state.frequency  = 2

def on_coupon_slider_change():
    st.session_state.coupon_input = st.session_state.coupon_slider
    st.session_state.preset_selection = "Custom"

def on_coupon_input_change():
    val = min(max(st.session_state.coupon_input, 0.5), 20.0)
    st.session_state.coupon_input = val
    st.session_state.coupon_slider = val
    st.session_state.preset_selection = "Custom"

def on_ym_slider_change():
    st.session_state.ym_input = st.session_state.ym_slider
    st.session_state.preset_selection = "Custom"

def on_ym_input_change():
    val = min(max(float(st.session_state.ym_input), 0.5), 30.0)
    # Snap to nearest 0.5-year step
    val = round(val * 2) / 2
    st.session_state.ym_input = val
    st.session_state.ym_slider = val
    st.session_state.preset_selection = "Custom"

def on_frequency_change():
    st.session_state.preset_selection = "Custom"

def on_ytm_slider_change():
    st.session_state.ytm_input = st.session_state.ytm_slider

def on_ytm_input_change():
    val = min(max(st.session_state.ytm_input, 0.1), 20.0)
    st.session_state.ytm_input = val
    st.session_state.ytm_slider = val


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Bond Parameters (Hybrid Controls)
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    # ── Title ──
    st.markdown("""
    <div style="padding: 4px 0 12px 0; border-bottom: 1px solid #1e293b; margin-bottom: 12px;">
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="font-size:1.3rem;">◆</span>
            <span style="font-size:0.95rem; font-weight:700; color:#f1f5f9; letter-spacing:-0.01em;">
                Bond Analytics
            </span>
        </div>
        <div style="font-size:0.62rem; color:#64748b; letter-spacing:0.04em; margin-top:2px;">
            FIXED-INCOME VALUATION ENGINE
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Quick Preset ──
    st.markdown("## Presets")
    st.selectbox(
        "Quick Preset",
        options=list(PRESETS.keys()),
        key="preset_selection",
        on_change=on_preset_change,
        label_visibility="collapsed",
    )

    # ── Currency + BSP Mode ──
    st.markdown("## Currency")
    cur_col1, cur_col2 = st.columns([1, 1])
    with cur_col1:
        _ccy_options = ["USD", "PHP"]
        _ccy_selected = st.radio(
            "Currency",
            options=_ccy_options,
            index=_ccy_options.index(st.session_state.currency),
            horizontal=True,
            label_visibility="collapsed",
        )
        # Sync return value → session state (no key= binding, so external writes are safe)
        if _ccy_selected != st.session_state.currency:
            st.session_state.currency = _ccy_selected
            # Note: do NOT write st.session_state.preset_selection here —
            # that key is owned by the selectbox widget above and cannot
            # be set outside of its on_change callback.
    with cur_col2:
        if st.button(
            "₱ BSP Mode",
            help="Sets Face=₱100, Currency=PHP, Freq=Semi — matches BSP per-par quote convention",
            use_container_width=True,
        ):
            on_bsp_mode_activate()
            st.rerun()

    # BSP Mode hint
    if st.session_state.currency == "PHP" and abs(st.session_state.face_value - 100.0) < 0.01:
        st.markdown(
            '<div style="font-size:0.68rem; color:#38bdf8; background:#0f172a; '
            'border:1px solid #1e3a5f; border-radius:4px; padding:5px 8px; margin-top:2px;">'
            '₱ BSP Mode active — enter <strong>Ask Yield</strong> as YTM to match BSP table prices'
            '</div>',
            unsafe_allow_html=True,
        )


    st.markdown("## Parameters")

    # ── Face Value ──
    _ccy = st.session_state.currency
    _sym = "₱" if _ccy == "PHP" else "$"
    _fv_label = f"Face Value ({_ccy})"
    _fv_step  = 1.0  if _ccy == "PHP" else 100.0   # PHP bonds often use per-100 par
    face_value = st.number_input(
        _fv_label,
        min_value=1.0,
        max_value=10_000_000.0,
        key="face_value",
        on_change=on_face_change,
        step=_fv_step,
        format="%.2f",
    )

    # ── Coupon Rate: Slider + Number Input ──
    st.markdown(
        '<div style="font-size:0.78rem; font-weight:500; color:#94a3b8; margin-bottom:4px;">'
        'Annual Coupon Rate (%)</div>',
        unsafe_allow_html=True,
    )
    cr_col1, cr_col2 = st.columns([2.5, 1])
    with cr_col1:
        st.slider(
            "coupon_s",
            min_value=0.5, max_value=20.0,
            step=0.01,
            key="coupon_slider",
            on_change=on_coupon_slider_change,
            label_visibility="collapsed",
        )
    with cr_col2:
        coupon_pct = st.number_input(
            "coupon_n",
            min_value=0.5, max_value=20.0,
            step=0.01,
            format="%.3f",
            key="coupon_input",
            on_change=on_coupon_input_change,
            label_visibility="collapsed",
        )
    annual_coupon_rate = coupon_pct / 100.0

    # ── Years to Maturity: Slider + Number Input ──
    st.markdown(
        '<div style="font-size:0.78rem; font-weight:500; color:#94a3b8; margin-bottom:4px;">'
        'Years to Maturity</div>',
        unsafe_allow_html=True,
    )
    ym_col1, ym_col2 = st.columns([2.5, 1])
    with ym_col1:
        st.slider(
            "ym_s",
            min_value=0.5, max_value=30.0,
            step=0.5,
            key="ym_slider",
            on_change=on_ym_slider_change,
            label_visibility="collapsed",
        )
    with ym_col2:
        years_to_maturity = st.number_input(
            "ym_n",
            min_value=0.5, max_value=30.0,
            step=0.5,
            format="%.1f",
            key="ym_input",
            on_change=on_ym_input_change,
            label_visibility="collapsed",
        )

    # ── Coupon Frequency: Segmented Control ──
    frequency = st.radio(
        "Coupon Frequency",
        options=[1, 2, 4, 12],
        format_func=lambda f: {1: "Annual", 2: "Semi", 4: "Qtr", 12: "Monthly"}[f],
        key="frequency",
        on_change=on_frequency_change,
        horizontal=True,
    )

    st.divider()

    # ── Benchmark Settings ──
    st.markdown("## Benchmark")
    timeit_reps = st.select_slider(
        "Timing Repeats",
        options=[1_000, 5_000, 10_000, 50_000],
        value=10_000,
    )


# ══════════════════════════════════════════════════════════════════════════════
# HEADER — Title + FRED API Control Box (top-right of main container)
# ══════════════════════════════════════════════════════════════════════════════
col_title, col_controls = st.columns([1.8, 1.2])

with col_title:
    st.markdown(f"""
    <div style="margin-top: 2px;">
        <div class="app-title" style="font-size:1.35rem; font-weight:700; color:#f1f5f9;
                    letter-spacing:-0.02em; display:flex; align-items:center; gap:8px;">
            <span style="font-size:1.3rem;">◆</span> Bond Analytics Terminal
        </div>
        <div style="color:{COLORS['text_muted']}; font-size:0.72rem; letter-spacing:0.02em; margin-top:3px;">
            Horner's Rule O(n) Engine &bull; FRED API Integration &bull;
            {years_to_maturity}Y {coupon_pct:.2f}% {{
                {{1:'Annual',2:'Semi-Annual',4:'Quarterly',12:'Monthly'}}[frequency]
            }} &bull; FV {_sym}{face_value:,.0f} ({st.session_state.currency})
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_controls:
    with st.container(border=True):
        c_toggle, c_status = st.columns([1.6, 1.0])
        with c_toggle:
            use_live = st.toggle("Live FRED GS10 Yield", value=False)
        with c_status:
            if use_live:
                try:
                    _rate, _ts = fetch_live_gs10_rate()
                    render_status_badge(connected=True)
                except Exception:
                    render_status_badge(connected=False)
            else:
                render_status_badge(connected=False)

        if use_live:
            try:
                live_ytm, fetched_at = fetch_live_gs10_rate()
                annual_yield = live_ytm
                ytm_pct = live_ytm * 100
                st.markdown(
                    f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:0.82rem; '
                    f'color:{COLORS["positive"]}; margin-top:4px;">'
                    f'FRED GS10 Rate: <strong>{live_ytm:.4%}</strong>'
                    f'<span style="color:{COLORS["text_muted"]}; font-size:0.70rem; margin-left:8px;">'
                    f'fetched {fetched_at} &bull; cached 1h</span></div>',
                    unsafe_allow_html=True,
                )
            except Exception:
                st.error("FRED API call failed. Using fallback 4.50%")
                annual_yield = 0.045
                ytm_pct = 4.5
        else:
            # Manual YTM input — slider + number input side by side
            st.markdown(
                '<div style="font-size:0.75rem; font-weight:500; color:#94a3b8; '
                'margin-bottom:2px; margin-top:4px;">Yield to Maturity (YTM) (%)</div>',
                unsafe_allow_html=True,
            )
            ytm_col1, ytm_col2 = st.columns([2.5, 1])
            with ytm_col1:
                st.slider(
                    "ytm_s",
                    min_value=0.10, max_value=20.0,
                    step=0.01,
                    key="ytm_slider",
                    on_change=on_ytm_slider_change,
                    label_visibility="collapsed",
                )
            with ytm_col2:
                ytm_pct = st.number_input(
                    "ytm_n",
                    min_value=0.10, max_value=20.0,
                    step=0.01,
                    format="%.3f",
                    key="ytm_input",
                    on_change=on_ytm_input_change,
                    label_visibility="collapsed",
                )
            annual_yield = ytm_pct / 100.0

st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# CORE COMPUTATION
# ══════════════════════════════════════════════════════════════════════════════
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
    st.error(f"⚠ Configuration error: {e}")
    st.stop()

# ── Risk Metrics ──
risk = compute_risk_metrics(
    price=result.price_horner,
    face_value=face_value,
    cash_flows=cash_flows,
    r_period=r_period,
    frequency=frequency,
    annual_yield=annual_yield,
    macaulay_duration_periods=result.macaulay_duration,
)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN CONTENT — Tabbed Layout
# ══════════════════════════════════════════════════════════════════════════════
tab_overview, tab_cashflow, tab_scenarios, tab_performance = st.tabs([
    "⬡ Overview",
    "⬡ Cash Flows",
    "⬡ Scenario Analysis",
    "⬡ Performance Benchmarks",
])


# ── TAB 1: OVERVIEW ──────────────────────────────────────────────────────────
with tab_overview:
    # KPI Row: Hero + Secondary metrics
    kpi_hero, kpi_2, kpi_3, kpi_4, kpi_5, kpi_6 = st.columns([1.4, 1, 1, 1, 1, 0.8])

    with kpi_hero:
        render_hero_kpi(
            price=result.price_horner,
            premium=risk.premium,
            premium_pct=risk.premium_pct,
            classification=risk.classification,
            currency_symbol=_sym,
            face_value=face_value,
        )

    with kpi_2:
        st.metric(
            "Macaulay Duration",
            f"{risk.macaulay_duration_yrs:.4f} yrs",
        )

    with kpi_3:
        st.metric(
            "Modified Duration",
            f"{risk.modified_duration:.4f} yrs",
            f"↑ DV01: ${risk.dv01:.2f}",
        )

    with kpi_4:
        st.metric(
            "Convexity",
            f"{risk.convexity:.4f}",
        )

    with kpi_5:
        st.metric(
            "YTM",
            f"{annual_yield:.4%}",
        )

    with kpi_6:
        st.metric(
            "Periods (n)",
            str(result.n_periods),
            f"↑ {frequency} payments/yr",
        )

    # Market Analysis Charts
    render_section_header("Market Analysis & Curves", icon="◇")
    chart_left, chart_right = st.columns(2)

    with chart_left:
        fig_py = create_price_yield_curve(
            face_value=face_value,
            annual_coupon_rate=annual_coupon_rate,
            years_to_maturity=years_to_maturity,
            frequency=frequency,
            annual_yield=annual_yield,
            current_price=result.price_horner,
            coupon_pct=coupon_pct,
        )
        st.plotly_chart(fig_py, use_container_width=True)

    with chart_right:
        # Fetch enough monthly obs to cover the bond's full maturity window
        # (GS10 is monthly: 12 obs/yr). Add a 6-month buffer.
        hist_limit = max(36, years_to_maturity * 12 + 6)
        historical_obs = fetch_gs10_historical(limit=hist_limit)
        if historical_obs:
            fig_hist = create_historical_yield_chart(
                historical_obs, annual_yield, years_to_maturity=years_to_maturity
            )
            st.plotly_chart(fig_hist, use_container_width=True)
        else:
            st.info("Historical GS10 data unavailable — FRED API key not configured or offline.")


# ── TAB 2: CASH FLOWS ────────────────────────────────────────────────────────
with tab_cashflow:
    render_section_header("Cash Flow Distribution", icon="▸")

    cf_chart_col, cf_table_col = st.columns([1.2, 1])

    with cf_chart_col:
        fig_cf = create_cashflow_chart(cash_flows, r_period, frequency=frequency, years_to_maturity=years_to_maturity)
        st.plotly_chart(fig_cf, use_container_width=True)

    with cf_table_col:
        render_section_header("Full Cash Flow Schedule", icon="▸")

        n_periods = len(cash_flows)
        x_factor = 1.0 / (1.0 + r_period)
        freq_label = {1: "Year", 2: "Half-Yr", 4: "Quarter", 12: "Month"}.get(frequency, "Period")

        cf_headers = [freq_label, "CF (USD)", "DF", "PV (USD)", "Cum PV"]
        cf_rows = []
        total_pv = 0.0
        for t, cf in enumerate(cash_flows, 1):
            df_ = 1.0 / (1.0 + r_period) ** t
            pv = cf * df_
            total_pv += pv
            cf_rows.append([
                str(t),
                f"{cf:,.4f}",
                f"{df_:.6f}",
                f"{pv:,.4f}",
                f"{total_pv:,.4f}",
            ])

        render_terminal_table(cf_headers, cf_rows)

    # Download button
    rows_data = []
    total_pv = 0.0
    _ccy_label = st.session_state.currency
    for t, cf in enumerate(cash_flows, 1):
        df_ = 1.0 / (1.0 + r_period) ** t
        pv = cf * df_
        total_pv += pv
        rows_data.append({
            freq_label: t,
            f"Cash Flow ({_ccy_label})": round(cf, 4),
            "Discount Factor": round(df_, 8),
            f"PV ({_ccy_label})": round(pv, 4),
            f"Cumulative PV ({_ccy_label})": round(total_pv, 4),
        })

    cf_df = pd.DataFrame(rows_data)
    csv_bytes = cf_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⤓ Download Cash Flow Schedule (CSV)",
        data=csv_bytes,
        file_name=f"bond_cashflows_{_ccy_label}_fv{int(face_value)}_c{coupon_pct}_y{years_to_maturity}yr.csv",
        mime="text/csv",
    )



# ── TAB 3: SCENARIO ANALYSIS ─────────────────────────────────────────────────
with tab_scenarios:
    render_section_header("Yield Shift Sensitivity Matrix", icon="▸")

    scn_left, scn_right = st.columns([1, 1])

    # Left: BPS Shift Table (Terminal Style)
    with scn_left:
        scenarios = generate_bps_scenarios(
            base_price=result.price_horner,
            face_value=face_value,
            annual_coupon_rate=annual_coupon_rate,
            years_to_maturity=years_to_maturity,
            frequency=frequency,
            annual_yield=annual_yield,
        )

        headers = ["Shift", "New YTM", "Price", "Δ USD", "Δ %", "Impact"]
        rows = []
        current_idx = None
        for i, s in enumerate(scenarios):
            if s["status"] == "Invalid":
                rows.append([
                    f"{s['shift_bps']:+d} bps",
                    '<span class="muted">N/A</span>',
                    '<span class="muted">—</span>',
                    '<span class="muted">—</span>',
                    '<span class="muted">—</span>',
                    '<span class="muted">Invalid</span>',
                ])
            elif s["status"] == "Current":
                current_idx = i
                rows.append([
                    "0 bps",
                    f"{s['new_ytm']:.4%}",
                    f"${s['new_price']:,.2f}",
                    '<span class="muted">—</span>',
                    '<span class="muted">—</span>',
                    '<span style="color:#6366f1;">● Current</span>',
                ])
            else:
                rows.append([
                    f"{s['shift_bps']:+d} bps",
                    f"{s['new_ytm']:.4%}",
                    f"${s['new_price']:,.2f}",
                    colorize(s["delta_usd"], fmt="+,.2f"),
                    colorize(s["delta_pct"], fmt="+.3f"),
                    f'<span class="{"positive" if s["status"] == "Gain" else "negative"}">'
                    f'{"▲" if s["status"] == "Gain" else "▼"} {s["status"]}</span>',
                ])

        render_terminal_table(headers, rows, highlight_row=current_idx)

    # Right: Sensitivity Heatmap
    with scn_right:
        heatmap_data = generate_sensitivity_heatmap(
            face_value=face_value,
            years_to_maturity=years_to_maturity,
            frequency=frequency,
            base_yield=annual_yield,
        )

        fig_hm = create_sensitivity_heatmap(
            coupon_rates=heatmap_data["coupon_rates"],
            bps_shifts=heatmap_data["bps_shifts"],
            deltas_pct=heatmap_data["deltas_pct"],
        )
        st.plotly_chart(fig_hm, use_container_width=True)

    # Duration vs Convexity Comparison
    render_section_header("Second-Order Sensitivity (Convexity)", icon="▸")

    st.markdown(
        f"The second-order derivative of the Price-Yield curve represents the curvature. "
        f"The calculated convexity of **{risk.convexity:.6f}** shows that for significant "
        f"rate fluctuations, the duration approximation will understate the new price. "
        f"For a yield shift of Δy, the estimated price change is:"
    )
    st.latex(r"\Delta P \approx -D_{Mod} \cdot P \cdot \Delta y + \frac{1}{2} \cdot C \cdot P \cdot (\Delta y)^2")

    comp_rows = scenario_dur_conv_comparison(
        base_price=result.price_horner,
        modified_dur=risk.modified_duration,
        convexity=risk.convexity,
        face_value=face_value,
        annual_coupon_rate=annual_coupon_rate,
        years_to_maturity=years_to_maturity,
        frequency=frequency,
        annual_yield=annual_yield,
    )

    comp_headers = ["Yield Shift", "Actual Δ%", "Duration Est.", "Dur+Conv Est.", "Err (Dur)", "Err (Conv)"]
    comp_table_rows = []
    for r_row in comp_rows:
        comp_table_rows.append([
            r_row["shift_label"],
            colorize(r_row["actual_pct"], fmt="+.4f"),
            colorize(r_row["linear_pct"], fmt="+.4f"),
            colorize(r_row["convex_pct"], fmt="+.4f"),
            f'{r_row["error_duration"]:.4f}',
            f'{r_row["error_convexity"]:.4f}',
        ])

    render_terminal_table(comp_headers, comp_table_rows)


# ── TAB 4: PERFORMANCE BENCHMARKS ────────────────────────────────────────────
with tab_performance:
    render_section_header("Horner vs Naive Algorithm Benchmark", icon="▸")

    perf_left, perf_right = st.columns([1, 1])

    with perf_left:
        perf_headers = ["Metric", "Horner O(n)", "Naive O(n²)"]
        perf_rows = [
            [
                "Operations",
                f'<span class="positive">{result.ops_horner}</span>',
                f'<span class="negative">{result.ops_naive}</span>',
            ],
            [
                "Time (µs)",
                f'<span class="positive">{result.time_horner_us:.3f}</span>',
                f'<span class="negative">{result.time_naive_us:.3f}</span>',
            ],
            [
                "Price ($)",
                f"${result.price_horner:,.6f}",
                f"${result.price_naive:,.6f}",
            ],
            [
                "Δ Price",
                f"${abs(result.price_horner - result.price_naive):.2e}",
                "",
            ],
            [
                "Speedup",
                f'<span class="positive">{result.speedup():.2f}×</span>',
                '<span class="muted">baseline</span>',
            ],
        ]
        render_terminal_table(perf_headers, perf_rows)

        ops_reduction = ((result.ops_naive - result.ops_horner) / result.ops_naive) * 100
        st.markdown(
            f'<div style="margin-top:8px; font-family:\'JetBrains Mono\',monospace; '
            f'font-size:0.72rem; color:{COLORS["text_muted"]};">'
            f'Workload reduction: <span style="color:{COLORS["positive"]};">{ops_reduction:.1f}%</span> '
            f'fewer operations &bull; {timeit_reps:,} timing iterations'
            f'</div>',
            unsafe_allow_html=True,
        )

    with perf_right:
        fig_bench = create_benchmark_chart(
            result.time_horner_us,
            result.time_naive_us,
            result.n_periods,
        )
        st.plotly_chart(fig_bench, use_container_width=True)

    # Mathematical Derivation
    render_section_header("Mathematical Complexity Derivation", icon="▸")

    with st.expander("View mathematical derivation", expanded=False):
        st.markdown(r"""
### Bond Pricing as Polynomial Evaluation

A coupon-bearing bond's price is the sum of discounted cash flows:

$$P = \sum_{t=1}^{n} \frac{CF_t}{(1 + r)^t}$$

Let $x = \frac{1}{1 + r}$. The price becomes a polynomial in $x$:

$$P = CF_1 x^1 + CF_2 x^2 + \dots + CF_n x^n$$

---

### Horner's Rule - Nested Factorisation

Instead of computing each $x^t$ independently ($\mathcal{O}(n^2)$ total multiplications), we nest:

$$P = x \left( CF_1 + x \left( CF_2 + x \left( \dots + x \cdot CF_n \right) \right) \right)$$

**Algorithm** (right-to-left, single pass):

1. $\text{acc} \leftarrow 0$
2. **for** $i$ from $n$ down to $1$: $\;\text{acc} \leftarrow \text{acc} \cdot x + CF_i$
3. $P \leftarrow \text{acc} \cdot x$

---

### Complexity

| Metric | Naive | Horner | Reduction |
|:---|:---|:---|:---|
| **Multiplications** | $\frac{n(n+1)}{2}$ | $n + 1$ | $\mathcal{O}(n^2) \to \mathcal{O}(n)$ |
| **Additions** | $n$ | $n$ | Equivalent |
""" + f"""
For the current configuration ($n = {result.n_periods}$):
- **Horner**: {result.ops_horner} operations
- **Naive**: {result.ops_naive} operations
- **Reduction**: {ops_reduction:.2f}%
""")
