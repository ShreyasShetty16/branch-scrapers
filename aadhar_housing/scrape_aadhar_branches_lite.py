"""
Aadhar Housing Finance - Branch Scraper (Lite / No Selenium)
=============================================================
Attempts to fetch branch data using requests only.
Falls back to scraping the regional customer service center page
which lists branch contact info in static HTML.

Requirements:
    pip install requests beautifulsoup4 pandas

Usage:
    python scrape_aadhar_branches_lite.py
"""

import csv
import json
import re
import sys
import time

try:
    import requests
except ImportError:
    print("requests is required. Install: pip install requests")
    sys.exit(1)

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("beautifulsoup4 is required. Install: pip install beautifulsoup4")
    sys.exit(1)

try:
    import pandas as pd
except ImportError:
    pd = None

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

OUTPUT_JSON = "aadhar_branches.json"
OUTPUT_CSV = "aadhar_branches.csv"


def scrape_regional_centers():
    """
    Scrape the Regional Centralized Customer Service Center page.
    This page lists regional offices with contact details in static HTML.
    """
    url = "https://aadharhousing.com/customer-relations/regional-centralized-customer-service-center"
    print(f"Fetching: {url}")

    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    branches = []
    # Look for tables or structured content with branch info
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        header_cells = []
        for row in rows:
            cells = row.find_all(["th", "td"])
            texts = [c.get_text(strip=True) for c in cells]
            if not header_cells and any(
                kw in " ".join(texts).lower()
                for kw in ["region", "state", "address", "contact", "name"]
            ):
                header_cells = texts
                continue
            if header_cells and len(texts) >= 2:
                branch = {}
                for i, val in enumerate(texts):
                    if i < len(header_cells):
                        branch[header_cells[i].lower().replace(" ", "_")] = val
                    else:
                        branch[f"col_{i}"] = val
                if branch:
                    branches.append(branch)

    # Also look for div-based layouts
    if not branches:
        for div in soup.find_all("div", class_=re.compile(r"branch|office|center|region", re.I)):
            text = div.get_text(separator="\n", strip=True)
            if len(text) > 20:
                branch = parse_text_block(text)
                if branch:
                    branches.append(branch)

    print(f"  Found {len(branches)} regional center(s)")
    return branches


def try_common_api_endpoints():
    """
    Try common API endpoint patterns that branch locators typically use.
    """
    print("\nProbing common API endpoints...")
    branches = []

    base_urls = [
        "https://aadharhousing.com",
        "https://my-branches.aadharhousing.com",
    ]

    api_paths = [
        "/api/branches",
        "/api/branch/list",
        "/api/locations",
        "/api/stores",
        "/api/v1/branches",
        "/api/v1/locations",
        "/wp-json/wp/v2/branches",
        "/wp-json/wp/v2/locations",
        "/branches.json",
        "/locations.json",
        "/data/branches.json",
        "/assets/data/branches.json",
        "/api/getBranches",
        "/api/getAllBranches",
        "/api/branch-locator",
    ]

    for base in base_urls:
        for path in api_paths:
            url = base + path
            try:
                resp = requests.get(url, headers=HEADERS, timeout=10)
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        if isinstance(data, list) and len(data) > 0:
                            print(f"  Found data at: {url} ({len(data)} items)")
                            for item in data:
                                branches.append(normalize_branch(item))
                            return branches
                        elif isinstance(data, dict):
                            for key, val in data.items():
                                if isinstance(val, list) and len(val) > 0:
                                    print(f"  Found data at: {url} -> {key} ({len(val)} items)")
                                    for item in val:
                                        branches.append(normalize_branch(item))
                                    return branches
                    except (json.JSONDecodeError, ValueError):
                        pass
            except requests.RequestException:
                pass

    print("  No API endpoints found.")
    return branches


def scrape_branch_locator_page():
    """
    Fetch the branch locator page and extract any embedded JSON data
    or static content.
    """
    url = "https://aadharhousing.com/other/branch-locator"
    print(f"\nFetching branch locator page: {url}")

    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    branches = []

    # Check for embedded JSON in script tags
    for script in soup.find_all("script"):
        text = script.string or ""
        # Look for branch data arrays in JavaScript
        patterns = [
            r'branches\s*[:=]\s*(\[.*?\])',
            r'locations\s*[:=]\s*(\[.*?\])',
            r'branchData\s*[:=]\s*(\[.*?\])',
            r'storeData\s*[:=]\s*(\[.*?\])',
            r'var\s+data\s*=\s*(\[.*?\]);',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group(1))
                    print(f"  Found embedded branch data ({len(data)} items)")
                    for item in data:
                        branches.append(normalize_branch(item))
                    return branches
                except json.JSONDecodeError:
                    pass

    # Check for JSON-LD structured data
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") in ("LocalBusiness", "FinancialService"):
                    branches.append(parse_jsonld(item))
        except (json.JSONDecodeError, AttributeError):
            pass

    if branches:
        print(f"  Found {len(branches)} branch(es) from structured data")

    return branches


