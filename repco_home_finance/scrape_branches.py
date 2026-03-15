"""Repco Home Finance Ltd — Branch Scraper

Website: https://www.repcohome.com/
Status:  The website is a minimal single-page site with only corporate/registered
         office info. No branch locator or branch listing page is publicly accessible.
         The company has 100+ branches across South India but the data is not
         available via their website without a full browser (Selenium).

Note:    If you need the full branch list, install selenium:
           pip install selenium webdriver-manager
"""

import sys
import os
import json

import requests
import pandas as pd
from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Repco Home Finance Ltd"
BASE_URL = "https://www.repcohome.com"
JSON_OUT = os.path.join(SCRIPT_DIR, "repco_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "repco_branches.csv")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")

    # Try to fetch the homepage for latest office info
    branches = []
    try:
        print(f"\n  Fetching {BASE_URL} ...")
        r = requests.get(BASE_URL, headers=HEADERS, timeout=30, verify=False)
        print(f"  Response: {r.status_code} ({len(r.text)} bytes)")

        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            text = soup.get_text(" ", strip=True)
            print(f"  Page text length: {len(text)} chars")
    except Exception as e:
        print(f"  Could not fetch homepage: {e}")

    # Known office data from the website
    branches = [
        {
            "name": "Repco Home Finance — Corporate Office",
            "address": "Alexander Square, Third Floor, Old No: 34/35, New No: 2, "
                       "Sardar Patel Road, Guindy, Chennai 600032",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "pincode": "600032",
            "phone": "(044) 42106650 / 42106652",
            "email": "sales@repcohome.com, co@repcohome.com",
            "type": "Corporate Office",
        },
        {
            "name": "Repco Home Finance — Registered Office",
            "address": "Repco Tower, No. 33, North Usman Road, T. Nagar, Chennai 600017",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "pincode": "600017",
            "phone": "18004256070 (toll-free)",
            "type": "Registered Office",
        },
    ]

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\n  JSON saved: {JSON_OUT}")

    df = pd.DataFrame(branches)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
    print(f"  CSV saved:  {CSV_OUT}")

    print(f"\n  Offices saved: {len(branches)} (corporate + registered only)")
    print(f"  NOTE: Full branch list (100+ branches) requires Selenium.")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
