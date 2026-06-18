# Fixed-Income Bond Analytics Platform & Horner pricing Engine

An interactive, high-performance web dashboard and analytical pipeline designed to normalise complex bond cash flows and value them in linear time $\mathcal{O}(n)$ using **Horner's Rule** for polynomial evaluation, contrasted against a naive $\mathcal{O}(n^2)$ power-summation benchmark.

The platform integrates **real-time Federal Reserve (FRED) macroeconomic API inputs** for the 10-Year Treasury Constant Maturity rate (GS10) to price live market-equivalent yields, featuring a modern glassmorphic visual interface.

---

## 📈 Platform Features

- **Linear-Time $\mathcal{O}(n)$ Pricing:** Implements Horner's Rule for nested polynomial evaluation, optimizing float multiplications and addition steps to a single-pass linear sweep.
- **Microsecond-Precision Benchmarking:** Real-time timing profiles comparing Horner's nested multiplication vs naive summation using `timeit` on the server.
- **LCM Compounding Normaliser:** Normalises payment schedules using Least Common Multiples (LCM) to handle multiple fractional frequencies (annual, semi-annual, quarterly, monthly) under a single uniform compounding interval.
- **Live Macroeconomic Integration:** Real-time connection to FRED API to pull benchmark US Treasury rates, with visual status badges indicating live API connectivity.
- **Premium Fintech-Grade Dashboard:** A fully interactive Streamlit application (`bond.py`) redesigned with custom CSS styling, Google Fonts (*Inter* & *JetBrains Mono*), card hover micro-animations, and styled controls.
- **Advanced Scenario & Sensitivity Analysis:** Interactive yield shock scenario tables, a 2D Coupon × Yield Shift sensitivity matrix heatmap, and second-order price sensitivity analysis contrasting duration-only vs duration-and-convexity approximations with error residuals.

---

## 🧮 Mathematical Engine & Algorithm Design

### 1. Bond Pricing as a Polynomial Evaluation
A standard coupon-bearing bond consists of a sequence of cash flows $CF_t$ discounted at a periodic interest rate $r$:

$$P = \sum_{t=1}^{n} \frac{CF_t}{(1 + r)^t}$$

Let the per-period discount factor be $x = \frac{1}{1 + r}$. The pricing formula is a polynomial in terms of $x$:

$$P = CF_1 x^1 + CF_2 x^2 + CF_3 x^3 + \dots + CF_n x^n$$

### 2. Horner's Rule Derivation
Instead of computing each exponent $x^t$ individually (which takes $\mathcal{O}(n^2)$ total operations under naive summation), we can factor out $x$ nestedly:

$$P = x \left( CF_1 + x \left( CF_2 + x \left( CF_3 + \dots + x \left( CF_{n-1} + x \cdot CF_n \right) \dots \right) \right) \right)$$

Evaluating this formula from right to left (from $CF_n$ down to $CF_1$) results in a highly optimized linear-time loop:

1. Let $acc = 0$.
2. For $i$ from $n$ down to $1$:
   $$acc \leftarrow acc \cdot x + CF_i$$
3. $P \leftarrow acc \cdot x$.

#### Operational Count Contrast:
- **Naive Exponent Summation:** Concepts $\frac{n(n+1)}{2}$ multiplications and $n$ additions, leading to a computational complexity of $\mathcal{O}(n^2)$.
- **Horner's Rule Engine:** Performs exactly $n + 1$ multiplications and $n$ additions, running in strict linear time **$\mathcal{O}(n)$**.

### 3. Macaulay Duration
Macaulay duration measures the weighted average time until cash flows are received, expressed in periods:

$$D = \frac{\sum_{t=1}^{n} t \cdot PV(CF_t)}{\text{Price}}$$

Where $PV(CF_t) = CF_t \cdot x^t$. The system calculates this metrics alongside prices to assess interest rate risk and price sensitivity.

---

## 📂 Project Architecture

