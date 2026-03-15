"""LIC Housing Finance Ltd — Branch Scraper
Website: https://www.lichousing.com/
Branch Locator: https://www.lichousing.com/branch-locator

Uses the WordPress REST API endpoint:
  /wp-json/branch-locator/v1/branches → returns all branches with full details
  /wp-json/branch-locator/v1/branch-types → returns branch type categories

Pure requests, no Selenium needed.
"""

import csv
import json
import re
import os
import base64

import requests

COMPANY = "LIC Housing Finance Ltd"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_OUT = os.path.join(SCRIPT_DIR, "lic_housing_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "lic_housing_branches.csv")

API_BASE = "https://www.lichousing.com/wp-json/branch-locator/v1"
API_USERNAME = "lichousing"
API_PASSWORD = "housing@2025"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


def get_auth_headers():
    """Build headers with Basic auth."""
    auth_str = base64.b64encode(
        f"{API_USERNAME}:{API_PASSWORD}".encode()
    ).decode()
    return {**HEADERS, "Authorization": f"Basic {auth_str}"}


def extract_pincode(text: str) -> str:
    matches = re.findall(r'(\d{6})', text)
    return matches[-1] if matches else ""


def scrape_lic_branches():
    """Fetch all branches via the WordPress REST API."""
    headers = get_auth_headers()

    # Get branch types for reference
    print("Fetching branch types...")
    resp = requests.get(f"{API_BASE}/branch-types", headers=headers, timeout=30)
    resp.raise_for_status()
    types_data = resp.json()
    type_map = {}
    if types_data.get("status") == "success":
        for bt in types_data["data"].get("branch_types", []):
            type_map[bt["id"]] = bt["type_name"]
            print(f"  Type {bt['id']}: {bt['type_name']} ({bt.get('branch_count', '?')} branches)")

    # Get all branches
    print("\nFetching all branches...")
    resp = requests.get(f"{API_BASE}/branches", headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "success":
        print(f"  API error: {data.get('message', 'Unknown')}")
        return []

    raw_branches = data.get("data", [])
    print(f"  Got {len(raw_branches)} raw branch entries")

    branches = []
    for b in raw_branches:
        # Build full address from address_1, address_2, address_3
        addr_parts = [
            b.get("address_1", ""),
            b.get("address_2", ""),
            b.get("address_3", ""),
        ]
        address = ", ".join(p.strip().rstrip(",") for p in addr_parts if p and p.strip())

        # Get city from address or area_office_city
        city = (b.get("area_office_city") or "").strip()
        state = (b.get("state_name") or b.get("region") or "").strip()

        # Extract pincode from address
        pincode = (b.get("pincode") or "").strip()
        if not pincode:
            pincode = extract_pincode(address)

        branch = {
            "name": (b.get("office_name") or "").strip(),
            "branch_type": type_map.get(b.get("branch_type_id", ""), ""),
            "city": city,
            "state": state,
            "address": address,
            "pincode": pincode,
            "phone": (b.get("phone") or b.get("std_code", "") + (b.get("phone_no") or "")).strip(),
            "email": (b.get("email") or "").strip(),
            "incharge": (b.get("incharge_name") or "").strip(),
            "designation": (b.get("designation") or "").strip(),
            "latitude": b.get("latitude", ""),
            "longitude": b.get("longitude", ""),
        }

        # Clean up empty fields
        branch = {k: v for k, v in branch.items() if v}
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
    priority = ["name", "branch_type", "city", "state", "address", "pincode",
                "phone", "email", "incharge", "designation", "latitude", "longitude"]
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

    branches = scrape_lic_branches()

    if branches:
        print(f"\nTotal branches found: {len(branches)}")

        # Count by type
        type_counts = {}
        for b in branches:
            t = b.get("branch_type", "Unknown")
            type_counts[t] = type_counts.get(t, 0) + 1
        print("\nBranches by type:")
        for t, c in sorted(type_counts.items()):
            print(f"  {t}: {c}")

        print(f"\nSample (first 3):")
        for b in branches[:3]:
            print(f"  {b.get('name', 'N/A')} ({b.get('branch_type', '')})")
            print(f"     Address: {b.get('address', 'N/A')[:80]}")
            print(f"     Phone: {b.get('phone', 'N/A')}")

    save_results(branches)
    print("\nDone.")


if __name__ == "__main__":
    main()
