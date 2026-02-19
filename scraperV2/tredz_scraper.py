"""
Tredz.co.uk product scraper — extracts pricing, specs, and stock data.

Usage:
    python tredz_scraper.py                     # live fetch, two test URLs
    python tredz_scraper.py <url> [<url> ...]   # live fetch, custom URLs
    python tredz_scraper.py --save              # fetch test URLs & cache HTML to dev_cache/
    python tredz_scraper.py --local             # parse from cached HTML (no network)

The key insight: Tredz embeds all product data in a window.INITIAL_DATA
JavaScript object in the page source. We extract and parse that JSON
rather than scraping HTML elements.
"""

import hashlib
import json
import os
import re
import sys
import time

import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, "dev_cache")
BASE_URL = "https://www.tredz.co.uk"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}

INITIAL_DATA_START = re.compile(r"window\.INITIAL_DATA\s*=\s*")


def _cache_path(url: str) -> str:
    """Deterministic cache filename for a URL."""
    url_hash = hashlib.md5(url.encode()).hexdigest()[:10]
    # Use the product ID from the URL if possible, otherwise the hash
    match = re.search(r"_(\d+)\.htm", url)
    product_id = match.group(1) if match else url_hash
    return os.path.join(CACHE_DIR, f"{product_id}_{url_hash}.html")


