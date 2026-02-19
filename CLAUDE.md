# BikeFinder

## Working preferences

- **Minimise token usage.** Don't re-read files already documented here. Keep responses concise. Avoid exploratory reads when the answer is in this file.

Bike price comparison tool. Scrapes product data from Tredz (UK retailer) and stores it in SQLite.

## Project structure

- `scraperV2/` — active scraper (V1 in `scraper/` is legacy, ignore it)
  - `tredz_scraper.py` — single product scraper, extracts data from `window.INITIAL_DATA` JS blob
  - `listing_crawler.py` — crawls category listing pages to discover product URLs
  - `run_scraper.py` — orchestrator: discover → scrape → save
  - `db.py` — SQLite schema, helpers, and upsert logic

## Database (scraperV2/bikes.db)

Three tables: `products`, `variants`, `specs`. See `scraperV2/README.md` for full schema.

Key detail: `specs` table has a `component_hash` column (MD5 of normalised key+value). This enables cheap "same part" grouping across bikes without full normalisation.

## Architecture decisions

- **component_hash**: Added to `specs` for cross-bike component matching. Normalisation: strip, lowercase, collapse whitespace, remove commas/periods, then MD5. Hash is for grouping, not uniqueness — PK remains `(product_id, key)`.
- **Future direction**: Components will eventually be fully structured (type/brand/model/variation). The hash groupings will help identify and migrate raw scraped strings into structured records.
- **No migrations**: Schema changes are done by deleting `bikes.db` and recreating. Fine for now since the DB is just a scrape cache.

## Populating the database (full scrape)

To fetch all products and populate `bikes.db`:

```bash
cd scraperV2
source venv/bin/activate   # deps: requests (bs4 not needed)

# Delete stale DB if schema changed (no migrations, just recreate)
rm -f bikes.db

# Full live scrape: crawl listing pages → scrape each product → save to SQLite
python3 run_scraper.py

# Or with caching (saves HTML to dev_cache/ for offline re-runs)
python3 run_scraper.py --save
```

How it works internally:
1. `listing_crawler.discover_all_products()` crawls paginated listing pages at `/mountain-bikes?p=N`, extracts product URLs from `hubStore.productPages` in `window.INITIAL_DATA`
2. `run_scraper.run()` loops over discovered URLs, calls `tredz_scraper.scrape_product()` for each, then `db.save_product()` to upsert into SQLite
3. Rate limiting: 1.5s delay between product pages, 1.0s between listing pages
4. `component_hash` is computed automatically in `db.save_product()` — no scraper changes needed

Offline re-run (after `--save`): `python3 run_scraper.py --local`

## Dev workflow

```bash
cd scraperV2
source venv/bin/activate
# Single product test (two hardcoded test URLs)
python3 tredz_scraper.py --local
# Full pipeline offline
python3 run_scraper.py --local
```

## Conventions

- Keep `db.py` as the single place for all DB logic (schema, hashing, queries)
- Scraper files should not need to know about DB internals like component_hash
- Scraper extracts data from `window.INITIAL_DATA` JS blob embedded in page source (not HTML scraping)
- Brace-counting parser used instead of regex because the blob contains `</script>` inside strings
