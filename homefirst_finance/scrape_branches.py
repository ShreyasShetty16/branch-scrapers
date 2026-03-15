"""Home First Finance Company — Branch Scraper
Website: https://homefirstindia.com/
Branch page: https://homefirstindia.com/branch-locator/

Branch data (173 branches) is embedded as a JSON array in a large inline script.
Fields: city, state, name, addressLine1, addressLine2, postalCode, latitude, longitude,
        primaryNumber, secondaryNumber, slug, etc.
Pure requests + BeautifulSoup + regex. No Selenium needed.
"""

import csv
import json
import re
import os

import requests
from bs4 import BeautifulSoup

COMPANY = "Home First Finance Company"
BRANCH_URL = "https://homefirstindia.com/branch-locator/"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "homefirst_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "homefirst_branches.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
}


def scrape_homefirst_branches():
    """Extract branch data from the embedded JSON array in the page."""
    print(f"Fetching: {BRANCH_URL}")
    resp = requests.get(BRANCH_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    print(f"  Page size: {len(resp.text):,} bytes")

    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []

    for script in soup.find_all("script"):
        txt = script.string or ""
        if len(txt) < 50000 or "postalCode" not in txt:
            continue

        # Find the JSON array containing branch objects
        first_city = txt.find('{"city"')
        if first_city < 0:
            continue

        bracket_pos = txt.rfind("[", max(0, first_city - 100), first_city)
        if bracket_pos < 0:
            continue

        # Find matching closing bracket
        depth = 0
        end_pos = bracket_pos
        for i in range(bracket_pos, min(len(txt), bracket_pos + 500000)):
            if txt[i] == "[":
                depth += 1
            elif txt[i] == "]":
                depth -= 1
                if depth == 0:
                    end_pos = i + 1
                    break

        try:
            raw_branches = json.loads(txt[bracket_pos:end_pos])
        except json.JSONDecodeError:
            continue

        for b in raw_branches:
            if not b.get("isActive", True):
                continue

            addr_parts = [b.get("addressLine1", ""), b.get("addressLine2", "")]
            address = ", ".join(p.strip() for p in addr_parts if p and p.strip())

            branch = {
                "name": (b.get("name") or "").strip(),
                "city": (b.get("city") or "").strip(),
                "state": (b.get("state") or "").strip(),
                "address": address,
                "pincode": str(b.get("postalCode", "")),
                "phone": (b.get("primaryNumber") or "").strip(),
                "phone2": (b.get("secondaryNumber") or "").strip(),
                "latitude": b.get("latitude", ""),
                "longitude": b.get("longitude", ""),
            }
            # Clean empty phone2
            if not branch["phone2"]:
                del branch["phone2"]
            branches.append(branch)
        break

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
    priority = ["name", "city", "state", "address", "pincode", "phone", "phone2", "latitude", "longitude"]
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

    branches = scrape_homefirst_branches()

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
            print(f"  {b['name']} ({b['city']}, {b['state']})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")
            print(f"     Phone: {b.get('phone', 'N/A')}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
