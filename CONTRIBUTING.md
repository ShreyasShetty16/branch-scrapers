# Contributing

Thanks for your interest in contributing!

## Setup

```bash
git clone <repo-url>
cd <repo>
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Adding a new scraper

1. Create a folder: `company_name/`
2. Add `scrape_branches.py` inside it
3. Use helpers from `shared_scraper_utils.py` where possible (`save_results`, `normalize_branch`, `deduplicate`, etc.)
4. Output both JSON and CSV files
5. Register the scraper in `run_all_scrapers.py` and `webapp.py`
6. Update `SCRAPER_STATUS.md`

## Branch data format

Each branch should have these fields (when available):

```json
{
  "name": "Branch Name",
  "address": "Full address",
  "city": "City",
  "state": "State",
  "pincode": "123456",
  "phone": "1234567890",
  "email": "branch@example.com"
}
```

## Guidelines

- Keep scrapers simple and focused on one company each
- Use `requests` + `BeautifulSoup` when possible; only use Selenium when JS rendering is required
- Respect rate limits — add reasonable delays between requests
- Don't commit credentials or API keys
- Run `flake8 --max-line-length=120` before submitting

## Running

```bash
python run_all_scrapers.py              # all scrapers
python run_all_scrapers.py bajaj        # single scraper (partial match)
python webapp.py                        # web dashboard at localhost:5000
```
