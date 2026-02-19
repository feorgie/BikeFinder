"""
Crawls Tredz category listing pages to discover all product URLs.

The listing pages use pagination via ?p=N and embed product card data
in hubStore.productPages within window.INITIAL_DATA.

The productPages array is sparse — for page N, the data sits at index N-1
with other slots as None.
"""

import math
import os
import time

from tredz_scraper import (
    BASE_URL,
    CACHE_DIR,
    extract_initial_data,
    fetch_page,
    save_to_cache,
)

LISTING_URL = f"{BASE_URL}/mountain-bikes"


def _listing_cache_path(page_num: int) -> str:
    return os.path.join(CACHE_DIR, f"mtb_listing_page{page_num}.html")


def fetch_listing_page(page_num: int, *, save_cache: bool = False) -> str:
    """Fetch a listing page (live)."""
    url = LISTING_URL if page_num == 1 else f"{LISTING_URL}?p={page_num}"
    html = fetch_page(url)
    if save_cache:
        path = _listing_cache_path(page_num)
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"  [cache] Saved listing page {page_num} → {path}")
    return html


def load_listing_page(page_num: int) -> str:
    """Load a listing page from cache."""
    path = _listing_cache_path(page_num)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def parse_listing_page(html: str) -> dict:
    """Extract product cards and pagination info from a listing page.

    Returns:
        {
            "total_products": int,
            "page_index": int,
            "products": [{"external_id": int, "name": str, "uri": str,
                          "rrp": float, "price": float, "brand": str}, ...]
        }
    """
    data = extract_initial_data(html)
    hub = data["hubStore"]

    total = hub.get("totalProducts", 0)
    page_index = hub.get("pageIndex", 1)

    # productPages is sparse: page N data at index N-1
    product_pages = hub.get("productPages", [])
    items = []
    for page in product_pages:
        if page is not None and isinstance(page, dict):
            items = page.get("items", [])
            break

    products = []
    for item in items:
        card = item.get("card", {})
        products.append({
            "external_id": card.get("externalId"),
            "name": card.get("name", ""),
            "uri": card.get("uri", ""),
            "url": f"{BASE_URL}{card.get('uri', '')}",
            "rrp": card.get("rrp"),
            "price": card.get("price"),
        })

    return {
        "total_products": total,
        "page_index": page_index,
        "products": products,
    }


def discover_all_products(*, use_cache: bool = False, save_cache: bool = False,
                          delay: float = 1.0) -> list[dict]:
    """Crawl all listing pages and return a flat list of product summaries.

    Args:
        use_cache:  Read from dev_cache/ instead of making network requests.
        save_cache: Save fetched HTML to dev_cache/.
        delay:      Seconds to wait between live requests.
    """
    # First page to get total count
    if use_cache:
        html = load_listing_page(1)
    else:
        html = fetch_listing_page(1, save_cache=save_cache)

    result = parse_listing_page(html)
    all_products = result["products"]
    total = result["total_products"]
    per_page = len(result["products"])

    if per_page == 0:
        return all_products

    total_pages = math.ceil(total / per_page)
    print(f"  Found {total} products across {total_pages} pages ({per_page}/page)")

    for page_num in range(2, total_pages + 1):
        if not use_cache:
            time.sleep(delay)

        try:
            if use_cache:
                html = load_listing_page(page_num)
            else:
                html = fetch_listing_page(page_num, save_cache=save_cache)

            result = parse_listing_page(html)
            all_products.extend(result["products"])
            print(f"  Page {page_num}/{total_pages}: +{len(result['products'])} products "
                  f"({len(all_products)} total)")
        except FileNotFoundError:
            print(f"  Page {page_num}: no cache file (run with --save first)")
            break
        except Exception as e:
            print(f"  Page {page_num}: ERROR — {e}")

    return all_products
