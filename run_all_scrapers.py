"""
Master script to run all housing finance branch scrapers.
Runs each company's scraper in its own folder.

Usage:
    python run_all_scrapers.py          # Run all
    python run_all_scrapers.py aavas    # Run specific (partial match)
"""

import subprocess
import sys
import os
from pathlib import Path

SCRAPERS = [
    ("aadhar_housing", "Aadhar Housing Finance Ltd"),
    ("aavas_financiers", "Aavas Financiers Ltd"),
    ("aptus_value_housing", "Aptus Value Housing Finance"),
    ("bajaj_housing_finance", "Bajaj Housing Finance Ltd"),
    ("canfin_homes", "Can Fin Homes Ltd"),
    ("fynx_capital", "Fynx Capital Ltd"),
    ("gic_housing_finance", "GIC Housing Finance Ltd"),
    ("homefirst_finance", "Home First Finance Company"),
    ("hudco", "HUDCO"),
    ("india_home_loan", "India Home Loan Ltd"),
    ("india_shelter_finance", "India Shelter Finance Corp"),
    ("ind_bank_housing", "Ind Bank Housing Ltd"),
    ("lic_housing_finance", "LIC Housing Finance Ltd"),
    ("pnb_housing_finance", "PNB Housing Finance Ltd"),
    ("repco_home_finance", "Repco Home Finance Ltd"),
    ("reliance_home_finance", "Reliance Home Finance (Authum)"),
    ("ruparel_foods", "Ruparel Food Products Ltd"),
    ("sahara_housingfina", "Sahara Housingfina Corp"),
    ("sammaan_capital", "Sammaan Capital Ltd"),
    ("srg_housing_finance", "SRG Housing Finance Ltd"),
    ("star_housing_finance", "Star Housing Finance Ltd"),
]


def main():
    filter_term = sys.argv[1].lower() if len(sys.argv) > 1 else None
    root = Path(__file__).parent

    results = {}
    for folder, name in SCRAPERS:
        if filter_term and filter_term not in folder.lower() and filter_term not in name.lower():
            continue

        script = root / folder / "scrape_branches.py"
        if not script.exists():
            # Aadhar Housing: prefer lite (requests-only) version over Selenium version
            script = root / folder / "scrape_aadhar_branches_lite.py"
        if not script.exists():
            script = root / folder / "scrape_aadhar_branches.py"
        if not script.exists():
            print(f"  SKIP: {name} (script not found)")
            continue

        print(f"\n{'='*60}")
        print(f"  Running: {name}")
        print(f"  Folder:  {folder}/")
        print(f"{'='*60}")

        try:
            result = subprocess.run(
                [sys.executable, str(script)],
                cwd=str(root / folder),
                capture_output=False,
                timeout=300,
            )
            results[name] = "OK" if result.returncode == 0 else f"FAIL (exit {result.returncode})"
        except subprocess.TimeoutExpired:
            results[name] = "TIMEOUT"
        except Exception as e:
            results[name] = f"ERROR: {e}"

    print(f"\n\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    for name, status in results.items():
        print(f"  {name:45s} {status}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
