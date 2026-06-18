"""
ui/theme.py
===========
CSS generation and design tokens for the Bond Analytics dashboard.

Centralises all styling so bond.py stays clean.
Uses a fintech-grade dark theme with:
    - Indigo-based primary palette (more sophisticated than stock blue)
    - Semantic colors for gain/loss/warning
    - JetBrains Mono for numeric data, Inter for UI text
    - Dense, terminal-inspired spacing
"""

# ── Color Tokens ──────────────────────────────────────────────────────────────

COLORS = {
    # Backgrounds
    "bg_base":        "#060910",
    "bg_surface":     "#0d1117",
    "bg_card":        "#111827",
    "bg_card_hover":  "#1a2332",
    "bg_elevated":    "#1e293b",

    # Borders
    "border_subtle":  "#1e293b",
    "border_default": "#2d3748",
    "border_strong":  "#475569",

    # Brand / Primary
    "primary":        "#6366f1",
    "primary_light":  "#818cf8",
    "primary_muted":  "rgba(99,102,241,0.15)",

    # Semantic
    "positive":       "#22c55e",
    "positive_bg":    "rgba(34,197,94,0.08)",
    "negative":       "#ef4444",
    "negative_bg":    "rgba(239,68,68,0.08)",
    "warning":        "#f59e0b",
    "warning_bg":     "rgba(245,158,11,0.08)",
    "neutral":        "#94a3b8",

    # Text
    "text_primary":   "#f1f5f9",
    "text_secondary": "#94a3b8",
    "text_muted":     "#64748b",
    "text_dim":       "#475569",
}


