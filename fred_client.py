"""
fred_client.py
==============
FRED API Module — fetches the latest GS10 (10-Year Treasury Constant Maturity Rate)
from the Federal Reserve Economic Data (FRED) REST API.

Usage:
    from fred_client import get_gs10_rate
    rate = get_gs10_rate()   # e.g. 0.0425 for 4.25%
"""

import os
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import requests
except ImportError:
    requests = None

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
FRED_API_KEY: Optional[str] = os.getenv("FRED_API")          # Replace with your real FRED API key
FRED_BASE_URL: str = "https://api.stlouisfed.org/fred/series/observations"
SERIES_ID: str = "GS10"                       # 10-Year Treasury Constant Maturity Rate
FALLBACK_RATE: float = 0.045                  # 4.50 % — used if API call fails

def get_gs10_rate(
    api_key: str = FRED_API_KEY,
    fallback: float = FALLBACK_RATE,
) -> float:
    if requests is None:
        print(f"[fred_client] WARNING: 'requests' module not installed. Using fallback {fallback:.4f}.")
        return fallback
    params = {
        "series_id": SERIES_ID,
        "api_key": api_key,
        "file_type": "json",
        "sort_order": "desc",          # most-recent observation first
        "limit": 1,
        "observation_start": "1900-01-01",
    }

    try:
        response = requests.get(FRED_BASE_URL, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()
        observations = data.get("observations", [])

        if not observations:
            print(f"[fred_client] WARNING: No observations returned. Using fallback {fallback:.4f}.")
            return fallback

        raw_value: str = observations[0]["value"]

        # FRED occasionally returns "." for missing data
        if raw_value == ".":
            print(f"[fred_client] WARNING: FRED returned missing value '.'. Using fallback {fallback:.4f}.")
            return fallback

        rate_pct = float(raw_value)          # e.g. 4.25
        rate_dec = rate_pct / 100.0          # e.g. 0.0425
        print(f"[fred_client] GS10 rate fetched: {rate_pct:.4f}% -> {rate_dec:.6f}")
        return rate_dec

    except requests.exceptions.ConnectionError:
        print(f"[fred_client] ERROR: Network unreachable. Using fallback {fallback:.4f}.")
    except requests.exceptions.Timeout:
        print(f"[fred_client] ERROR: Request timed out. Using fallback {fallback:.4f}.")
    except requests.exceptions.HTTPError as exc:
        print(f"[fred_client] ERROR: HTTP {exc.response.status_code}. Using fallback {fallback:.4f}.")
    except (KeyError, ValueError, TypeError) as exc:
        print(f"[fred_client] ERROR: Unexpected response format — {exc}. Using fallback {fallback:.4f}.")

    return fallback


def get_gs10_historical(
    api_key: str = FRED_API_KEY,
    limit: int = 250,
) -> list:
    """Fetch historical GS10 series observations from FRED API.

    Returns a list of dicts: [{'date': 'YYYY-MM-DD', 'value': float}, ...]
    sorted chronologically (ascending date).
    Returns an empty list on failure.
    """
    if requests is None or not api_key:
        print("[fred_client] WARNING: requests not installed or FRED_API key missing. Cannot fetch historical data.")
        return []

    params = {
        "series_id": SERIES_ID,
        "api_key": api_key,
        "file_type": "json",
        "sort_order": "desc",
        "limit": limit,
        "observation_start": "1900-01-01",
    }

    try:
        response = requests.get(FRED_BASE_URL, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()
        observations = data.get("observations", [])

        parsed = []
        for obs in observations:
            val_str = obs.get("value")
            if val_str and val_str != ".":
                try:
                    parsed.append({
                        "date": obs["date"],
                        "value": float(val_str) / 100.0  # e.g. 4.25% -> 0.0425
                    })
                except ValueError:
                    continue

        parsed.sort(key=lambda x: x["date"])
        print(f"[fred_client] Fetched {len(parsed)} historical GS10 observations.")
        return parsed

    except Exception as exc:
        print(f"[fred_client] ERROR: Failed to fetch historical data: {exc}")
        return []


# ---------------------------------------------------------------------------
# Standalone test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    rate = get_gs10_rate()
    print(f"GS10 Rate: {rate:.4%}")
    hist = get_gs10_historical(limit=5)
    print(f"Latest 5 historical points: {hist}")

