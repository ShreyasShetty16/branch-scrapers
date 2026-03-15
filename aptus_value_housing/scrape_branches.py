"""Aptus Value Housing Finance India Ltd — Branch Scraper
Website: https://www.aptusindia.com/
Branch page: https://www.aptusindia.com/branch-network

HTML structure: accordion panels per state, each containing <h2> (city) + <p> (address) pairs.
No Selenium needed — pure requests + BeautifulSoup.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "Aptus Value Housing Finance India Ltd"
BRANCH_URL = "https://www.aptusindia.com/branch-network"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "aptus_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "aptus_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def extract_pincode(text: str) -> str:
    """Extract 6-digit Indian pincode from text."""
    matches = re.findall(r'(\d{3}\s?\d{3})', text)
    for m in matches:
        clean = m.replace(" ", "")
        if len(clean) == 6:
            return clean
    return ""


def scrape_aptus_branches():
    """Fetch and parse all branches from the static HTML page."""
    print(f"Fetching: {BRANCH_URL}")
    resp = requests.get(BRANCH_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    print(f"  Page size: {len(resp.text):,} bytes")

    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []

    # Each state is in a div.vc_tta-panel
    panels = soup.select("div.vc_tta-panel")
    for panel in panels:
        # State name is in the panel heading h4
        heading = panel.select_one("div.vc_tta-panel-heading")
        state = heading.get_text(strip=True) if heading else "Unknown"
        if state == "TamilNadu":
            state = "Tamil Nadu"

        # Branches are in div.panel-body as <h2> (city) + <p> (address) pairs
        body = panel.select_one("div.panel-body")
        if not body:
            continue

        h2_tags = body.find_all("h2")
        for h2 in h2_tags:
            city = h2.get_text(strip=True)
            if not city:
                continue

            # Address is in the next <p> sibling
            address = ""
            next_el = h2.find_next_sibling()
            while next_el and next_el.name not in ("h2", "hr"):
                if next_el.name == "p":
                    address = next_el.get_text(separator=" ", strip=True)
                    break
                next_el = next_el.find_next_sibling()

            branch = {
                "name": city,
                "city": city,
                "state": state,
                "address": address,
            }
            pincode = extract_pincode(address)
            if pincode:
                branch["pincode"] = pincode

            branches.append(branch)

    return branches


def save_results(branches):
    """Save branches to JSON and CSV files."""
    if not branches:
        print("\nNo branches found.")
        return

    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {JSON_OUT}")

    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["name", "address", "city", "state", "pincode"]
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
    print(f"{'='*60}")

    branches = scrape_aptus_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")
        state_counts = {}
        for b in branches:
            s = b.get("state", "Unknown")
            state_counts[s] = state_counts.get(s, 0) + 1
        print("\nBranches by state:")
        for state, count in sorted(state_counts.items()):
            print(f"  {state}: {count}")

        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  {b.get('name')} ({b.get('state')})")
            print(f"     Address: {b.get('address', '')[:80]}...")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
