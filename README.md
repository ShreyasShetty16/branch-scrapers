# Housing Finance Branch Scrapers (India)

Python web scrapers to extract branch/office details from Indian housing finance companies. Each company has its own folder with a dedicated scraper. Output in JSON + CSV.

## Quick Start

```bash
pip install -r requirements.txt
python run_all_scrapers.py            # Run all
python run_all_scrapers.py bajaj      # Run one (partial match)
```

## Web Dashboard

A single-page web app to browse and download branch data:

```bash
python webapp.py
# Open http://localhost:5000
```

Click a company name → **Generate** to view branches on-screen → **Download** to get CSV.

## Scraper Status

See [SCRAPER_STATUS.md](SCRAPER_STATUS.md) for full details.

| # | Company | Branches | Status |
|---|---------|----------|--------|
| 1 | Aadhar Housing Finance | ~500+ | ✅ Working |
| 2 | Aavas Financiers | 422 | ✅ Working |
| 3 | Aptus Value Housing | 301 | ✅ Working |
| 4 | Bajaj Housing Finance | 93 | ✅ Working |
| 5 | Can Fin Homes | 249 | ✅ Working |
| 6 | GIC Housing Finance | 84 | ✅ Working |
| 7 | Home First Finance | 170 | ✅ Working |
| 8 | HUDCO | 21 | ✅ Working |
| 9 | Ind Bank Housing | 1 | ✅ Working |
| 10 | India Home Loan | 4 | ✅ Working |
| 11 | India Shelter Finance | 102 | ✅ Working |
| 12 | LIC Housing Finance | 326 | ✅ Working |
| 13 | PNB Housing Finance | 166 | ✅ Working |
| 14 | SRG Housing Finance | 4 | ✅ Working |
| 15 | Star Housing Finance | 24 | ✅ Working (slow site) |
| 16 | Repco Home Finance | 2 (offices) | ⚠️ No branch locator |
| 17 | Sammaan Capital | 2 (offices) | ⚠️ WAF blocked |
| 18 | Reliance Home Finance | 1 (office) | ℹ️ Acquired by Authum |
| 19 | Fynx Capital | 1 (office) | ℹ️ Not housing finance |
| 20 | Ruparel Foods | 0 | ℹ️ Food company |
| 21 | Sahara Housingfina | 0 | ❌ Site down |

## Dependencies

```
requests, beautifulsoup4, pandas    # Core (all scrapers)
flask                                # Web dashboard (optional)
selenium, webdriver-manager          # Aadhar full version (optional)
```

## Notes

- Scrapers are for personal/research use. Respect each site's Terms of Service.
- Re-run periodically for updated data.
- Sammaan Capital (formerly Indiabulls Housing Finance) and Repco need Selenium for full branch lists.
