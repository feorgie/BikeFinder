# scraperV2 — Tredz Price Scraper

Scrapes product pricing, stock, and spec data from [tredz.co.uk](https://www.tredz.co.uk/) product pages.

Part of the BikeFinder project — this handles data collection for the price comparison side.

## How it works

Tredz embeds all product data in a `window.INITIAL_DATA` JavaScript object in the page source. The scraper:

1. Fetches the raw HTML (or loads it from cache)
2. Extracts the `INITIAL_DATA` JSON blob using brace-counting (not regex — the blob contains `</script>` tags inside string values which break regex matching)
3. Sanitises JS-isms (`undefined` → `null`) so it's valid JSON
4. Parses out pricing, variants, stock levels, and specs into a clean structure

## Files

| File | Purpose |
|---|---|
| `tredz_scraper.py` | Core scraper — fetches a single product page, extracts pricing/specs/variants |
| `listing_crawler.py` | Crawls category listing pages (`/mountain-bikes?p=N`) to discover all product URLs |
| `run_scraper.py` | Orchestrator — discovers products, scrapes each one, saves to SQLite |
| `db.py` | SQLite storage — schema, upsert, and query functions |

## Setup

```bash
cd scraperV2
python3 -m venv venv
source venv/bin/activate
pip install requests
```

## Usage

### Full pipeline (all mountain bikes)

```bash
# Live: crawl all listing pages, scrape every product, save to bikes.db
python3 run_scraper.py

# Live + cache: same as above, but save all HTML to dev_cache/ for offline re-runs
python3 run_scraper.py --save

# Offline: parse from cached HTML only (no network requests)
python3 run_scraper.py --local

# Discovery only: just list product URLs without scraping details
python3 run_scraper.py --list-only
```

### Single product

```bash
# Fetch two test URLs and cache the HTML locally
python3 tredz_scraper.py --save

# Parse from cached HTML
python3 tredz_scraper.py --local

# Live fetch specific URLs
python3 tredz_scraper.py "https://www.tredz.co.uk/.Some-Bike_12345.htm"
```

## Database schema (bikes.db)

**products** — one row per bike

| Column | Type | Description |
|---|---|---|
| `product_id` | INTEGER PK | Tredz internal ID |
| `brand` | TEXT | Manufacturer (e.g. "Giant") |
| `name` | TEXT | Product name |
| `url` | TEXT | Full product page URL |
| `rrp` | REAL | Recommended retail price |
| `current_price` | REAL | Current selling price |
| `is_discounted` | INTEGER | 1 if on sale |
| `discount_pct` | INTEGER | Percentage off |
| `promotion` | TEXT | Promo badge text |
| `scraped_at` | TEXT | ISO timestamp |

**variants** — one row per SKU (size/colour combination)

| Column | Type | Description |
|---|---|---|
| `sku_id` | INTEGER PK | SKU identifier |
| `product_id` | INTEGER FK | Links to products |
| `size` | TEXT | e.g. "M", "L", "XL" |
| `colour` | TEXT | e.g. "Black/Grey" |
| `price` | REAL | Price for this variant |
| `in_stock` | INTEGER | 1 if available |
| `stock_qty` | INTEGER | Units in stock |

**specs** — one row per attribute

| Column | Type | Description |
|---|---|---|
| `product_id` | INTEGER FK | Links to products |
| `key` | TEXT | Attribute name (e.g. "Fork") |
| `value` | TEXT | Attribute value |

## Caching for development

Run `--save` once to cache raw HTML to `dev_cache/`, then use `--local` for all subsequent dev work. This avoids hammering the Tredz server during development.

`dev_cache/`, `venv/`, and `*.db` are gitignored. The `dev_reference/` examples are committed for quick reference.

## Example output

See `dev_reference/` for full JSON examples:

- `regular_price_example.json` — Marin Rift Zone 1 (no discount)
- `discounted_price_example.json` — Giant Trance X 2 (53% off, with promotion badge)
- `listing_page_example.json` — sample listing page card data

## Known quirks

- **`discountPercentage` from the site is unreliable** — it reports `0` even for heavily discounted products. The scraper calculates the real percentage when this happens.
- **`undefined` in the JSON** — the `INITIAL_DATA` blob is JavaScript, not strict JSON. Contains ~40 `undefined` values that get replaced with `null` before parsing.
- **Embedded `</script>` tags** — the JSON blob contains HTML content (cookie consent text) with literal `</script>` tags inside strings. A naive regex approach breaks on this; we use brace-counting instead.
- **Listing page pagination** — the `productPages` array is sparse: page N's data sits at index N-1, with other slots as `None`.
