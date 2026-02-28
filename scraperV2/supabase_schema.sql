-- Supabase schema for BikeFinder
-- Run this in the Supabase SQL editor to set up the database.

-- Products table
CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY,
    brand         TEXT NOT NULL,
    name          TEXT NOT NULL,
    url           TEXT NOT NULL,
    slug          TEXT NOT NULL,
    rrp           DOUBLE PRECISION,
    current_price DOUBLE PRECISION,
    to_price      DOUBLE PRECISION,
    is_discounted BOOLEAN NOT NULL DEFAULT FALSE,
    savings       DOUBLE PRECISION DEFAULT 0,
    discount_pct  INTEGER DEFAULT 0,
    promotion     TEXT DEFAULT '',
    scraped_at    TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand);
CREATE INDEX IF NOT EXISTS idx_products_slug ON products(slug);

-- Variants table
CREATE TABLE IF NOT EXISTS variants (
    sku_id      INTEGER PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    size        TEXT,
    colour      TEXT,
    rrp         DOUBLE PRECISION,
    price       DOUBLE PRECISION,
    in_stock    BOOLEAN NOT NULL DEFAULT FALSE,
    stock_qty   INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_variants_product_id ON variants(product_id);

-- Specs table
CREATE TABLE IF NOT EXISTS specs (
    product_id      INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    key             TEXT NOT NULL,
    value           TEXT,
    component_hash  TEXT NOT NULL,
    PRIMARY KEY (product_id, key)
);

CREATE INDEX IF NOT EXISTS idx_specs_component_hash ON specs(component_hash);

-- Retailers table (affiliate config)
CREATE TABLE IF NOT EXISTS retailers (
    id                      SERIAL PRIMARY KEY,
    name                    TEXT NOT NULL UNIQUE,
    affiliate_url_template  TEXT NOT NULL,
    active                  BOOLEAN NOT NULL DEFAULT TRUE
);

-- Seed with Tredz (update the template with your actual affiliate params)
INSERT INTO retailers (name, affiliate_url_template, active)
VALUES ('tredz', '{{url}}', TRUE)
ON CONFLICT (name) DO NOTHING;

-- Clicks table (affiliate click log)
CREATE TABLE IF NOT EXISTS clicks (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    retailer    TEXT NOT NULL,
    clicked_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    page_url    TEXT,
    session_id  TEXT
);

CREATE INDEX IF NOT EXISTS idx_clicks_product_id ON clicks(product_id);
CREATE INDEX IF NOT EXISTS idx_clicks_clicked_at ON clicks(clicked_at);

-- Enable Row Level Security
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE variants ENABLE ROW LEVEL SECURITY;
ALTER TABLE specs ENABLE ROW LEVEL SECURITY;
ALTER TABLE retailers ENABLE ROW LEVEL SECURITY;
ALTER TABLE clicks ENABLE ROW LEVEL SECURITY;

-- Public read access for products, variants, specs, retailers
CREATE POLICY "Public read products" ON products FOR SELECT USING (TRUE);
CREATE POLICY "Public read variants" ON variants FOR SELECT USING (TRUE);
CREATE POLICY "Public read specs" ON specs FOR SELECT USING (TRUE);
CREATE POLICY "Public read retailers" ON retailers FOR SELECT USING (TRUE);

-- Allow anon inserts to clicks (for affiliate tracking)
CREATE POLICY "Anon insert clicks" ON clicks FOR INSERT WITH CHECK (TRUE);