def get_dashboard_css() -> str:
    """Return the full CSS stylesheet as a string."""
    c = COLORS
    return f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

  /* ── Global Reset ──────────────────────────────────────────────── */
  html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: {c['text_primary']};
  }}

  .stApp {{
    background: {c['bg_base']};
    min-height: 100vh;
  }}

  .block-container {{
    padding-top: 0.75rem !important;
    padding-bottom: 0.75rem !important;
    max-width: 100% !important;
  }}

  [data-testid="stHeader"] {{
    background: transparent !important;
  }}

  /* ── Sidebar ───────────────────────────────────────────────────── */
  [data-testid="stSidebar"] {{
    background: {c['bg_surface']};
    border-right: 1px solid {c['border_subtle']};
  }}

  [data-testid="stSidebar"] .stMarkdown h1,
  [data-testid="stSidebar"] .stMarkdown h2,
  [data-testid="stSidebar"] .stMarkdown h3 {{
    color: {c['primary_light']};
    font-family: 'Inter', sans-serif;
    letter-spacing: -0.01em;
  }}

  [data-testid="stSidebar"] .stMarkdown h2 {{
    font-size: 0.85rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {c['text_muted']};
    margin-top: 1.2rem;
    margin-bottom: 0.5rem;
  }}

  /* Sidebar input labels */
  [data-testid="stSidebar"] label {{
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    color: {c['text_secondary']} !important;
    letter-spacing: 0.02em;
  }}

  /* Sidebar number inputs */
  [data-testid="stSidebar"] input[type="number"] {{
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85rem !important;
    background: {c['bg_card']} !important;
    border-color: {c['border_subtle']} !important;
    color: {c['text_primary']} !important;
  }}

  /* ── Metric Cards ──────────────────────────────────────────────── */
  [data-testid="metric-container"] {{
    background: {c['bg_card']};
    border: 1px solid {c['border_subtle']};
    border-radius: 6px;
    padding: 12px 16px !important;
    transition: border-color 0.2s ease, transform 0.15s ease;
  }}

  [data-testid="metric-container"]:hover {{
    border-color: {c['border_default']};
    transform: translateY(-1px);
  }}

  [data-testid="stMetricValue"] {{
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 1.35rem !important;
    font-weight: 600 !important;
    color: {c['text_primary']} !important;
    font-variant-numeric: tabular-nums;
  }}

  [data-testid="stMetricLabel"] {{
    color: {c['text_muted']} !important;
    font-size: 0.68rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    font-family: 'Inter', sans-serif !important;
  }}

  [data-testid="stMetricDelta"] {{
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.72rem !important;
    font-weight: 500 !important;
    font-variant-numeric: tabular-nums;
  }}

  /* ── Hero KPI (primary bond price) ─────────────────────────────── */
  .hero-kpi {{
    background: linear-gradient(135deg, #1a1545 0%, #1e1b4b 50%, #1e293b 100%);
    border: 1px solid rgba(99, 102, 241, 0.3);
    border-radius: 8px;
    padding: 16px 20px;
    text-align: center;
    position: relative;
    overflow: hidden;
  }}

  .hero-kpi::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, {c['primary']}, transparent);
  }}

  .hero-kpi .label {{
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: {c['primary_light']};
    margin-bottom: 4px;
  }}

  .hero-kpi .value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 2rem;
    font-weight: 700;
    color: {c['text_primary']};
    font-variant-numeric: tabular-nums;
    line-height: 1.1;
  }}

  .hero-kpi .delta {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 500;
    margin-top: 6px;
    font-variant-numeric: tabular-nums;
  }}

  .hero-kpi .delta.positive {{ color: {c['positive']}; }}
  .hero-kpi .delta.negative {{ color: {c['negative']}; }}

  .hero-kpi .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    margin-top: 6px;
  }}

  .hero-kpi .badge.premium {{
    background: {c['positive_bg']};
    color: {c['positive']};
    border: 1px solid rgba(34,197,94,0.2);
  }}

  .hero-kpi .badge.discount {{
    background: {c['negative_bg']};
    color: {c['negative']};
    border: 1px solid rgba(239,68,68,0.2);
  }}

  .hero-kpi .badge.par {{
    background: rgba(148,163,184,0.1);
    color: {c['neutral']};
    border: 1px solid rgba(148,163,184,0.2);
  }}

  /* ── Section Headers ───────────────────────────────────────────── */
  .section-header {{
    font-size: 0.75rem;
    font-weight: 600;
    color: {c['text_muted']};
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-top: 1rem;
    margin-bottom: 0.6rem;
    padding-bottom: 0.4rem;
    border-bottom: 1px solid {c['border_subtle']};
    display: flex;
    align-items: center;
    gap: 6px;
  }}

  /* ── Status Badges ─────────────────────────────────────────────── */
  .status-badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 10px;
    border-radius: 4px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
  }}

  .status-badge.connected {{
    background: {c['positive_bg']};
    color: {c['positive']};
    border: 1px solid rgba(34,197,94,0.2);
  }}

  .status-badge.offline {{
    background: rgba(148,163,184,0.08);
    color: {c['text_muted']};
    border: 1px solid rgba(148,163,184,0.15);
  }}

  .status-badge .dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
  }}

  .status-badge.connected .dot {{
    background: {c['positive']};
    box-shadow: 0 0 6px {c['positive']};
    animation: pulse-dot 2s infinite;
  }}

  .status-badge.offline .dot {{
    background: {c['text_muted']};
  }}

  @keyframes pulse-dot {{
    0%, 100% {{ opacity: 1; }}
    50% {{ opacity: 0.4; }}
  }}

  /* ── Terminal Table ────────────────────────────────────────────── */
  .terminal-table {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    line-height: 1.5;
    border-collapse: collapse;
    width: 100%;
    font-variant-numeric: tabular-nums;
  }}

  .terminal-table thead th {{
    color: {c['text_muted']};
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    text-align: right;
    padding: 6px 10px;
    border-bottom: 1px solid {c['border_default']};
    white-space: nowrap;
  }}

  .terminal-table thead th:first-child {{
    text-align: left;
  }}

  .terminal-table tbody td {{
    padding: 5px 10px;
    text-align: right;
    color: {c['text_primary']};
    border-bottom: 1px solid {c['border_subtle']};
  }}

  .terminal-table tbody td:first-child {{
    text-align: left;
    color: {c['text_secondary']};
  }}

  .terminal-table tbody tr:hover {{
    background: {c['bg_card_hover']};
  }}

  .terminal-table tbody tr.current-row {{
    background: {c['primary_muted']};
    border-left: 2px solid {c['primary']};
  }}

  .terminal-table .positive {{ color: {c['positive']}; }}
  .terminal-table .negative {{ color: {c['negative']}; }}
  .terminal-table .muted {{ color: {c['text_muted']}; }}

  /* ── Tabs ──────────────────────────────────────────────────────── */
  .stTabs [data-baseweb="tab-list"] {{
    gap: 0px;
    border-bottom: 1px solid {c['border_subtle']};
    background: {c['bg_surface']};
    border-radius: 6px 6px 0 0;
    padding: 0 4px;
  }}

  .stTabs [data-baseweb="tab"] {{
    height: 36px;
    background-color: transparent;
    border: none;
    color: {c['text_muted']};
    font-weight: 500;
    font-size: 0.78rem;
    padding: 0 16px;
    letter-spacing: 0.02em;
    transition: color 0.15s ease;
  }}

  .stTabs [data-baseweb="tab"]:hover {{
    color: {c['text_primary']};
  }}

  .stTabs [aria-selected="true"] {{
    color: {c['primary_light']} !important;
    border-bottom: 2px solid {c['primary']} !important;
    font-weight: 600 !important;
  }}

  /* ── Expander ──────────────────────────────────────────────────── */
  [data-testid="stExpander"] {{
    background: {c['bg_surface']};
    border: 1px solid {c['border_subtle']};
    border-radius: 6px;
  }}

  /* ── DataFrames ────────────────────────────────────────────────── */
  .stDataFrame div {{
    border-color: {c['border_subtle']} !important;
  }}

  /* ── Plotly Chart Containers ───────────────────────────────────── */
  [data-testid="stPlotlyChart"] {{
    border: 1px solid {c['border_subtle']};
    border-radius: 6px;
    overflow: hidden;
  }}

  /* ── Title Bar ─────────────────────────────────────────────────── */
  .title-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 0;
    margin-bottom: 12px;
    border-bottom: 1px solid {c['border_subtle']};
  }}

  .title-bar .app-title {{
    font-size: 1.1rem;
    font-weight: 700;
    color: {c['text_primary']};
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  .title-bar .app-title .icon {{
    font-size: 1.2rem;
  }}

  .title-bar .subtitle {{
    color: {c['text_muted']};
    font-size: 0.72rem;
    letter-spacing: 0.02em;
    margin-top: 2px;
  }}

  /* ── Dividers ──────────────────────────────────────────────────── */
  hr {{
    border-color: {c['border_subtle']} !important;
    margin: 8px 0 !important;
  }}

  /* ── Radio Buttons (used as segmented control) ──────────────── */
  [data-testid="stSidebar"] .stRadio > div {{
    gap: 0 !important;
  }}

  [data-testid="stSidebar"] .stRadio > div > label {{
    background: {c['bg_card']};
    border: 1px solid {c['border_subtle']};
    padding: 4px 10px !important;
    font-size: 0.72rem !important;
    font-weight: 500 !important;
    transition: all 0.15s ease;
  }}

  /* ── Containers with border ─────────────────────────────────── */
  [data-testid="stVerticalBlock"] > div:has(> [data-testid="stVerticalBlockBorderWrapper"]) {{
    border-color: {c['border_subtle']} !important;
  }}

  [data-testid="stVerticalBlockBorderWrapper"] {{
    border-color: {c['border_subtle']} !important;
    background: {c['bg_surface']} !important;
    border-radius: 6px !important;
  }}

  /* ── Slider custom ─────────────────────────────────────────── */
  [data-testid="stSidebar"] .stSlider {{
    padding-top: 0 !important;
  }}

  /* ── Smooth Transitions ────────────────────────────────────── */
  * {{
    transition-property: background-color, border-color, box-shadow;
    transition-duration: 0.15s;
    transition-timing-function: ease;
  }}

  /* ── Scrollbar ─────────────────────────────────────────────── */
  ::-webkit-scrollbar {{
    width: 6px;
    height: 6px;
  }}
  ::-webkit-scrollbar-track {{
    background: {c['bg_base']};
  }}
  ::-webkit-scrollbar-thumb {{
    background: {c['border_default']};
    border-radius: 3px;
  }}
  ::-webkit-scrollbar-thumb:hover {{
    background: {c['border_strong']};
  }}
  /* ── Markdown / Body Text Visibility ─────────────────────── */
  .stMarkdown p,
  .stMarkdown li,
  .stMarkdown span,
  .stMarkdown strong,
  .stMarkdown em,
  .stMarkdown code {{
    color: {c['text_primary']} !important;
  }}

  .stMarkdown h1, .stMarkdown h2, .stMarkdown h3,
  .stMarkdown h4, .stMarkdown h5, .stMarkdown h6 {{
    color: {c['text_primary']} !important;
  }}

  .stMarkdown strong {{
    color: {c['primary_light']} !important;
    font-weight: 700 !important;
  }}

  /* LaTeX / KaTeX formulas */
  .katex, .katex * {{
    color: {c['text_primary']} !important;
  }}

  /* Expander content text */
  [data-testid="stExpander"] p,
  [data-testid="stExpander"] li,
  [data-testid="stExpander"] span,
  [data-testid="stExpander"] strong,
  [data-testid="stExpander"] td,
  [data-testid="stExpander"] th {{
    color: {c['text_primary']} !important;
  }}

  [data-testid="stExpander"] summary {{
    color: {c['text_secondary']} !important;
  }}

  /* Markdown table styling */
  .stMarkdown table th {{
    color: {c['text_secondary']} !important;
    border-bottom: 1px solid {c['border_default']} !important;
  }}

  .stMarkdown table td {{
    color: {c['text_primary']} !important;
    border-bottom: 1px solid {c['border_subtle']} !important;
  }}

</style>
"""


def get_plotly_layout_defaults(title: str = "", x_title: str = "", y_title: str = "", height: int = 300) -> dict:
    """Return a standardised Plotly layout dict matching the dashboard theme."""
    c = COLORS
    return dict(
        title=dict(
            text=title,
            font=dict(color=c["text_primary"], size=13, family="Inter, sans-serif"),
            x=0.02, xanchor="left",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.008)",
        font=dict(color=c["text_secondary"], family="JetBrains Mono, monospace", size=11),
        legend=dict(
            bgcolor="rgba(13,17,23,0.7)",
            bordercolor=c["border_subtle"],
            borderwidth=1,
            font=dict(color=c["text_primary"], size=10, family="Inter"),
        ),
        xaxis=dict(
            title=dict(text=x_title, font=dict(color=c["text_muted"], size=11)),
            gridcolor=c["border_subtle"],
            zerolinecolor=c["border_subtle"],
            tickfont=dict(color=c["text_muted"], size=10, family="JetBrains Mono"),
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(color=c["text_muted"], size=11)),
            gridcolor=c["border_subtle"],
            zerolinecolor=c["border_subtle"],
            tickfont=dict(color=c["text_muted"], size=10, family="JetBrains Mono"),
        ),
        height=height,
        margin=dict(l=45, r=15, t=40, b=35),
    )
