# Bond Analytics Terminal

An interactive, high-performance web dashboard and analytical pipeline for fixed-income valuation. The system prices coupon-bearing bonds in linear time $\mathcal{O}(n)$ using **Horner's Rule** for polynomial evaluation, benchmarked against a naive $\mathcal{O}(n^2)$ power-summation baseline. It integrates real-time Federal Reserve (FRED) macroeconomic data for the 10-Year Treasury Constant Maturity Rate (GS10) and delivers a terminal-grade analytics interface built on Streamlit.

---

## Table of Contents

1. [Platform Features](#platform-features)
2. [Mathematical Engine](#mathematical-engine)
3. [Project Architecture](#project-architecture)
4. [Setup and Installation](#setup-and-installation)
5. [Running the System](#running-the-system)
6. [Dashboard Reference](#dashboard-reference)
7. [Algorithmic Performance](#algorithmic-performance)
8. [Module Reference](#module-reference)

---

## Platform Features

**Linear-Time O(n) Pricing Engine**
Implements Horner's Rule for nested polynomial evaluation, reducing floating-point multiplications to a single right-to-left linear pass. For a 30-year bond with monthly payments (360 periods), this reduces the naive operation count from approximately 65,000 to 361 — a 99.4% reduction.

**Microsecond-Precision Benchmarking**
Uses Python's `timeit` module to run both pricing algorithms (Horner and naive) over a configurable number of repetitions (1,000 to 50,000) and reports averaged per-call timing in microseconds. This isolates measurement noise and provides stable wall-clock comparisons independent of OS scheduling jitter.

**LCM Compounding Normalizer**
Handles coupon schedules of differing frequencies (annual, semi-annual, quarterly, monthly) by normalizing all payment streams to a single uniform compounding interval using Least Common Multiples. This ensures that the discount factor and cash flow timing are always internally consistent regardless of frequency selection.

**Live Macroeconomic Integration**
Connects to the Federal Reserve FRED REST API to fetch the current GS10 benchmark yield. The API response is cached for one hour with a visible fetch timestamp so users can distinguish live data from cached data. If the API key is absent or the call fails, the system falls back gracefully to a configurable static rate with a logged warning.

**Dynamic Historical Yield Lookback**
The GS10 historical yield chart automatically adjusts its time window to match the bond's years to maturity. A 5-year note displays the last 5 years of Treasury yield history. A 30-year bond displays 30 years of history, exposing the full rate cycle context relevant to the instrument being analyzed. The FRED data fetch limit is computed dynamically (12 monthly observations per year, plus a 6-observation buffer) to ensure sufficient data coverage at all maturities.

**Year-Based Cash Flow Visualization**
The cash flow chart expresses the x-axis in decimal years rather than raw period numbers. This makes the time distribution immediately readable regardless of coupon frequency. Vertical milestone markers appear at 10-year, 20-year, and 30-year boundaries whenever the bond's maturity reaches or exceeds those thresholds.

**Advanced Scenario and Sensitivity Analysis**
Generates yield shock scenario tables across a configurable basis-point shift range, reporting new price, dollar change, percentage change, and gain/loss classification for each scenario. A 2-dimensional sensitivity heatmap plots coupon rate against yield shift to show price impact across the full coupon-yield parameter space. A separate second-order analysis compares duration-only approximations against duration-plus-convexity approximations, displaying error residuals for both.

**Terminal-Grade Dashboard Interface**
Custom CSS styling with dark theme, Google Fonts (Inter for body text, JetBrains Mono for monospace data), card hover animations, and a glassmorphic component layout. All data tables use a monospace terminal aesthetic with inline color encoding for positive/negative values.

---

## Mathematical Engine

### Bond Pricing as Polynomial Evaluation

A standard coupon-bearing bond consists of a sequence of periodic cash flows $CF_t$ (coupons and the face value at maturity) discounted back to the present at a periodic interest rate $r$:

$$P = \sum_{t=1}^{n} \frac{CF_t}{(1 + r)^t}$$

Let the per-period discount factor be defined as $x = \frac{1}{1 + r}$. The pricing formula becomes a polynomial in $x$:

$$P = CF_1 x^1 + CF_2 x^2 + CF_3 x^3 + \dots + CF_n x^n$$

### Horner's Rule Derivation

Under naive summation, computing each term $x^t$ independently requires $t$ multiplications per term, resulting in $\frac{n(n+1)}{2}$ total multiplications — $\mathcal{O}(n^2)$ complexity. Horner's Rule eliminates redundant exponentiation by factoring out $x$ nestedly:

$$P = x \left( CF_1 + x \left( CF_2 + x \left( CF_3 + \dots + x \left( CF_{n-1} + x \cdot CF_n \right) \dots \right) \right) \right)$$

Evaluating this expression from right to left produces a single-pass linear loop:

1. Initialize $acc = 0$
2. For $i$ from $n$ down to $1$: $\quad acc \leftarrow acc \cdot x + CF_i$
3. Return $P \leftarrow acc \cdot x$

**Operation count comparison:**

| Method | Multiplications | Additions | Complexity |
|:---|:---|:---|:---|
| Naive power summation | $\frac{n(n+1)}{2}$ | $n$ | $\mathcal{O}(n^2)$ |
| Horner's Rule | $n + 1$ | $n$ | $\mathcal{O}(n)$ |

### Macaulay Duration

Macaulay duration measures the weighted average time until a bond's cash flows are received, expressed in periods. It quantifies the bond's interest rate sensitivity in time units:

$$D_{Mac} = \frac{\sum_{t=1}^{n} t \cdot PV(CF_t)}{P}$$

where $PV(CF_t) = CF_t \cdot x^t$ and $P$ is the bond price.

### Modified Duration

Modified duration converts Macaulay duration into a direct price sensitivity measure — the approximate percentage change in price for a 1% (100 bps) change in yield:

$$D_{Mod} = \frac{D_{Mac}}{1 + r}$$

where $r$ is the per-period yield.

### Dollar Value of a Basis Point (DV01)

DV01 expresses the dollar change in bond price for a 1 basis point (0.01%) move in yield:

$$DV01 = D_{Mod} \times P \times 0.0001$$

### Convexity

Convexity is the second-order derivative of price with respect to yield. It captures the curvature of the price-yield relationship, which duration alone underestimates for large yield moves:

$$C = \frac{1}{P} \sum_{t=1}^{n} \frac{t(t+1) \cdot CF_t}{(1+r)^{t+2}}$$

The combined duration-convexity price approximation for a yield shift $\Delta y$ is:

$$\Delta P \approx -D_{Mod} \cdot P \cdot \Delta y + \frac{1}{2} \cdot C \cdot P \cdot (\Delta y)^2$$

---

## Project Architecture

```
bond-analytics/
├── core/
│   ├── __init__.py
│   ├── risk.py             Risk metrics: Macaulay duration, modified duration, convexity, DV01
│   └── scenarios.py        Yield shock scenarios, sensitivity heatmap, duration-convexity comparison
├── ui/
│   ├── __init__.py
│   ├── theme.py            CSS generation, color token definitions, Google Font loading
│   ├── components.py       KPI cards, terminal tables, status badges, colorize helpers
│   └── charts.py           Plotly chart factories: price-yield curve, GS10 history, cash flows, heatmap
├── bond.py                 Primary Streamlit dashboard — layout, controls, tab orchestration
├── fred_client.py          FRED API client with fallback handling and parse logic
├── normalizer.py           LCM-based cash flow schedule builder for multiple coupon frequencies
├── horner_engine.py        Horner O(n) and naive O(n^2) pricing engines with timeit benchmarking
├── main.py                 Terminal pipeline script for CLI execution and output
├── validation_test.py      Accuracy validation against known analytical bond prices
├── .env                    Environment variable file (FRED_API key)
├── .gitignore
└── requirements.txt        Python dependency manifest
```

### Module Responsibilities

**`bond.py`**
The top-level Streamlit orchestrator. Manages session state, sidebar controls (bond presets, coupon rate, years to maturity, frequency, YTM), the FRED API toggle, and assembles all tab layouts. Calls into `normalizer`, `horner_engine`, `core.risk`, `core.scenarios`, and `ui.*` for data and rendering.

**`horner_engine.py`**
Contains `_horner_price`, `_naive_price`, `_macaulay_duration`, and the public `price_bond` function. `price_bond` returns a `PricingResult` dataclass containing both prices, operation counts, per-call timing in microseconds, and Macaulay duration in periods. The timing is computed using `timeit.timeit` over `timeit_repeats` iterations and averaged to microseconds.

**`normalizer.py`**
Accepts face value, annual coupon rate, years to maturity, coupon frequency, and annual yield. Returns an ordered list of cash flows and the per-period discount rate. Handles the LCM normalization to ensure all payment schedules share a consistent compounding interval.

**`fred_client.py`**
Provides `get_gs10_rate()` (returns current rate as a decimal) and `get_gs10_historical(limit)` (returns a chronologically sorted list of monthly observations as `{"date": str, "value": float}` dicts). Both functions include connection error, timeout, and parse error handling with fallback returns.

**`core/risk.py`**
Computes the full risk metric set from a `PricingResult` and bond parameters: Macaulay duration in years, modified duration, DV01, convexity, premium/discount classification, and premium percentage relative to face value.

**`core/scenarios.py`**
Generates basis-point shift scenario tables (`generate_bps_scenarios`), 2D coupon-by-yield-shift sensitivity matrices (`generate_sensitivity_heatmap`), and duration vs. convexity approximation comparison rows (`duration_convexity_comparison`).

**`ui/charts.py`**
All Plotly chart factory functions. Each returns a configured `go.Figure` using the shared `_apply_layout` helper and `COLORS` tokens from `ui/theme.py`. Charts include: `create_price_yield_curve`, `create_historical_yield_chart` (with dynamic year-based trimming), `create_cashflow_chart` (year-axis with milestone markers), `create_benchmark_chart`, and `create_sensitivity_heatmap`.

---

## Setup and Installation

### Prerequisites

- Python 3.10 or later
- A FRED API key (free registration at [fred.stlouisfed.org](https://fred.stlouisfed.org/docs/api/api_key.html)) — optional but required for live yield data

### Step 1: Create and Activate a Virtual Environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure the FRED API Key

Create or edit the `.env` file in the project root:

```env
FRED_API=your_actual_fred_api_key_here
```

If no key is provided, the system falls back to a static 4.50% yield for all FRED-dependent features and logs a warning to the console. The historical yield chart will not be available without a valid key.

---

## Running the System

### Option A: Streamlit Dashboard (Recommended)

Launch the full interactive dashboard:

```bash
streamlit run bond.py
```

The application opens automatically in your default browser at `http://localhost:8501`.

### Option B: Terminal Pipeline

Execute the core valuation pipeline from the command line to see cash flow schedules, pricing results, and algorithm benchmarks printed to the terminal:

```bash
python main.py
```

### Option C: Analytical Validation

Run the accuracy validation test to confirm the Horner engine matches expected analytical prices:

```bash
python validation_test.py
```

---

## Dashboard Reference

### Sidebar Controls

| Control | Description |
|:---|:---|
| Quick Preset | Loads a pre-configured bond (US 10Y T-Note, US 30Y T-Bond, US 5Y T-Note, Corp BBB 5Y, Corp A 10Y) |
| Face Value | Par value of the bond in USD (100 to 1,000,000) |
| Annual Coupon Rate | Percentage coupon, controlled via slider and numeric input (0.50% to 20.00%) |
| Years to Maturity | Bond term in whole years (1 to 30), controls slider and numeric input |
| Coupon Frequency | Annual, semi-annual, quarterly, or monthly payment schedule |
| Timing Repeats | Number of `timeit` iterations used for the Performance Benchmarks tab (1,000 / 5,000 / 10,000 / 50,000) |

### FRED API Control

Located in the top-right header box. Toggle "Live FRED GS10 Yield" to switch from manual YTM input to the live fetched rate. When active, the panel displays the fetched rate, the UTC timestamp of the API call, and a cache duration indicator (1 hour). The status badge changes between connected and disconnected states based on API availability.

### Tab: Overview

Displays the primary KPI row: bond price (with premium/discount classification), Macaulay duration, modified duration with DV01, convexity, YTM, and period count. Below the KPIs, two charts are rendered side by side:

- **Price-Yield Relationship:** An interactive convex curve spanning YTM values from 0.5% to 18%, with reference lines marking the coupon rate and current YTM, and a marker at the current price position.
- **GS10 Historical Yield:** The Treasury yield time series trimmed to the bond's maturity window (e.g., last 10 years for a 10Y bond, last 30 years for a 30Y bond), with a horizontal reference line at the currently selected yield.

### Tab: Cash Flows

Left panel shows a grouped bar chart of nominal cash flows versus present-value cash flows, expressed on a year-based x-axis. Vertical dotted lines mark the 10-year, 20-year, and 30-year milestones when applicable. Right panel shows a full monospace schedule table with period, nominal cash flow, discount factor, present value, and cumulative present value. A CSV export button downloads the complete schedule.

### Tab: Scenario Analysis

Left panel shows a basis-point shift table from -300 bps to +300 bps in steps, with the current position highlighted. Each row shows the shifted YTM, new price, dollar change, percentage change, and gain/loss status. Right panel shows a 2D heatmap of percentage price change across coupon rates (y-axis) and basis-point shifts (x-axis), with a diverging color scale centered at zero.

Below the heatmap, a LaTeX derivation of the duration-convexity approximation formula is displayed, followed by a comparison table showing actual price changes vs. duration-only and duration-plus-convexity estimates, with error residuals for both approximation methods.

### Tab: Performance Benchmarks

Displays a metrics table comparing Horner O(n) and naive O(n^2) across operation count, average execution time, computed price, price delta, and speedup ratio. The timing is run live against the current bond configuration using `timeit`. A bar chart visualizes the execution time contrast. An expandable section contains the full LaTeX derivation of Horner's Rule and the complexity reduction calculation for the current period count.

---

## Algorithmic Performance

Benchmarks are computed live in the dashboard against the current bond configuration. The following table shows representative values for standard bond configurations:

| Configuration | Horner Ops | Naive Ops | Reduction | Typical Speedup |
|:---|:---|:---|:---|:---|
| 5Y Semi-Annual (n=10) | 11 | 75 | 85.3% | ~1.8x |
| 10Y Semi-Annual (n=20) | 21 | 250 | 91.6% | ~2.3x |
| 30Y Semi-Annual (n=60) | 61 | 1,892 | 96.8% | ~3.1x |
| 30Y Monthly (n=360) | 361 | 65,521 | 99.4% | ~5.5x |

As the number of periods $n$ increases (either through longer maturity or higher coupon frequency), the speedup ratio grows because the naive method's quadratic term dominates while Horner's Rule remains strictly linear.

> Note: Wall-clock speedup ratios are lower than the theoretical operation count ratio due to Python interpreter overhead, cache effects, and `timeit` lambda call overhead. The operation count reduction is the more meaningful theoretical measure.

---

## Requirements

See `requirements.txt` for the full dependency list. Key packages:

| Package | Purpose |
|:---|:---|
| `streamlit` | Dashboard web framework |
| `plotly` | Interactive chart rendering |
| `numpy` | Numerical array operations |
| `pandas` | Tabular data handling and date manipulation |
| `requests` | FRED API HTTP client |
| `python-dotenv` | `.env` file loading for API key configuration |
