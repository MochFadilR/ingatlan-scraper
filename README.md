# Ingatlan.com Property Scraper

A Python scraper for extracting real estate listing data from [ingatlan.com](https://ingatlan.com), Hungary's largest property portal. Uses ScraperAPI with JavaScript rendering to bypass Cloudflare protection.

## Features

- **Three scraping modes** in a single script:
  - `single` — scrape one listing URL
  - `batch` — scrape a list of URLs from a text file
  - `search` — auto-discover all listing URLs from a search results page (with pagination)
- Cloudflare bypass via ScraperAPI with JS rendering enabled
- Extracts price, address, description, and full page text per listing
- Auto-saves progress every 50 listings in `search` mode
- Dual output: CSV and JSON

## Tech Stack

- Python 3
- Requests
- Parsel (XPath/CSS parsing)

## Setup

1. Install dependencies:
   ```bash
   pip install requests parsel
   ```

2. Get a free API key from [ScraperAPI](https://www.scraperapi.com)

3. Set your API key as an environment variable:
   ```bash
   export SCRAPER_API_KEY=your_api_key_here   # Linux/macOS
   set SCRAPER_API_KEY=your_api_key_here      # Windows
   ```

4. Configure the script by editing the `KONFIGURASI` section at the top:
   ```python
   MODE = "single"        # single | batch | search
   SINGLE_URL = "https://ingatlan.com/35386626"
   ```

5. Run:
   ```bash
   python scraper.py
   ```

## Modes

### `single`
Scrapes one listing and prints a preview to the terminal.
```python
MODE = "single"
SINGLE_URL = "https://ingatlan.com/35386626"
```

### `batch`
Scrapes multiple listings from a text file (one URL per line).
```python
MODE = "batch"
BATCH_FILE = "urls.txt"
```

### `search`
Discovers all listing URLs from a search results page, then scrapes each one. Supports pagination automatically.
```python
MODE = "search"
SEARCH_URL = "https://ingatlan.com/lista/elado+lakas+..."
```

## Output

Results are saved to:
- `results.csv` — spreadsheet-friendly, raw HTML excluded
- `results.json` — full data including raw HTML
- `listing_urls.txt` — (search mode only) list of discovered URLs

Example CSV columns: `url`, `error`, `price`, `address`, `description`, `details`, `full_text`

## Notes

- ScraperAPI free tier includes 1,000 API credits/month
- `DELAY` (default: 1.5s) controls the wait time between requests to avoid rate limiting
- In `search` mode, results are auto-saved every 50 listings in case of interruption
