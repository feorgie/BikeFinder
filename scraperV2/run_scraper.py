"""
Orchestrator — discovers all MTB products then scrapes full details into SQLite.

Usage:
    python run_scraper.py                # live: crawl listings + scrape products + save to DB
    python run_scraper.py --save         # live: same as above but also cache all HTML
    python run_scraper.py --local        # offline: parse from dev_cache/ only
    python run_scraper.py --list-only    # just discover product URLs (no product page scraping)

The two-phase approach:
    1. Crawl listing pages (/mountain-bikes?p=N) to discover all product URLs
    2. Scrape each product page for full pricing, variants, specs
    3. Save everything to bikes.db (SQLite)
"""

import sys
import time

from db import connect, init_db, save_product, get_product_count
from listing_crawler import discover_all_products
from tredz_scraper import scrape_product, print_product


def run(*, use_cache: bool = False, save_cache: bool = False,
        list_only: bool = False, brands: list[str] | None = None,
        delay: float = 1.5):
    """Main scraping pipeline."""

    # --- Phase 1: Discover products from listing pages ---
    print("=" * 60)
    print("  Phase 1: Discovering products from listing pages")
    print("=" * 60)

    products = discover_all_products(
        use_cache=use_cache, save_cache=save_cache, delay=delay,
    )
    print(f"\n  Discovered {len(products)} product URLs")

    if brands:
        lower_brands = [b.lower() for b in brands]
        products = [p for p in products if any(
            p["name"].lower().startswith(b) for b in lower_brands
        )]
        print(f"  Filtered to {len(products)} products for brands: {', '.join(brands)}")

    print()

    if list_only:
        for p in products:
            print(f"  {p['name']}")
            print(f"    {p['url']}")
            print(f"    RRP: £{p['rrp']:,.2f}  Price: £{p['price']:,.2f}")
            print()
        return

    # --- Phase 2: Scrape each product page for full details ---
    print("=" * 60)
    print("  Phase 2: Scraping full product details")
    print("=" * 60)

    conn = connect()
    init_db(conn)

    success = 0
    errors = 0

    for i, listing in enumerate(products, 1):
        url = listing["url"]
        name = listing["name"]
        print(f"\n  [{i}/{len(products)}] {name}")

        try:
            product = scrape_product(url, use_cache=use_cache, save_cache=save_cache)
            save_product(conn, product)
            success += 1
            print(f"    £{product['current_price']:,.2f}"
                  + (f" (was £{product['rrp']:,.2f})" if product["is_discounted"] else "")
                  + f" — {len(product['variants'])} variants, {len(product['specs'])} specs")
        except FileNotFoundError:
            print(f"    SKIP: no cache file (run with --save first)")
            errors += 1
        except Exception as e:
            print(f"    ERROR: {e}")
            errors += 1

        # Rate limit live requests
        if not use_cache and i < len(products):
            time.sleep(delay)

    conn.close()

    # --- Summary ---
    print("\n" + "=" * 60)
    print(f"  Done: {success} saved, {errors} errors")
    print(f"  Database: bikes.db ({get_product_count(connect())} products)")
    print("=" * 60)


if __name__ == "__main__":
    args = sys.argv[1:]

    # Parse --brands Giant,Marin
    brands = None
    for arg in args:
        if arg.startswith("--brands="):
            brands = [b.strip() for b in arg.split("=", 1)[1].split(",")]

    run(
        use_cache="--local" in args,
        save_cache="--save" in args,
        list_only="--list-only" in args,
        brands=brands,
    )
