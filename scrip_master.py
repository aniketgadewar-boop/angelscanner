import json
import os
from datetime import date
import requests

SCRIP_MASTER_URL = "https://margincalculator.angelone.in/OpenAPI_File/files/OpenAPIScripMaster.json"
CACHE_FILE = f"scrip_master_{date.today().isoformat()}.json"

# Common NSE ETF keywords/suffixes to exclude
ETF_KEYWORDS = ("BEES", "ETF", "NIFTY", "SENSEX", "GOLD", "SILVER", "LIQUID", "GILT", "BOND", "INDEX")


def download_scrip_master() -> list:
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    print("Downloading Angel One Scrip Master (approx 30 MB)...")
    resp = requests.get(SCRIP_MASTER_URL, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)
    print(f"Saved cache to {CACHE_FILE}")
    return data


def get_nse_eq_universe() -> dict:
    """
    Returns dict mapping:
      token (str) -> {'symbol': 'RELIANCE-EQ', 'name': 'RELIANCE', 'tick_size': 0.05}
    """
    data = download_scrip_master()
    universe = {}

    for row in data:
        if row.get("exch_seg") != "NSE":
            continue
        sym = row.get("symbol", "")
        if not sym.endswith("-EQ"):
            continue

        base_name = sym[:-3].upper()
        if any(kw in base_name for kw in ETF_KEYWORDS):
            continue

        token = str(row.get("token", "")).strip()
        if not token:
            continue

        tick_raw = float(row.get("tick_size", 5.0))
        # Angel One tick_size is in paise (e.g., 5.0 -> 0.05)
        tick_size = tick_raw / 100.0 if tick_raw >= 1.0 else tick_raw

        universe[token] = {
            "symbol": sym,
            "name": base_name,
            "tick_size": tick_size,
        }

    return universe


if __name__ == "__main__":
    uni = get_nse_eq_universe()
    print(f"Total NSE -EQ stocks (non-ETF) mapped: {len(uni)}")
    sample = list(uni.items())[:5]
    for tok, info in sample:
        print(f"  Token {tok} -> {info}")