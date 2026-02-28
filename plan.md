# BikeFinder Website — Implementation Plan

## Context

We have a SQLite database of mountain bikes scraped from Tredz (products, variants, specs tables) and want to build a public-facing website for price comparison and component comparison, monetised via affiliate links. Must be SEO-friendly, free-tier only for MVP.

## Decisions

- **Frontend**: Astro + React islands (static HTML by default, React components for interactive parts like filters/comparison)
- **Database**: Supabase (PostgreSQL with auto-generated REST API, free tier)
- **Hosting**: Vercel/Netlify/Cloudflare Pages (free tier)
- **Affiliate tracking**: Server-side redirect endpoint with click logging

---

## Architecture Overview

```
Scraper (Python)          Supabase (Postgres)          Astro Site (client/)
─────────────────    →    ───────────────────    ←    ──────────────
tredz_scraper.py          products table               Static pages (SSG)
listing_crawler.py        variants table               React islands for
run_scraper.py            specs table                    filters/comparison
                          clicks table (new)            /api/go/[id] redirect
                          retailers table (new)
```

---

## Database (Supabase)

### Migration from SQLite

`scraperV2/migrate_to_supabase.py` reads all data from local `bikes.db` and pushes to Supabase Postgres via `supabase-py`. Can be re-run after each scrape.

### Schema

**Existing tables** (ported from SQLite):
- `products` — one row per bike (product_id PK, brand, name, url, prices, discount info, scraped_at)
- `variants` — one row per SKU (sku_id PK, product_id FK, size, colour, price, stock)
- `specs` — one row per attribute (product_id + key composite PK, value, component_hash)

**New tables**:
- `retailers` — affiliate config per retailer (id, name, affiliate_url_template, active)
- `clicks` — affiliate click log (id, product_id, retailer, clicked_at, page_url, session_id)

---

## Site Structure (Astro, in `client/`)

### Pages

| Route | Type | Description |
|---|---|---|
| `/` | Static | Landing page, featured deals, search |
| `/bikes` | Static + React island | Filterable bike listing |
| `/bikes/[slug]` | Static (SSG) | Product detail: specs, variants, price, affiliate link |
| `/compare` | React island | Side-by-side spec comparison (2-3 bikes) |
| `/components/[hash]` | Static (SSG) | "Bikes with this component" — uses component_hash |
| `/api/go/[id]` | Server endpoint | Affiliate redirect + click logging |

### Interactive parts (React islands)

- Filter sidebar on `/bikes`: brand, price range, discount %, in-stock toggle
- Comparison tool: add/remove bikes, side-by-side spec diff
- Sort controls: price, discount, brand

### Static parts (Astro/HTML)

- Product cards, spec tables, price displays, navigation
- SEO metadata, structured data (JSON-LD for Product schema)

---

## Affiliate Link Tracking

### Flow
```
User clicks "Buy on Tredz"
  → GET /api/go/[productId]?retailer=tredz
  → Server logs click to clicks table
  → 302 redirect to retailer URL with affiliate params
```

---

## Implementation Steps

1. ✅ Create `plan.md` in project root
2. Set up Astro project in `client/` with React + Tailwind CSS
3. Set up Supabase project — create tables, generate API keys
4. Write migration script (`migrate_to_supabase.py`) to sync SQLite → Supabase
5. Build core pages — landing, bike listing, product detail
6. Add React islands — filters, sorting, comparison tool
7. Implement affiliate redirect — `/api/go/[id]` endpoint + clicks table
8. SEO — structured data, sitemap, meta tags
9. Deploy to Vercel/Netlify
