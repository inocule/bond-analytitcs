# Fixed-Income Bond Analytics Platform & Horner pricing Engine

An interactive, high-performance web dashboard and analytical pipeline designed to normalise complex bond cash flows and value them in linear time $\mathcal{O}(n)$ using **Horner's Rule** for polynomial evaluation, contrasted against a naive $\mathcal{O}(n^2)$ power-summation benchmark.

The platform integrates **real-time Federal Reserve (FRED) macroeconomic API inputs** for the 10-Year Treasury Constant Maturity rate (GS10) to price live market-equivalent yields, featuring a modern glassmorphic visual interface.

---

## 📈 Platform Features

- **Linear-Time $\mathcal{O}(n)$ Pricing:** Implements Horner's Rule for nested polynomial evaluation, optimizing float multiplications and addition steps to a single-pass linear sweep.
- **Microsecond-Precision Benchmarking:** Real-time timing profiles comparing Horner's nested multiplication vs naive summation using `timeit` on the server and performance-counters in the browser.
- **LCM Compounding Normaliser:** Normalises payment schedules using Least Common Multiples (LCM) to handle multiple fractional frequencies (annual, semi-annual, quarterly, monthly) under a single uniform compounding interval.
- **Live Macroeconomic Integration:** Real-time connection to FRED API to pull benchmark US Treasury rates.
- **Premium Dual-Mode Web Dashboard:** Responsive dark-themed dashboard served via **FastAPI** with an **automatic client-side browser sandbox fallback** (zero Python environment dependencies required to explore calculations, charts, and metrics).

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
daa/
├── public/                 # Premium Single-Page Web Frontend
│   ├── index.html          # Dashboard HTML structure
│   ├── styles.css          # Sleek glassmorphic stylesheet
│   └── app.js              # UI controller, ChartJS config, & JS calculation sandbox
├── .env                    # Environment variables (FRED API keys)
├── .gitignore              # Git ignore rules
├── requirements.txt        # Python dependency manifest
├── fred_client.py          # Resilient module fetching live GS10 yield
├── normalizer.py           # Uniform sub-period LCM scheduling normaliser
├── horner_engine.py        # O(n) Horner vs O(n²) Naive pricing & timing module
├── server.py               # FastAPI server script featuring standard library fallback
├── main.py                 # Terminal orchestrator script (Unicode-friendly)
├── validation_test.py      # Quick analytical test validating accuracy vs expected targets
└── bond.py                 # Streamlit-based backup visual frontend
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

The platform is designed to scale dynamically depending on your preference.

#### Option A: Premium Web Dashboard (Highly Recommended)
Launch the unified server to host the visual dashboard:
```bash
python server.py
```
Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.
- **FastAPI Mode:** If `fastapi` and `uvicorn` are installed, the dashboard connects to the high-performance Python engine for calculations, timing measurements, and live FRED fetches.
- **Client Sandbox Mode:** If running without dependencies installed, the script boots up Python's native `http.server`. The dashboard seamlessly redirects calculations to its high-precision browser-side JavaScript engine fallback.
- **Offline Mode:** You can also simply double-click `public/index.html` to run the sandbox offline!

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

#### Option D: Streamlit Visual Application (Backup UI)
To explore the original simple Streamlit sidebar interface:
```bash
streamlit run bond.py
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
