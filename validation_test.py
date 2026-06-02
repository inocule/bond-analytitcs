import sys
import os
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalizer import build_cash_flows
from horner_engine import price_bond

# Validation: 10Y, 5% annual coupon, $1000 face, 4% YTM -> expected ~$1081.11
cfs, r = build_cash_flows(1000, 0.05, 10, 1, 0.04)
result = price_bond(cfs, r)
print("=== VALIDATION ===")
print(f"Periods      : {result.n_periods}")
print(f"Cash flows   : {cfs}")
print(f"r_period     : {r:.6f}")
print(f"Price Horner : ${result.price_horner:.6f}")
print(f"Price Naive  : ${result.price_naive:.6f}")
print(f"Expected     :  1081.11")
print(f"Delta        : ${abs(result.price_horner - 1081.11):.8f}")
print(f"Duration     : {result.macaulay_duration:.6f} periods = {result.macaulay_duration:.4f} years")
print(f"Ops Horner   : {result.ops_horner}")
print(f"Ops Naive    : {result.ops_naive}")
print(f"Time Horner  : {result.time_horner_us:.3f} us")
print(f"Time Naive   : {result.time_naive_us:.3f} us")
print(f"Speedup      : {result.speedup():.2f}x")
ok = abs(result.price_horner - 1081.11) < 0.015
print(f"VALIDATION   : {'PASS' if ok else 'FAIL'}")