def save_to_cache(url: str, html: str) -> str:
    """Save raw HTML to dev_cache/ and return the file path."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = _cache_path(url)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def load_from_cache(url: str) -> str:
    """Load cached HTML for a URL. Raises FileNotFoundError if not cached."""
    path = _cache_path(url)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def fetch_page(url: str) -> str:
    """Fetch the raw HTML for a product page."""
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def extract_initial_data(html: str) -> dict:
    """Pull the window.INITIAL_DATA JSON from the page source.

    Uses brace-counting rather than regex to find the end of the object,
    because the JSON can contain </script> tags inside string values.
    """
    match = INITIAL_DATA_START.search(html)
    if not match:
        raise ValueError("Could not find window.INITIAL_DATA in the page source")

    start = match.end()  # position of the opening {
    if html[start] != "{":
        raise ValueError(f"Expected '{{' at position {start}, got '{html[start]}'")

    # Walk through counting braces, respecting strings
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(html)):
        ch = html[i]
        if escape:
            escape = False
            continue
        if ch == "\\":
            if in_string:
                escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blob = html[start : i + 1]
                blob = re.sub(r"\bundefined\b", "null", blob)
                return json.loads(blob)

    raise ValueError("Could not find closing brace for INITIAL_DATA")


def parse_product(data: dict) -> dict:
    """Parse the raw INITIAL_DATA into a clean product dict."""
    product_data = data["productStore"]["product"]

    # --- Basic info ---
    name = product_data.get("name", "Unknown")
    manufacturer = product_data.get("manufacturer", {}) or {}
    brand = manufacturer.get("name", "Unknown")
    product_id = product_data.get("id", "Unknown")
    uri = product_data.get("uri", "")
    url = f"{BASE_URL}{uri}" if uri else ""

    # --- Pricing (top-level aggregates across all SKUs) ---
    price_info = product_data.get("price", {})
    rrp = price_info.get("fromRrp")
    current_price = price_info.get("fromPrice")
    to_price = price_info.get("toPrice")
    discount_pct = price_info.get("discountPercentage", 0)

    is_discounted = rrp is not None and current_price is not None and rrp > current_price
    savings = round(rrp - current_price, 2) if is_discounted else 0
    # The site sometimes reports discountPercentage as 0 even when discounted — calculate it
    if is_discounted and discount_pct == 0 and rrp:
        discount_pct = round((savings / rrp) * 100)

    # --- Promotion ---
    promo = product_data.get("promotion") or {}
    promo_message = promo.get("badgeMessage", "")

    # --- SKUs (size/colour variants with per-SKU pricing & stock) ---
    skus_raw = product_data.get("skus", [])
    variants = []
    for sku in skus_raw:
        sku_price = sku.get("price", {})
        stock = sku.get("stock", {})
        # Size and colour come from the variations list on each SKU
        size = ""
        colour = ""
        for var in sku.get("variations", []):
            if var.get("type") == "size":
                size = var.get("value", "")
            elif var.get("type") == "colour":
                colour = var.get("value", "")

        variants.append({
            "sku_id": sku.get("skuId", ""),
            "size": size,
            "colour": colour,
            "rrp": sku_price.get("rrp"),
            "price": sku_price.get("price"),
            "in_stock": stock.get("total", 0) > 0,
            "stock_qty": stock.get("total", 0),
        })

    # --- Attributes (specs) ---
    attrs_raw = product_data.get("productAttributes", [])
    specs = {}
    for attr in attrs_raw:
        display_name = attr.get("displayName", attr.get("name", ""))
        display_value = attr.get("displayValue", attr.get("value", ""))
        if display_name and display_value:
            specs[display_name] = display_value

    return {
        "product_id": product_id,
        "brand": brand,
        "name": name,
        "url": url,
        "rrp": rrp,
        "current_price": current_price,
        "to_price": to_price,
        "is_discounted": is_discounted,
        "savings": savings,
        "discount_pct": discount_pct,
        "promotion": promo_message,
        "variants": variants,
        "specs": specs,
    }


def print_product(product: dict) -> None:
    """Pretty-print product info to the console."""
    print("=" * 60)
    print(f"  {product['brand']} — {product['name']}")
    print(f"  Product ID: {product['product_id']}")
    if product.get("url"):
        print(f"  URL: {product['url']}")
    print("=" * 60)

    # Price block
    if product["is_discounted"]:
        print(f"\n  RRP:           £{product['rrp']:,.2f}")
        print(f"  NOW:           £{product['current_price']:,.2f}")
        print(f"  You save:      £{product['savings']:,.2f} ({product['discount_pct']}% off)")
        if product["promotion"]:
            print(f"  Promotion:     {product['promotion']}")
    else:
        print(f"\n  Price:         £{product['current_price']:,.2f}")

    # Variants / stock
    if product["variants"]:
        print(f"\n  {'Size':<8} {'Colour':<20} {'Price':>10} {'Stock':>6}")
        print(f"  {'-'*8} {'-'*20} {'-'*10} {'-'*6}")
        for v in product["variants"]:
            price_str = f"£{v['price']:,.2f}" if v["price"] else "N/A"
            stock_str = str(v["stock_qty"]) if v["in_stock"] else "OOS"
            print(f"  {v['size']:<8} {v['colour']:<20} {price_str:>10} {stock_str:>6}")

    # Specs (abbreviated)
    if product["specs"]:
        print(f"\n  Key Specs ({len(product['specs'])} total):")
        for key, val in list(product["specs"].items())[:10]:
            print(f"    {key}: {val}")
        if len(product["specs"]) > 10:
            print(f"    ... and {len(product['specs']) - 10} more")

    print()


def scrape_product(url: str, *, use_cache: bool = False, save_cache: bool = False) -> dict:
    """Full pipeline: fetch (or load cache) → extract → parse → return product dict."""
    if use_cache:
        print(f"  [cache] Loading from dev_cache/ for {url}")
        html = load_from_cache(url)
    else:
        html = fetch_page(url)
        if save_cache:
            path = save_to_cache(url, html)
            print(f"  [cache] Saved → {path}")

    data = extract_initial_data(html)
    return parse_product(data)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
TEST_URLS = [
    # Regular price
    "https://www.tredz.co.uk/.Marin-Rift-Zone-1-29-Mountain-Bike-2026-Trail-Full-Suspension-MTB_278545.htm?variations=colour:Black/Grey",
    # Discounted price
    "https://www.tredz.co.uk/.Giant-Trance-X-2-Mountain-Bike-2025-Trail-Full-Suspension-MTB_282030.htm",
]

if __name__ == "__main__":
    args = sys.argv[1:]

    mode_save = "--save" in args
    mode_local = "--local" in args
    urls = [a for a in args if not a.startswith("--")] or TEST_URLS

    if mode_save:
        print("Fetching pages and saving to dev_cache/ ...\n")
    elif mode_local:
        print("Loading from dev_cache/ (no network requests) ...\n")

    for url in urls:
        try:
            product = scrape_product(url, use_cache=mode_local, save_cache=mode_save)
            print_product(product)
        except FileNotFoundError:
            print(f"ERROR: No cached file for {url} — run with --save first")
        except Exception as e:
            print(f"ERROR scraping {url}: {e}")

        # Be polite — small delay between live requests
        if not mode_local and url != urls[-1]:
            time.sleep(1)
