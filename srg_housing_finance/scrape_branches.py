"""SRG Housing Finance Ltd — Branch Scraper
Website: https://www.srghousingfinance.com/
Contact page: https://www.srghousingfinance.com/contact.html

WARNING: This website appears to use template/placeholder data (page title says
"Unico Housing Finance"). The branch addresses may not be accurate.
Verify independently before using this data.

Pure requests + BeautifulSoup.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "SRG Housing Finance Ltd"
CONTACT_URL = "https://www.srghousingfinance.com/contact.html"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "srg_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "srg_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[-1] if matches else ""


def scrape_srg_branches():
    """Extract branch data from the contact page.
    Only keeps entries that have a valid 6-digit pincode in the address."""
    print(f"Fetching: {CONTACT_URL}")
    resp = requests.get(CONTACT_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []
    seen = set()

    # Get all text content and find city+address pairs
    # The page has simple structure: city name followed by address text
    all_text = soup.get_text(separator="\n")
    lines = [l.strip() for l in all_text.split("\n") if l.strip()]

    for i, line in enumerate(lines):
        # Look for lines that contain a 6-digit pincode (actual addresses)
        pincode = extract_pincode(line)
        if not pincode:
            continue

        address = line.replace("\u2013", "-").replace("\u00e2\u0080\u0093", "-")

        # The city name is typically the line before the address
        city = lines[i - 1].strip() if i > 0 else "Unknown"
        # Skip if city looks like a non-city label
        if len(city) > 50 or any(kw in city.lower() for kw in ["visit", "select", "choose", "confirm", "get in touch"]):
            city = "Unknown"

        key = address
        if key in seen:
            continue
        seen.add(key)

        is_ho = "(head office)" in city.lower() or "head office" in city.lower()
        clean_city = re.sub(r'\s*\(Head Office\)', '', city, flags=re.IGNORECASE).strip()

        branch = {
            "name": f"SRG Housing - {clean_city}",
            "city": clean_city,
            "address": address,
            "pincode": pincode,
            "is_head_office": is_ho,
            "note": "WARNING: Website uses template data. Verify independently.",
        }
        branches.append(branch)

    return branches


def save_results(branches):
    if not branches:
        print("\nNo branches found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {JSON_OUT}")

    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["name", "city", "address", "pincode", "is_head_office", "note"]
    columns = [c for c in priority if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {CSV_OUT}")


def main():
    print(f"{'='*60}")
    print(f"  {COMPANY} - Branch Scraper")
    print(f"  WARNING: Website appears to use template/placeholder data")
    print(f"{'='*60}")
    branches = scrape_srg_branches()
    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        for b in branches:
            print(f"  {b['name']}")
            print(f"     Address: {b['address']}")
    else:
        print("\nNo branches found on the contact page.")
    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