def parse_text_block(text):
    """Parse a text block into a branch dict using regex patterns."""
    branch = {}

    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if lines:
        branch["name"] = lines[0]

    # Phone pattern
    phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,}', text)
    if phone_match:
        branch["phone"] = phone_match.group().strip()

    # Email pattern
    email_match = re.search(r'[\w\.\-]+@[\w\.\-]+\.\w+', text)
    if email_match:
        branch["email"] = email_match.group()

    # Pincode pattern (Indian 6-digit)
    pin_match = re.search(r'\b\d{6}\b', text)
    if pin_match:
        branch["pincode"] = pin_match.group()

    # Store full text as address if nothing else
    if len(lines) > 1:
        branch["address"] = " ".join(lines[1:])

    return branch if len(branch) > 1 else None


def parse_jsonld(data):
    """Parse JSON-LD structured data into a branch dict."""
    branch = {"name": data.get("name", "")}
    addr = data.get("address", {})
    if isinstance(addr, dict):
        parts = [
            addr.get("streetAddress", ""),
            addr.get("addressLocality", ""),
            addr.get("addressRegion", ""),
            addr.get("postalCode", ""),
        ]
        branch["address"] = ", ".join(p for p in parts if p)
        branch["city"] = addr.get("addressLocality", "")
        branch["state"] = addr.get("addressRegion", "")
        branch["pincode"] = addr.get("postalCode", "")
    branch["phone"] = data.get("telephone", "")
    geo = data.get("geo", {})
    if isinstance(geo, dict):
        branch["latitude"] = geo.get("latitude", "")
        branch["longitude"] = geo.get("longitude", "")
    return branch


def normalize_branch(item):
    """Normalize a branch dict from various API formats."""
    if not isinstance(item, dict):
        return {"raw_data": str(item)}

    branch = {}
    field_map = {
        "name": ["name", "branch_name", "branchName", "BranchName", "title", "Name"],
        "address": ["address", "full_address", "fullAddress", "Address"],
        "city": ["city", "City", "cityName"],
        "state": ["state", "State", "stateName"],
        "pincode": ["pincode", "pin", "zipcode", "postalCode", "Pincode"],
        "phone": ["phone", "Phone", "mobile", "contact", "telephone"],
        "email": ["email", "Email", "emailId"],
        "latitude": ["latitude", "lat", "Latitude"],
        "longitude": ["longitude", "lng", "Longitude"],
    }
    for field, keys in field_map.items():
        for key in keys:
            if key in item and item[key]:
                branch[field] = str(item[key]).strip()
                break
    if not branch:
        branch["raw_data"] = json.dumps(item)
    return branch


def save_results(branches):
    """Save results to JSON and CSV."""
    if not branches:
        print("\nNo branches found.")
        return

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(branches, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(branches)} branches to {OUTPUT_JSON}")

    all_keys = set()
    for b in branches:
        all_keys.update(b.keys())
    priority = ["name", "address", "city", "state", "pincode", "phone", "email",
                "latitude", "longitude"]
    columns = [c for c in priority if c in all_keys]
    columns += sorted(all_keys - set(columns))

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(branches)
    print(f"Saved {len(branches)} branches to {OUTPUT_CSV}")

    if pd:
        df = pd.DataFrame(branches)
        print(f"\nTotal branches: {len(df)}")
        if "state" in df.columns:
            print(f"States covered: {df['state'].nunique()}")


def main():
    print("=" * 60)
    print("  Aadhar Housing - Branch Scraper (Lite)")
    print("=" * 60)

    all_branches = []

    # 1. Try API endpoints
    api_branches = try_common_api_endpoints()
    all_branches.extend(api_branches)

    # 2. Scrape branch locator page for embedded data
    locator_branches = scrape_branch_locator_page()
    all_branches.extend(locator_branches)

    # 3. Scrape regional service centers
    regional = scrape_regional_centers()
    all_branches.extend(regional)

    # Deduplicate
    seen = set()
    unique = []
    for b in all_branches:
        key = (b.get("name", "").lower(), b.get("address", "").lower())
        if key != ("", "") and key not in seen:
            seen.add(key)
            unique.append(b)

    if not unique:
        print("\n** No branch data found via lite scraping. **")
        print("The branch locator loads data dynamically via JavaScript.")
        print("Please use the Selenium-based script instead:")
        print("  python scrape_aadhar_branches.py")
    else:
        save_results(unique)

    print("\nDone.")


if __name__ == "__main__":
    main()