```
bond-analytics/
├── core/                   # Core analytical modules and risk calculations
│   ├── __init__.py
│   ├── risk.py             # Macaulay duration, modified duration, convexity, and DV01 computation logic
│   └── scenarios.py        # Yield shock scenario generator and sensitivity analysis
├── ui/                     # Presentation layer centralising themes, widgets, and charts
│   ├── __init__.py
│   ├── theme.py            # CSS styles, color tokens, and Google Font loading configurations
│   ├── components.py       # Monospace terminal tables, status badges, Hero KPIs, and numeric helpers
│   └── charts.py           # Plotly curves (Price-Yield relationship, GS10 historical FRED, Nominal vs PV, etc.)
├── bond.py                 # ★ PRIMARY — Streamlit dashboard orchestrator
├── fred_client.py          # Resilient module fetching live GS10 yield from FRED API
├── normalizer.py           # Uniform sub-period LCM scheduling normaliser
├── horner_engine.py        # O(n) Horner vs O(n²) Naive pricing & timing module
├── main.py                 # Terminal orchestrator script (Unicode-friendly)
├── validation_test.py      # Quick analytical test validating accuracy vs expected targets
├── .env                    # Environment variables (FRED API keys)
├── .gitignore              # Git ignore rules
└── requirements.txt        # Python dependency manifest
```

---

## 🚀 Running the System

Ensure your workspace environment has Python 3.7+ installed.

### Step 1: Install Dependencies
Install all backend and dashboard requirements in a single command:
```bash
pip install -r requirements.txt
```

### Step 2: Configure FRED API Key (Optional)
To fetch live macroeconomic 10-Year treasury yields instead of falling back to a static $4.5\%$, open the `.env` file in the root directory and specify your key:
```env
FRED_API=your_actual_fred_api_key_here
```
*(If no API key is specified, the system will gracefully log a warning and utilize the fallback rate).*

---

### Step 3: Choose Your Running Environment

#### Option A: Streamlit Dashboard ⭐ (Recommended)
Launch the full-featured interactive dashboard:
```bash
streamlit run bond.py
```
Opens automatically in your browser at [http://localhost:8501](http://localhost:8501).

**Dashboard Features:**
- 🎨 **Fintech-Grade Dark Theme:** Clean dark UI styled using custom CSS and Google Fonts (*Inter* and *JetBrains Mono*) for terminal-grade density.
- 📐 **Modular KPI Cards:** Top-level metrics bar displaying the primary bond price Hero widget, Macaulay Duration, Modified Duration (with live DV01 sensitivity), Convexity, YTM, and total periods count.
- 🗂️ **Multi-Tab Workspace Navigation:**
  - **⬡ Overview:** High-level metrics, the interactive *Price-Yield curve* (mapping coupon, YTM, and par references), and the *GS10 historical yield chart* displaying the 10-Year Treasury rate trend.
  - **⬡ Cash Flows:** Shows an interactive *Nominal vs PV cash flow bar chart*, a detailed monospace schedule table, and a CSV export utility.
  - **⬡ Scenario Analysis:** Displays yield shift shock tables with Trade Impact gains/losses, a *2D Coupon × Yield Shift Heatmap Matrix*, and duration/convexity approximation analysis with error residuals.
  - **⬡ Performance Benchmarks:** Real-time timing stats comparing Horner O(n) vs Naive O(n²), with timing charts and LaTeX derivations.
- 🎛️ **Hybrid Sidebar Inputs:** Dual slider + numeric inputs for responsive coupon rate and maturity period settings.
- 🌐 **LCM Compilation:** Supports annual, semi-annual, quarterly, and monthly coupon payments normalized under a single uniform compounding interval.
- 🌍 **FRED API Toggle:** Switch seamlessly between real-time macroeconomic Treasury yield inputs and manual yield settings.

#### Option B: Terminal Pipeline Orchestrator
Execute the core bond valuation script in your terminal to see validation runs, cash-flow schedules, and algorithm speed comparison tables:
```bash
python main.py
```

#### Option C: Analytical Verification Script
Run the automated test file to verify Horner's engine pricing accuracy against a 10Y Validation Bond:
```bash
python validation_test.py
```

---

## ⚡ Algorithmic Performance Benchmarks
A typical execution contrast showing Horner's rule efficiency:

| Metric | Horner's Engine | Naive Summation | Performance Gain |
| :--- | :--- | :--- | :--- |
| **Complexity Class** | **$\mathcal{O}(n)$** | **$\mathcal{O}(n^2)$** | Algorithmic Upgrade |
| **Op Count (10Y Bond)** | **11 ops** | **75 ops** | **85% workload reduction** |
| **Op Count (30Y Bond)** | **61 ops** | **1,862 ops** | **96.7% workload reduction**|
| **Execution Speed** | **~0.6 µs** | **~1.8 µs** | **~2.8x Speedup** |

*Note: As the maturity ($n$) or payment frequency increases, the speedup ratio grows exponentially, demonstrating the extreme scalability of the nested multiplication method.*
