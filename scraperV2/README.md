# scraperV2 — Tredz Price Scraper

Scrapes product pricing, stock, and spec data from [tredz.co.uk](https://www.tredz.co.uk/) product pages.

Part of the BikeFinder project — this handles data collection for the price comparison side.

## How it works

Tredz embeds all product data in a `window.INITIAL_DATA` JavaScript object in the page source. The scraper:

1. Fetches the raw HTML (or loads it from cache)
2. Extracts the `INITIAL_DATA` JSON blob using brace-counting (not regex — the blob contains `</script>` tags inside string values which break regex matching)
3. Sanitises JS-isms (`undefined` → `null`) so it's valid JSON
4. Parses out pricing, variants, stock levels, and specs into a clean structure

## Setup

```bash
cd scraperV2
python3 -m venv venv
source venv/bin/activate
pip install requests
```

## Usage

```bash
# Fetch two test URLs and cache the HTML locally (for offline development)
python3 tredz_scraper.py --save

# Parse from cached HTML — no network requests
python3 tredz_scraper.py --local

# Live fetch (no caching)
python3 tredz_scraper.py

# Live fetch specific URLs
python3 tredz_scraper.py "https://www.tredz.co.uk/.Some-Bike_12345.htm"

# Combine: live fetch specific URLs and cache them
python3 tredz_scraper.py --save "https://www.tredz.co.uk/.Some-Bike_12345.htm"
```

## What it extracts

| Field | Description |
|---|---|
| `product_id` | Tredz internal product ID |
| `brand` | Manufacturer name (e.g. "Giant", "Marin") |
| `name` | Product name |
| `rrp` | Recommended retail price |
| `current_price` | Current selling price (lowest across variants) |
| `to_price` | Highest current price across variants |
| `is_discounted` | `true` if current price < RRP |
| `savings` | RRP - current price |
| `discount_pct` | Percentage discount |
| `promotion` | Promotional badge text (e.g. "End Of Season Bike Offers") |
| `variants[]` | Per-SKU breakdown: size, colour, price, stock quantity |
| `specs{}` | All product attributes (frame, fork, groupset, wheels, etc.) |

## Example output

See `dev_reference/` for full JSON examples:

- `regular_price_example.json` — Marin Rift Zone 1 (no discount)
- `discounted_price_example.json` — Giant Trance X 2 (53% off, with promotion badge)

## Caching for development

Run `--save` once to cache raw HTML to `dev_cache/`, then use `--local` for all subsequent dev work. This avoids hammering the Tredz server during development.

Both `dev_cache/` and `venv/` are gitignored. The `dev_reference/` examples are committed so they're available as a quick reference.

## Known quirks

- **`discountPercentage` from the site is unreliable** — it reports `0` even for heavily discounted products. The scraper calculates the real percentage when this happens.
- **`undefined` in the JSON** — the `INITIAL_DATA` blob is JavaScript, not strict JSON. Contains ~40 `undefined` values that get replaced with `null` before parsing.
- **Embedded `</script>` tags** — the JSON blob contains HTML content (cookie consent text) with literal `</script>` tags inside strings. A naive regex approach breaks on this; we use brace-counting instead.
