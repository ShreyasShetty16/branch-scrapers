"""Star Housing Finance Ltd — Branch Scraper

Website: https://starhfl.com/
Method:  Parse the /locate-us/ page which lists all offices in plain HTML.
         Each office block has: type + city header, address lines, phone number.
         WordPress site — data is in static HTML, no JS needed.
"""

import sys
import os
import re
import json

import requests
import pandas as pd
from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

COMPANY = "Star Housing Finance Ltd"
BASE_URL = "https://starhfl.com"
LOCATE_URL = f"{BASE_URL}/locate-us/"
JSON_OUT = os.path.join(SCRIPT_DIR, "star_hfl_branches.json")
CSV_OUT = os.path.join(SCRIPT_DIR, "star_hfl_branches.csv")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

# State lookup by city for enrichment
CITY_STATE = {
    "Mumbai": "Maharashtra", "Andheri East": "Maharashtra", "Borivali East": "Maharashtra",
    "Pune": "Maharashtra", "Baramati": "Maharashtra", "Akola": "Maharashtra",
    "Jalgaon": "Maharashtra", "Hingoli": "Maharashtra", "Ahmednagar": "Maharashtra",
    "Mahad": "Maharashtra", "Vashi": "Maharashtra", "Navi Mumbai": "Maharashtra",
    "Khargone": "Madhya Pradesh", "Indore": "Madhya Pradesh", "Dewas": "Madhya Pradesh",
    "Dhar": "Madhya Pradesh",
    "Chennai": "Tamil Nadu", "Kanchipuram": "Tamil Nadu", "Sholingur": "Tamil Nadu",
    "Surat": "Gujarat", "Vapi": "Gujarat", "Vyara": "Gujarat",
    "Udaipur": "Rajasthan", "Jaipur": "Rajasthan",
    "Ghaziabad": "Uttar Pradesh", "Meerut": "Uttar Pradesh",
}


def parse_locate_us(html: str) -> list[dict]:
    """Parse the /locate-us/ page HTML into branch records."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text("\n", strip=True)

    branches = []
    # Split by office type headers
    # Pattern: "Registered Address", "Corporate Office", "Regional Office – X", "Branch Office – X"
    blocks = re.split(
        r'\n\s*(?=(Registered Address|Corporate Office|Regional Office|Branch Office))',
        text
    )

    for block in blocks:
        block = block.strip()
        if not block:
            continue

        # Extract office type and city from header
        header_match = re.match(
            r'(Registered Address|Corporate Office|Regional Office|Branch Office)'
            r'(?:\s*[–-]\s*(.+?))?$',
            block.split("\n")[0].strip()
        )
        if not header_match:
            continue

        office_type = header_match.group(1).strip()
        city_from_header = (header_match.group(2) or "").strip()

        # Rest of the block is address + phone
        lines = block.split("\n")[1:]
        lines = [l.strip() for l in lines if l.strip()]

        # Extract phone (last line usually, starts with +91)
        phone = ""
        address_lines = []
        for line in lines:
            phone_match = re.search(r'\+91[\s-]?\d[\d\s-]{8,}', line)
            if phone_match:
                phone = phone_match.group(0).strip()
                # There might be address text before the phone on the same line
                before_phone = line[:phone_match.start()].strip().rstrip(",").strip()
                if before_phone:
                    address_lines.append(before_phone)
            else:
                address_lines.append(line)

        full_address = ", ".join(address_lines)
        # Clean up multiple commas/spaces
        full_address = re.sub(r',\s*,', ',', full_address)
        full_address = re.sub(r'\s+', ' ', full_address).strip()

        # Extract pincode
        pincode = ""
        pin_match = re.search(r'[1-9]\d{5}', full_address)
        if pin_match:
            pincode = pin_match.group(0)

        # Determine city
        city = city_from_header
        if not city:
            # Try to extract from address
            if "Mumbai" in full_address:
                city = "Mumbai"
            elif "Borivali" in full_address:
                city = "Mumbai"

        # Determine state
        state = CITY_STATE.get(city, "")

        name = f"Star HFL — {office_type}"
        if city_from_header:
            name = f"Star HFL — {office_type} — {city_from_header}"

        branch = {
            "name": name,
            "address": full_address,
            "city": city if city else city_from_header,
            "pincode": pincode,
            "phone": phone,
            "type": office_type,
        }
        if state:
            branch["state"] = state

        branches.append(branch)

    return branches


def main():
    print(f"{'=' * 60}")
    print(f"  {COMPANY} — Branch Scraper")
    print(f"{'=' * 60}")

    print(f"\n  Fetching {LOCATE_URL} ...")
    try:
        r = requests.get(LOCATE_URL, headers=HEADERS, timeout=30)
        r.raise_for_status()
        print(f"  Response: {r.status_code} ({len(r.text)} bytes)")
    except Exception as e:
        print(f"  ERROR fetching page: {e}")
        print(f"  Site may be temporarily unreachable.")
        print(f"\n{'=' * 60}\n  Done (no data).\n{'=' * 60}")
        return

    branches = parse_locate_us(r.text)
    print(f"  Parsed {len(branches)} offices")

    if branches:
        with open(JSON_OUT, "w", encoding="utf-8") as f:
            json.dump(branches, f, indent=2, ensure_ascii=False)
        print(f"\n  JSON saved: {JSON_OUT}")

        df = pd.DataFrame(branches)
        df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
        print(f"  CSV saved:  {CSV_OUT}")

        print(f"\n  Summary:")
        print(f"    Total offices: {len(branches)}")
        if "type" in df.columns:
            print(f"    By type: {df['type'].value_counts().to_dict()}")
        if "state" in df.columns:
            print(f"    States: {df['state'].value_counts().to_dict()}")
    else:
        print("\n  WARNING: No branches parsed from page.")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
