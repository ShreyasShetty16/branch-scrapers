"""India Shelter Finance Corporation Ltd — Branch Scraper

Website: https://branch.indiashelter.in/
Method:  Parse React Server Components (RSC) streaming payload from Next.js 13+ pages.
         The branch subdomain uses App Router with no traditional API endpoints.
         Branch data is embedded in self.__next_f.push() chunks as structured objects
         with storeCode, title, fullAddress, storefrontAddress (postalCode, state, city),
         and lat/lng coordinates.

         We scrape the homepage + all /location/{state} pages to collect branches.
"""

import sys
import os
import re
import json
import time

import requests
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "India Shelter Finance Corporation Ltd"
BRANCH_BASE = "https://branch.indiashelter.in"
JSON_OUT = os.path.join(SCRIPT_DIR, "india_shelter_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "india_shelter_branches.csv")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

# Known state location pages on the branch subdomain
LOCATION_SLUGS = [
    "delhi", "gujarat", "haryana", "madhya-pradesh",
    "punjab", "rajasthan", "uttar-pradesh", "uttarakhand",
]


def extract_rsc_content(html: str) -> str:
    """Extract and concatenate all RSC push chunk payloads from HTML."""
    pushes = re.findall(r'self\.__next_f\.push\(\[(\d+),"(.*?)"\]\)', html, re.DOTALL)
    rsc = ""
    for _, content in pushes:
        content = content.replace('\\"', '"').replace('\\\\', '\\')
        content = content.replace('\\n', '\n').replace('\\t', '\t')
        rsc += content
    return rsc


def extract_branches_from_rsc(rsc: str) -> list[dict]:
    """Parse branch objects from RSC content."""
    branches = []
    for m in re.finditer(
        r'\{"storeCode":"(\d+)","title":"([^"]+)","fullAddress":"([^"]*)"', rsc
    ):
        chunk = rsc[m.start():m.start() + 2000]
        branch = {
            "name": m.group(2).replace("\\u0026", "&"),
            "address": m.group(3).replace("\\u0026", "&"),
            "store_code": m.group(1),
        }

        pc = re.search(r'"postalCode":"(\d+)"', chunk)
        if pc:
            branch["pincode"] = pc.group(1)

        area = re.search(r'"administrativeArea":"([^"]*)"', chunk)
        if area and area.group(1):
            branch["state"] = area.group(1)

        loc = re.search(r'"locality":"([^"]*)"', chunk)
        if loc and loc.group(1):
            branch["city"] = loc.group(1)

        coords = re.search(r'\[(\d+\.\d+),(\d+\.\d+)\]', chunk)
        if coords:
            branch["latitude"] = coords.group(1)
            branch["longitude"] = coords.group(2)

        phone = re.search(r'"phoneNumbers":\["([^"]+)"', chunk)
        if phone:
            branch["phone"] = phone.group(1)

        branches.append(branch)
    return branches


def discover_location_slugs(html: str) -> list[str]:
    """Find /location/{slug} links in the homepage HTML."""
    found = re.findall(r'href="/location/([^"]+)"', html)
    return sorted(set(found))


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")

    session = requests.Session()
    session.headers.update(HEADERS)

    # Step 1: Fetch homepage to discover location slugs
    print("\n[1] Fetching branch homepage...")
    resp = session.get(BRANCH_BASE + "/", timeout=30)
    resp.raise_for_status()

    # Discover location pages from homepage links
    discovered = discover_location_slugs(resp.text)
    slugs = discovered if discovered else LOCATION_SLUGS
    print(f"    Location pages: {slugs}")

    # Step 2: Scrape each location page
    seen_codes = set()
    all_branches = []

    pages_to_scrape = [("/", "Homepage")] + [
        (f"/location/{s}", s.replace("-", " ").title()) for s in slugs
    ]

    for path, label in pages_to_scrape:
        url = BRANCH_BASE + path
        try:
            if path != "/":
                time.sleep(0.5)  # polite delay
            r = session.get(url, timeout=30)
            r.raise_for_status()
        except Exception as e:
            print(f"    {label}: ERROR — {e}")
            continue

        rsc = extract_rsc_content(r.text)
        branches = extract_branches_from_rsc(rsc)

        new_count = 0
        for b in branches:
            code = b.get("store_code", "")
            if code and code not in seen_codes:
                seen_codes.add(code)
                all_branches.append(b)
                new_count += 1

        print(f"    {label}: {new_count} new branches (page had {len(branches)})")

    print(f"\n    Total unique branches: {len(all_branches)}")

    # Step 3: Save results
    if all_branches:
        # Clean up name field (remove "India Shelter Home Loans | " prefix)
        for b in all_branches:
            name = b.get("name", "")
            if "|" in name:
                b["name"] = name.split("|", 1)[-1].strip()

        with open(JSON_OUT, "w", encoding="utf-8") as f:
            json.dump(all_branches, f, indent=2, ensure_ascii=False)
        print(f"\n    JSON saved: {JSON_OUT}")

        df = pd.DataFrame(all_branches)
        df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
        print(f"    CSV saved:  {CSV_OUT}")

        print(f"\n    Summary:")
        print(f"      Branches: {len(all_branches)}")
        if "state" in df.columns:
            print(f"      States:   {df['state'].nunique()}")
            print(f"      By state: {df['state'].value_counts().to_dict()}")
        if "city" in df.columns:
            print(f"      Cities:   {df['city'].nunique()}")
    else:
        print("\n    WARNING: No branches found!")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
