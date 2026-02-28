"""
Migrate data from local SQLite (bikes.db) to Supabase Postgres.

Usage:
    python migrate_to_supabase.py

Requires environment variables:
    SUPABASE_URL        — your Supabase project URL
    SUPABASE_SERVICE_KEY — service role key (has write access, unlike anon key)

Install dependency:
    pip install supabase
"""

import os
import re
import sqlite3
import sys

from supabase import create_client

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, "bikes.db")


def make_slug(brand: str, name: str, product_id: int) -> str:
    """Generate a URL-friendly slug from brand + name + product_id."""
    text = f"{brand} {name}".lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    return f"{text}-{product_id}"


def migrate():
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_KEY")

    if not url or not key:
        print("ERROR: Set SUPABASE_URL and SUPABASE_SERVICE_KEY environment variables")
        sys.exit(1)

    sb = create_client(url, key)

    # Connect to local SQLite
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # --- Products ---
    products = conn.execute("SELECT * FROM products").fetchall()
    print(f"Migrating {len(products)} products...")

    product_rows = []
    for p in products:
        product_rows.append({
            "product_id": p["product_id"],
            "brand": p["brand"],
            "name": p["name"],
            "url": p["url"],
            "slug": make_slug(p["brand"], p["name"], p["product_id"]),
            "rrp": p["rrp"],
            "current_price": p["current_price"],
            "to_price": p["to_price"],
            "is_discounted": bool(p["is_discounted"]),
            "savings": p["savings"],
            "discount_pct": p["discount_pct"],
            "promotion": p["promotion"],
            "scraped_at": p["scraped_at"],
        })

    # Upsert in batches of 500
    for i in range(0, len(product_rows), 500):
        batch = product_rows[i : i + 500]
        sb.table("products").upsert(batch, on_conflict="product_id").execute()
    print(f"  {len(product_rows)} products upserted")

    # --- Variants ---
    variants = conn.execute("SELECT * FROM variants").fetchall()
    print(f"Migrating {len(variants)} variants...")

    variant_rows = []
    for v in variants:
        variant_rows.append({
            "sku_id": v["sku_id"],
            "product_id": v["product_id"],
            "size": v["size"],
            "colour": v["colour"],
            "rrp": v["rrp"],
            "price": v["price"],
            "in_stock": bool(v["in_stock"]),
            "stock_qty": v["stock_qty"],
        })

    for i in range(0, len(variant_rows), 500):
        batch = variant_rows[i : i + 500]
        sb.table("variants").upsert(batch, on_conflict="sku_id").execute()
    print(f"  {len(variant_rows)} variants upserted")

    # --- Specs ---
    specs = conn.execute("SELECT * FROM specs").fetchall()
    print(f"Migrating {len(specs)} specs...")

    spec_rows = []
    for s in specs:
        spec_rows.append({
            "product_id": s["product_id"],
            "key": s["key"],
            "value": s["value"],
            "component_hash": s["component_hash"],
        })

    for i in range(0, len(spec_rows), 500):
        batch = spec_rows[i : i + 500]
        sb.table("specs").upsert(batch, on_conflict="product_id,key").execute()
    print(f"  {len(spec_rows)} specs upserted")

    conn.close()
    print("\nMigration complete!")


if __name__ == "__main__":
    migrate()
