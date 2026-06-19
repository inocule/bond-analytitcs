"""
ui/components.py
================
Reusable Streamlit UI components for the Bond Analytics dashboard.

Provides:
    - Hero KPI card (primary bond price with classification badge)
    - Terminal-style HTML tables
    - Status badges (FRED connection)
    - Section headers with icons
"""

from __future__ import annotations

import streamlit as st
from ui.theme import COLORS


def render_hero_kpi(
    price: float,
    premium: float,
    premium_pct: float,
    classification: str,
    currency_symbol: str = "$",
    face_value: float = 1000.0,
) -> None:
    """Render the primary bond price as a hero KPI card.

    Parameters
    ----------
    price : float
        Current bond price.
    premium : float
        Absolute premium/discount vs face value.
    premium_pct : float
        Premium as percentage of face value.
    classification : str
        One of 'Premium', 'Discount', or 'Par'.
    currency_symbol : str
        Currency symbol to display (e.g. '$' or '₱').
    face_value : float
        Face value of the bond; used to show per-100-par price when face=100.
    """
    delta_class = "positive" if premium >= 0 else "negative"
    delta_sign = "+" if premium >= 0 else ""
    badge_class = classification.lower()

    # Direction arrow
    arrow = "▲" if premium > 0 else ("▼" if premium < 0 else "●")

    # Per-₱100 par sub-label (shown when face value is 100 — BSP quote convention)
    per_par_html = ""
    if abs(face_value - 100.0) < 0.01:
        per_par_html = (
            f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:0.70rem; '
            f'color:#94a3b8; margin-top:3px; letter-spacing:0.02em;">'
            f'Per-100 par: <span style="color:#e2e8f0; font-weight:600;">{price:.4f}</span>'
            f'</div>'
        )

    st.markdown(f"""
    <div class="hero-kpi">
        <div class="label">Bond Price</div>
        <div class="value">{currency_symbol}{price:,.2f}</div>
        <div class="delta {delta_class}">
            {arrow} {delta_sign}{premium:,.2f} ({delta_sign}{premium_pct:.2f}%)
        </div>
        <div class="badge {badge_class}">{classification}</div>
        {per_par_html}
    </div>
    """, unsafe_allow_html=True)


def render_status_badge(connected: bool, label: str = "FRED") -> None:
    """Render a connection status badge.

    Parameters
    ----------
    connected : bool
        Whether the data source is connected.
    label : str
        Data source label.
    """
    if connected:
        st.markdown(f"""
        <div style="text-align:right;">
            <span class="status-badge connected">
                <span class="dot"></span>{label}: Live
            </span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="text-align:right;">
            <span class="status-badge offline">
                <span class="dot"></span>{label}: Manual
            </span>
        </div>
        """, unsafe_allow_html=True)


def render_section_header(text: str, icon: str = "◆") -> None:
    """Render a terminal-style section header.

    Parameters
    ----------
    text : str
        Section title.
    icon : str
        Unicode icon to prefix.
    """
    st.markdown(
        f'<div class="section-header">'
        f'<span style="color:{COLORS["primary_light"]};">{icon}</span> {text}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_terminal_table(
    headers: list[str],
    rows: list[list[str]],
    highlight_row: int | None = None,
) -> None:
    """Render a dense, monospace HTML table in terminal style.

    Parameters
    ----------
    headers : list[str]
        Column headers.
    rows : list[list[str]]
        Each inner list is one row of pre-formatted cell values.
        Cells can include HTML classes: wrap in <span class="positive">...</span>.
    highlight_row : int or None
        0-based row index to highlight as 'current'.
    """
    thead = "".join(f"<th>{h}</th>" for h in headers)

    tbody_rows = []
    for i, row in enumerate(rows):
        row_class = ' class="current-row"' if i == highlight_row else ""
        cells = "".join(f"<td>{cell}</td>" for cell in row)
        tbody_rows.append(f"<tr{row_class}>{cells}</tr>")

    tbody = "\n".join(tbody_rows)

    st.markdown(f"""
    <table class="terminal-table">
        <thead><tr>{thead}</tr></thead>
        <tbody>{tbody}</tbody>
    </table>
    """, unsafe_allow_html=True)


def render_mini_metric(
    label: str,
    value: str,
    sublabel: str = "",
    color: str | None = None,
) -> None:
    """Render a compact inline metric (for dense KPI rows).

    Parameters
    ----------
    label : str
        Metric label.
    value : str
        Formatted value string.
    sublabel : str
        Optional sub-label (e.g., delta or unit).
    color : str or None
        Override color for the value.
    """
    val_color = color or COLORS["text_primary"]
    sub_html = ""
    if sublabel:
        sub_html = f'<div style="font-family: \'JetBrains Mono\', monospace; font-size: 0.65rem; color: {COLORS["text_muted"]}; margin-top: 2px;">{sublabel}</div>'

    st.markdown(f"""
    <div style="padding: 4px 0;">
        <div style="font-size: 0.62rem; font-weight: 600; letter-spacing: 0.08em;
                    text-transform: uppercase; color: {COLORS['text_muted']}; margin-bottom: 2px;">
            {label}
        </div>
        <div style="font-family: 'JetBrains Mono', monospace; font-size: 1.15rem;
                    font-weight: 600; color: {val_color}; font-variant-numeric: tabular-nums;">
            {value}
        </div>
        {sub_html}
    </div>
    """, unsafe_allow_html=True)


def colorize(value: float, fmt: str = "+,.2f", neutral_zero: bool = True) -> str:
    """Format a number with positive/negative CSS class wrapping.

    Parameters
    ----------
    value : float
        Number to format.
    fmt : str
        Format string (e.g., '+,.2f' or '+.3f%').
    neutral_zero : bool
        If True, zero is rendered as muted.

    Returns
    -------
    str
        HTML <span> with appropriate class.
    """
    if neutral_zero and abs(value) < 1e-10:
        return f'<span class="muted">—</span>'

    cls = "positive" if value > 0 else "negative"
    formatted = f"{value:{fmt}}"
    return f'<span class="{cls}">{formatted}</span>'
