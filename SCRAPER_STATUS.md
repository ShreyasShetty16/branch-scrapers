# Scraper Status Report

Generated: March 2026

## Working Scrapers (14)

| # | Company | Folder | Method | Branches | Notes |
|---|---------|--------|--------|----------|-------|
| 1 | Aavas Financiers Ltd | `aavas_financiers/` | AJAX API (`/umbraco/api/BranchApi/GetBranches`) | 422 | Reliable API endpoint |
| 2 | Aptus Value Housing Finance | `aptus_value_housing/` | Static HTML accordion panels | 301 | Parses state-wise accordion sections |
| 3 | Bajaj Housing Finance Ltd | `bajaj_housing_finance/` | Static JSON file (Liferay CMS) | 93 | Direct JSON download, includes lat/lng |
| 4 | Can Fin Homes Ltd | `canfin_homes/` | Static HTML table | 249 | Simple table parsing |
| 5 | GIC Housing Finance Ltd | `gic_housing_finance/` | Static HTML (customercarelink.com) | 84 | Third-party listing page |
| 6 | Home First Finance Company | `homefirst_finance/` | Embedded JSON array in HTML | 170 | JS array extracted from page source |
| 7 | HUDCO | `hudco/` | Static HTML (third-party page) | 21 | Regional/zonal offices |
| 8 | Ind Bank Housing Ltd | `ind_bank_housing/` | Hardcoded data | 1 | Company stopped fresh lending; single office |
| 9 | India Home Loan Ltd | `india_home_loan/` | Static HTML parsing | 4 | City+address pairs from /Home/ContactUs |
| 10 | India Shelter Finance Corp | `india_shelter_finance/` | Next.js RSC payload parsing | 102 | Parses React Server Components streaming data from branch.indiashelter.in |
| 11 | LIC Housing Finance Ltd | `lic_housing_finance/` | WordPress REST API | 326 | `/wp-json/branch-locator/v1/branches` with Basic auth |
| 12 | PNB Housing Finance Ltd | `pnb_housing_finance/` | Liferay portlet AJAX API | 166 | Paginated API with state/city filters |
| 13 | SRG Housing Finance Ltd | `srg_housing_finance/` | Static HTML parsing | 4 | Template site with placeholder data; only valid-pincode entries kept |
| 14 | Star Housing Finance Ltd | `star_housing_finance/` | Static HTML parsing | 24 | `/locate-us/` page lists all offices (site can be slow) |

### Aadhar Housing (separate scripts, not using shared utils)
| Company | Folder | Scripts | Notes |
|---------|--------|---------|-------|
| Aadhar Housing Finance Ltd | `aadhar_housing/` | `scrape_aadhar_branches.py` (Selenium), `scrape_aadhar_branches_lite.py` (requests) | ~500+ branches; lite version works without Selenium |

## Non-Working Scrapers (7)

| # | Company | Folder | Issue | Possible Fix |
|---|---------|--------|-------|--------------|
| 1 | Repco Home Finance Ltd | `repco_home_finance/` | Website is a minimal single-page site; no branch locator accessible via HTTP | Selenium with anti-bot bypass; company has 100+ branches across South India |
| 2 | Sammaan Capital Ltd | `sammaan_capital/` | Incapsula/Imperva WAF blocks all non-browser requests; branch locator is JS-only | `undetected-chromedriver` + Selenium; 200+ branches nationwide |
| 3 | Reliance Home Finance (Authum) | `reliance_home_finance/` | Company acquired by Authum; no branch network exists | Dead end — only corporate office available |
| 4 | Fynx Capital Ltd | `fynx_capital/` | MSME lender, not housing finance; only registered office | No branch data to scrape |
| 5 | Star Housing Finance Ltd | `star_housing_finance/` | Site is live but very slow/intermittent from some networks | Script works when site is reachable; retry later |
| 6 | Ruparel Food Products Ltd | `ruparel_foods/` | Food company, not housing finance | No branch locator |
| 7 | Sahara Housingfina Corp | `sahara_housingfina/` | Website down (SSL error); company largely wound down | No data available |

## Output Files

Each working scraper produces:
- `{company}_branches.json` — JSON array of branch objects
- `{company}_branches.csv` — CSV file (Excel-compatible, UTF-8 BOM)

## Common Fields

| Field | Description | Availability |
|-------|-------------|--------------|
| `name` | Branch/office name | All scrapers |
| `address` | Full street address | All scrapers |
| `city` | City name | Most scrapers |
| `state` | State/UT | Most scrapers |
| `pincode` | 6-digit PIN code | Most scrapers |
| `phone` | Phone number | Many scrapers |
| `email` | Email address | Some scrapers |
| `latitude` | GPS latitude | Bajaj, India Shelter, PNB |
| `longitude` | GPS longitude | Bajaj, India Shelter, PNB |
