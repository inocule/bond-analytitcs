# bond-analytics

# Real-Time Fixed-Income Analytics Engine

> High-performance bond valuation system powered by Horner's Rule and live FRED API integration

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![FRED API](https://img.shields.io/badge/FRED-API%20v2-red.svg)](https://fred.stlouisfed.org/docs/api/fred/)

## Overview

A real-time bond pricing terminal that solves the speed-accuracy tradeoff in traditional fixed-income valuation. By implementing **Horner's Rule** for O(n) polynomial evaluation and automating live interest rate ingestion via the **Federal Reserve Economic Data (FRED) API**, this system delivers institutional-grade analytics with millisecond-level responsiveness.

### Why This Matters

Traditional bond pricing methods rely on repeated exponentiation (`(1+r)^t`), creating computational bottlenecks in high-frequency scenarios. This system transforms the Present Value formula into a polynomial expression, achieving **linear time complexity** while maintaining numerical stability—critical for real-time portfolio revaluation.

## Key Features

- ** Algorithmic Speed**: O(n) complexity via Horner's Rule transformation
- ** Live Data Pipeline**: Automated ingestion of Treasury yields from FRED
- ** Smart Normalization**: LCM-based cash flow standardization for mixed coupon frequencies
- ** Real-Time Dashboard**: Bloomberg Terminal-inspired interface built with Streamlit
- ** Precision Focus**: Minimized floating-point errors through nested multiplication

## Architecture
┌─────────────────┐
│   FRED API      │  ← Live 10-Year Treasury Rate (GS10)
└────────┬────────┘
│
[Ingestion Layer]
│
▼
┌─────────────────┐
│ LCM Normalizer  │  ← Standardize coupon frequencies
└────────┬────────┘
│
[Transformation]
│
▼
┌─────────────────┐
│ Horner Engine   │  ← O(n) polynomial evaluation
└────────┬────────┘
│
[Execution]
│
▼
┌─────────────────┐
│ Streamlit UI    │  ← Real-time pricing dashboard
└─────────────────┘

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/your-team/bond-analytics-engine.git
cd bond-analytics-engine

# Install dependencies
pip install -r requirements.txt

# Set up FRED API key
export FRED_API_KEY='your_api_key_here'

# Run the dashboard
streamlit run app.py
```

##  Performance

| Method | Operations (30Y Bond) | Time Complexity |
|--------|----------------------|-----------------|
| Naive Summation | ~1,800 (60 exponentiations) | O(n²) |
| **Horner's Rule** | **120 (60 mult + 60 add)** | **O(n)** |

##  Academic Context

This project fulfills requirements for **COSC 203 – Design and Analysis of Algorithms** at the Polytechnic University of the Philippines, demonstrating practical applications of the **Transform-and-Conquer** paradigm in quantitative finance.

### Research Focus
- Algorithmic optimization in polynomial evaluation (Ostrowski, 1954)
- Real-time data synchronization for financial modeling
- Numerical stability in high-precision computing

##  Tech Stack

- **Core Engine**: Python 3.8+
- **Algorithm**: Horner's Rule (polynomial evaluation)
- **Data Source**: FRED API (Federal Reserve Economic Data)
- **Frontend**: Streamlit
- **Testing**: pytest, unittest

##  Supported Instruments

 **Supported**
- US Treasury Bonds (fixed-rate)
- Investment-Grade Corporate Bonds (fixed-rate)
- Zero-Coupon Bonds

 **Not Supported** (by design)
- Floating-Rate Notes (FRNs)
- Inflation-Linked Bonds (TIPS)
- Callable/Puttable Bonds

##  Team

**Group 1 - BSCS 2-5**
- Acar, Hannah Cassendra P.
- Lee, Carl Jayvin
- Mercado, Trisha Mae A.
- Soliman, Krishan Jose

##  Documentation

- [Algorithm Deep Dive](docs/ALGORITHM.md) *(coming soon)*
- [API Integration Guide](docs/API_GUIDE.md) *(coming soon)*
- [User Manual](docs/USER_MANUAL.md) *(coming soon)*

##  License

MIT License - see [LICENSE](LICENSE) file for details

##  Acknowledgments

- Federal Reserve Bank of St. Louis for FRED API access
- Alexander Ostrowski for foundational work on polynomial evaluation
- College of Computer and Information Sciences, PUP

---

**Note**: This is a research prototype for educational purposes. Not intended for production trading systems.

Optional: Add a docs/ folder structure mention:
markdown##  Repository Structure *(coming soon)*

```
bond-analytics-engine/
├── src/
│   ├── core/           # Horner engine & PV calculations
│   ├── pipeline/       # FRED API integration
│   └── ui/             # Streamlit dashboard
├── tests/              # Unit & integration tests
├── docs/               # Documentation
├── requirements.txt    # Python dependencies
└── app.py             # Main entry point
```
