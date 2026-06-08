import os
import requests
import json
import csv
import time
from pathlib import Path
from parsel import Selector
from dotenv import load_dotenv
load_dotenv()
# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────

API_KEY = os.getenv("SCRAPER_API_KEY")

# Select mode:
# "single" — scrape a single URL
# "batch"  — scrape multiple URLs from a text file
# "search" — discover and scrape all listings from a search results page

MODE = "single"

# For MODE = "single"
SINGLE_URL = "https://ingatlan.com/35386626"

# For MODE = "batch" — create urls.txt with one URL per line
BATCH_FILE = "urls.txt"

# For MODE = "search"
SEARCH_URL = "https://ingatlan.com/lista/elado+lakas+2-emelet-felett+csak-kepes+utcai-kilatas+kertre-nezo+panoramas+v-ker"

# ─────────────────────────────────────────────
OUTPUT_CSV  = "results.csv"
OUTPUT_JSON = "results.json"
DELAY       = 1.5   # seconds between requests


# ─────────────────────────────────────────────
# CORE
# ─────────────────────────────────────────────

def scrape_url(url: str) -> dict:
    """Fetch a single URL via ScraperAPI and return parsed data as a dict."""
    api_url = "http://api.scraperapi.com"
    params  = {
        "api_key": API_KEY,
        "url":     url,
        "render":  "true",
    }

    try:
        resp = requests.get(api_url, params=params, timeout=60)
    except requests.exceptions.Timeout:
        return {"url": url, "error": "TIMEOUT", "full_text": ""}
    except requests.exceptions.RequestException as e:
        return {"url": url, "error": str(e), "full_text": ""}

    if resp.status_code != 200:
        return {"url": url, "error": f"HTTP_{resp.status_code}", "full_text": resp.text[:300]}

    html = resp.text

    # Check if still blocked
    if "csak egy gyors" in html.lower() or "munkamenet azonosító" in html.lower():
        return {"url": url, "error": "BLOCKED_BY_CLOUDFLARE", "full_text": ""}

    sel  = Selector(text=html)
    data = {"url": url, "error": None, "full_text": "", "raw_html": html}

    data["full_text"] = " ".join(
        t.strip() for t in sel.xpath(
            "//body//*[not(self::script or self::style or self::noscript)]//text()"
        ).getall() if t.strip()
    )

    def try_xpath(*selectors):
        for s in selectors:
            val = sel.xpath(s + "/text()").get()
            if val and val.strip():
                return val.strip()
        return ""

    data["price"]       = try_xpath("//div[contains(@class, 'listing-property')]/span/span")
    data["address"]     = try_xpath("//section[@id='hero']//span[contains(@class, 'card-title')]")
    data["description"] = try_xpath("//*[contains(@class, 'description')]", "//*[contains(@class, 'leiras')]")
    data["details"]     = try_xpath("//section[@id='content']//p[@id='listing-description']")

    return data


def get_listing_urls_from_search(search_url: str) -> list:
    """Collect all listing URLs from a search results page, following pagination."""
    import re

    urls     = []
    curr_url = search_url
    page_num = 1

    while curr_url:
        print(f"  [*] Search page #{page_num}: {curr_url}")

        params = {"api_key": API_KEY, "url": curr_url, "render": "true"}

        try:
            resp = requests.get("http://api.scraperapi.com", params=params, timeout=60)
        except Exception as e:
            print(f"  [!] Error: {e}")
            break

        sel = Selector(text=resp.text)

        new_links = []
        for href in sel.css("a::attr(href)").getall():
            if re.search(r'/\d+$', href):
                full = href if href.startswith("http") else f"https://ingatlan.com{href}"
                if full not in urls:
                    new_links.append(full)

        urls.extend(new_links)
        print(f"  [+] {len(new_links)} new listings found (total: {len(urls)})")

        next_href = sel.css("a[rel='next']::attr(href), .pagination-next::attr(href)").get()
        if next_href:
            curr_url = next_href if next_href.startswith("http") else f"https://ingatlan.com{next_href}"
            page_num += 1
        else:
            curr_url = None

        time.sleep(DELAY)

    return urls


def save_results(results: list):
    """Save results to both JSON and CSV."""
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    if results:
        fieldnames = [k for k in results[0].keys() if k != "raw_html"]
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(results)

    print(f"\n[+] Results saved:")
    print(f"    CSV  : {OUTPUT_CSV}")
    print(f"    JSON : {OUTPUT_JSON}")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    if API_KEY == "YOUR_SCRAPERAPI_KEY_HERE":
        print("[!] Please set your SCRAPER_API_KEY environment variable first.")
        return

    if MODE == "single":
        print(f"[*] Scraping: {SINGLE_URL}")
        result = scrape_url(SINGLE_URL)

        print("\n" + "="*60)
        print(f"URL     : {result['url']}")
        print(f"Error   : {result.get('error') or '-'}")
        print(f"Price   : {result.get('price') or '-'}")
        print(f"Address : {result.get('address') or '-'}")
        print(f"\nFull text preview (first 500 chars):")
        print("-"*40)
        print((result.get("full_text") or "")[:500])

        save_results([result])

    elif MODE == "batch":
        urls    = [u.strip() for u in Path(BATCH_FILE).read_text(encoding="utf-8").splitlines() if u.strip()]
        results = []
        print(f"[*] Total URLs: {len(urls)}")

        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] {url}")
            result = scrape_url(url)
            results.append(result)
            print(f"  [{result.get('error') or 'OK'}]")
            time.sleep(DELAY)

        save_results(results)
        errors = sum(1 for r in results if r.get("error"))
        print(f"\n[+] Done: {len(results)} listings, {errors} errors")

    elif MODE == "search":
        print("[*] Collecting listing URLs from search page...")
        listing_urls = get_listing_urls_from_search(SEARCH_URL)
        print(f"[+] Total listings found: {len(listing_urls)}")

        Path("listing_urls.txt").write_text("\n".join(listing_urls), encoding="utf-8")
        print("[+] URL list saved to listing_urls.txt")

        results = []
        for i, url in enumerate(listing_urls, 1):
            print(f"[{i}/{len(listing_urls)}] {url}")
            result = scrape_url(url)
            results.append(result)
            print(f"  [{result.get('error') or 'OK'}]")
            time.sleep(DELAY)

            # Auto-save every 50 listings
            if i % 50 == 0:
                save_results(results)
                print(f"  [*] Auto-saved {i} listings...")

        save_results(results)
        errors = sum(1 for r in results if r.get("error"))
        print(f"\n[+] Done: {len(results)} listings, {errors} errors")


if __name__ == "__main__":
    main()