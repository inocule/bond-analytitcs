"""
ui/charts.py
============
Plotly chart factories for the Bond Analytics dashboard.

Each function returns a configured go.Figure matching the dashboard theme.
All charts use the centralized layout defaults from ui.theme.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ui.theme import COLORS, get_plotly_layout_defaults
from normalizer import build_cash_flows
from horner_engine import price_bond


def _apply_layout(fig: go.Figure, **kwargs) -> go.Figure:
    """Apply standard dashboard theme layout to a figure."""
    fig.update_layout(**get_plotly_layout_defaults(**kwargs))
    return fig


def create_price_yield_curve(
    face_value: float,
    annual_coupon_rate: float,
    years_to_maturity: int,
    frequency: int,
    annual_yield: float,
    current_price: float,
    coupon_pct: float,
) -> go.Figure:
    """Create an interactive price-yield relationship chart.

    Shows the convex price-yield curve with annotated current state,
    coupon rate, and par value reference lines.
    """
    c = COLORS
    ys = np.linspace(0.005, 0.18, 350)
    prices = []
    for y in ys:
        try:
            cf, r = build_cash_flows(face_value, annual_coupon_rate,
                                     years_to_maturity, frequency, float(y))
            prices.append(price_bond(cf, r, timeit_repeats=1).price_horner)
        except ValueError:
            prices.append(np.nan)

    fig = go.Figure()

    # Main curve
    fig.add_trace(go.Scatter(
        x=ys * 100, y=prices,
        mode="lines",
        name="Price",
        line=dict(color=c["primary"], width=2.5),
        hovertemplate="YTM: %{x:.2f}%<br>Price: $%{y:,.2f}<extra></extra>",
    ))

    # Par value reference
    fig.add_hline(
        y=face_value,
        line=dict(color="rgba(148,163,184,0.3)", dash="dash", width=1),
        annotation_text="Par",
        annotation_font=dict(color=c["text_muted"], size=10, family="JetBrains Mono"),
        annotation_position="bottom right",
        annotation_bgcolor="rgba(6,9,16,0.8)",
        annotation_bordercolor=c["border_subtle"],
        annotation_borderwidth=1,
        annotation_borderpad=3,
    )

    # Coupon rate reference
    coupon_label_pos = "top left" if annual_yield * 100 > coupon_pct else "top right"
    fig.add_vline(
        x=coupon_pct,
        line=dict(color="rgba(245,158,11,0.35)", dash="dot", width=1),
        annotation_text=f"C: {coupon_pct:.2f}%",
        annotation_font=dict(color=c["warning"], size=10, family="JetBrains Mono"),
        annotation_position=coupon_label_pos,
        annotation_bgcolor="rgba(6,9,16,0.8)",
        annotation_bordercolor="rgba(245,158,11,0.25)",
        annotation_borderwidth=1,
        annotation_borderpad=3,
    )

    # Current YTM reference
    ytm_label_pos = "bottom right" if annual_yield * 100 > coupon_pct else "bottom left"
    fig.add_vline(
        x=annual_yield * 100,
        line=dict(color="rgba(239,68,68,0.4)", width=1.5),
        annotation_text=f"YTM: {annual_yield:.2%}",
        annotation_font=dict(color=c["negative"], size=10, family="JetBrains Mono"),
        annotation_position=ytm_label_pos,
        annotation_bgcolor="rgba(6,9,16,0.8)",
        annotation_bordercolor="rgba(239,68,68,0.25)",
        annotation_borderwidth=1,
        annotation_borderpad=3,
    )

    # Current state marker
    fig.add_trace(go.Scatter(
        x=[annual_yield * 100],
        y=[current_price],
        mode="markers",
        name="Current",
        marker=dict(
            color=c["negative"],
            size=9,
            symbol="circle",
            line=dict(color="#ffffff", width=1.5),
        ),
        hovertemplate="Current Position<br>YTM: %{x:.2f}%<br>Price: $%{y:,.2f}<extra></extra>",
    ))

    _apply_layout(fig, title="Price–Yield Relationship", x_title="YTM (%)", y_title="Price (USD)", height=310)
    fig.update_layout(showlegend=False)
    return fig


def create_historical_yield_chart(
    historical_data: list[dict],
    annual_yield: float,
    years_to_maturity: int = 10,
) -> go.Figure:
    """Create historical GS10 yield trend chart.

    The chart window is trimmed to the trailing N years matching the bond's
    years_to_maturity, so a 10Y bond shows the last 10Y of yield history,
    a 30Y bond shows 30Y, etc.

    Parameters
    ----------
    historical_data : list[dict]
        Each dict has 'date' (YYYY-MM-DD str) and 'value' (decimal rate).
        Should already be sorted ascending.
    annual_yield : float
        Current selected yield for reference line.
    years_to_maturity : int
        Bond maturity — used to determine the lookback window.
    """
    import datetime
    c = COLORS
    df = pd.DataFrame(historical_data)
    df["date"] = pd.to_datetime(df["date"])

    # Trim to trailing N years to match the bond's maturity window
    cutoff = df["date"].max() - pd.DateOffset(years=years_to_maturity)
    df = df[df["date"] >= cutoff].copy()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["value"] * 100,
        mode="lines",
        name="GS10",
        line=dict(color=c["primary_light"], width=1.8),
        fill="tozeroy",
        fillcolor="rgba(99,102,241,0.06)",
        hovertemplate="Date: %{x|%b %Y}<br>Yield: %{y:.2f}%<extra></extra>",
    ))

    fig.add_hline(
        y=annual_yield * 100,
        line=dict(color="rgba(239,68,68,0.4)", dash="dash", width=1),
        annotation_text=f"Selected: {annual_yield:.2%}",
        annotation_font=dict(color=c["negative"], size=10, family="JetBrains Mono"),
        annotation_position="top right",
        annotation_bgcolor="rgba(6,9,16,0.8)",
        annotation_bordercolor="rgba(239,68,68,0.25)",
        annotation_borderwidth=1,
        annotation_borderpad=3,
    )

    _apply_layout(
        fig,
        title=f"10Y Treasury Yield — {years_to_maturity}Y Lookback (GS10)",
        x_title="",
        y_title="Yield (%)",
        height=310,
    )
    fig.update_layout(showlegend=False)
    return fig


def create_cashflow_chart(
    cash_flows: list[float],
    r_period: float,
    frequency: int = 2,
    years_to_maturity: int = 10,
) -> go.Figure:
    """Create a grouped bar chart of nominal vs present value cash flows.

    The x-axis is expressed in years. Vertical milestone lines are drawn at
    10Y, 20Y, and 30Y boundaries whenever the bond's maturity reaches them.
    """
    c = COLORS
    n = len(cash_flows)
    # Convert period index → year (e.g. semi-annual period 2 = year 1.0)
    year_labels = [t / frequency for t in range(1, n + 1)]
    x_factor = 1.0 / (1.0 + r_period)
    pvs = [cf * (x_factor ** t) for t, cf in enumerate(cash_flows, 1)]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=year_labels, y=cash_flows, name="Nominal",
        marker_color="rgba(99,102,241,0.7)",
        marker_line=dict(color=c["primary"], width=1),
        hovertemplate="Year %{x:.2f}<br>Nominal: $%{y:,.2f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=year_labels, y=pvs, name="Present Value",
        marker_color="rgba(129,140,248,0.45)",
        marker_line=dict(color=c["primary_light"], width=1),
        hovertemplate="Year %{x:.2f}<br>PV: $%{y:,.2f}<extra></extra>",
    ))

    # Add milestone reference lines at 10Y / 20Y / 30Y as applicable
    milestone_colors = {
        10: ("rgba(245,158,11,0.55)", "rgba(245,158,11,0.25)", c["warning"]),
        20: ("rgba(99,102,241,0.55)", "rgba(99,102,241,0.25)", c["primary_light"]),
        30: ("rgba(239,68,68,0.55)", "rgba(239,68,68,0.25)", c["negative"]),
    }
    for milestone_yr, (line_color, border_color, font_color) in milestone_colors.items():
        if years_to_maturity >= milestone_yr:
            fig.add_vline(
                x=milestone_yr,
                line=dict(color=line_color, dash="dot", width=1.5),
                annotation_text=f"{milestone_yr}Y",
                annotation_font=dict(color=font_color, size=10, family="JetBrains Mono"),
                annotation_position="top right",
                annotation_bgcolor="rgba(6,9,16,0.85)",
                annotation_bordercolor=border_color,
                annotation_borderwidth=1,
                annotation_borderpad=3,
            )

    _apply_layout(
        fig,
        title=f"Cash Flows (Nominal vs PV) — {years_to_maturity}Y Bond",
        x_title="Year",
        y_title="Amount (USD)",
        height=300,
    )
    fig.update_layout(barmode="group", showlegend=True)
    return fig


def create_benchmark_chart(
    time_horner: float,
    time_naive: float,
    n_periods: int,
) -> go.Figure:
    """Create algorithm execution time comparison bar chart."""
    c = COLORS

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=["Horner O(n)", "Naive O(n²)"],
        y=[time_horner, time_naive],
        marker_color=[
            "rgba(99,102,241,0.8)",
            "rgba(239,68,68,0.7)",
        ],
        marker_line=dict(color=[c["primary"], c["negative"]], width=1.5),
        text=[f"{time_horner:.3f} µs", f"{time_naive:.3f} µs"],
        textposition="outside",
        textfont=dict(color=c["text_primary"], size=11, family="JetBrains Mono"),
    ))

    _apply_layout(
        fig,
        title=f"Execution Time (n={n_periods} periods)",
        x_title="Algorithm",
        y_title="Time (µs)",
        height=260,
    )
    fig.update_layout(showlegend=False)
    return fig


def create_sensitivity_heatmap(
    coupon_rates: list[float],
    bps_shifts: list[int],
    deltas_pct: np.ndarray,
) -> go.Figure:
    """Create a 2D heatmap: coupon rate × yield shift → % price change.

    Parameters
    ----------
    coupon_rates : list[float]
        Y-axis labels (coupon rates as decimals).
    bps_shifts : list[int]
        X-axis labels (basis point shifts).
    deltas_pct : np.ndarray
        2D array of percentage price changes.
    """
    c = COLORS

    y_labels = [f"{cr*100:.1f}%" for cr in coupon_rates]
    x_labels = [f"{bps:+d}" for bps in bps_shifts]

    # Custom text for each cell
    text = [[f"{v:+.2f}%" if not np.isnan(v) else "N/A" for v in row] for row in deltas_pct]

    fig = go.Figure(data=go.Heatmap(
        z=deltas_pct,
        x=x_labels,
        y=y_labels,
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=10, family="JetBrains Mono"),
        colorscale=[
            [0.0, "#7f1d1d"],    # deep red
            [0.3, "#dc2626"],    # red
            [0.45, "#fbbf24"],   # amber
            [0.5, "#1e293b"],    # neutral (0% change)
            [0.55, "#4ade80"],   # light green
            [0.7, "#16a34a"],    # green
            [1.0, "#14532d"],    # deep green
        ],
        zmid=0,
        colorbar=dict(
            title=dict(text="Δ Price %", font=dict(color=c["text_muted"], size=10)),
            tickfont=dict(color=c["text_muted"], size=9, family="JetBrains Mono"),
            bgcolor="rgba(0,0,0,0)",
            bordercolor=c["border_subtle"],
            thickness=12,
        ),
        hovertemplate="Coupon: %{y}<br>Shift: %{x} bps<br>Δ Price: %{text}<extra></extra>",
    ))

    _apply_layout(fig, title="Sensitivity Matrix: Coupon × Yield Shift", x_title="Yield Shift (bps)", y_title="Coupon Rate", height=320)
    return fig
