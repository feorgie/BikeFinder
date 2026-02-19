"""
SQLite storage for scraped bike data.

Tables:
    products    — one row per bike (pricing, brand, promo info)
    variants    — one row per SKU (size/colour/stock)
    specs       — one row per attribute (key-value pairs per product)

All writes use INSERT OR REPLACE so re-scraping the same product
updates the row rather than duplicating it.
"""

import hashlib
import re
import sqlite3
import os
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(SCRIPT_DIR, "bikes.db")


def connect(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create tables if they don't exist."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            product_id    INTEGER PRIMARY KEY,
            brand         TEXT NOT NULL,
            name          TEXT NOT NULL,
            url           TEXT NOT NULL,
            rrp           REAL,
            current_price REAL,
            to_price      REAL,
            is_discounted INTEGER NOT NULL DEFAULT 0,
            savings       REAL DEFAULT 0,
            discount_pct  INTEGER DEFAULT 0,
            promotion     TEXT DEFAULT '',
            scraped_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS variants (
            sku_id      INTEGER PRIMARY KEY,
            product_id  INTEGER NOT NULL,
            size        TEXT,
            colour      TEXT,
            rrp         REAL,
            price       REAL,
            in_stock    INTEGER NOT NULL DEFAULT 0,
            stock_qty   INTEGER DEFAULT 0,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        );

        CREATE TABLE IF NOT EXISTS specs (
            product_id      INTEGER NOT NULL,
            key             TEXT NOT NULL,
            value           TEXT,
            component_hash  TEXT NOT NULL,
            PRIMARY KEY (product_id, key),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        );

        CREATE INDEX IF NOT EXISTS idx_specs_component_hash
            ON specs(component_hash);
    """)
    conn.commit()


def compute_component_hash(key: str, value: str) -> str:
    """Return an MD5 hex digest for a normalised key+value pair."""
    def _normalise(s: str) -> str:
        s = s.strip().lower()
        s = re.sub(r"\s+", " ", s)
        s = s.replace(",", "").replace(".", "")
        return s

    normalised = f"{_normalise(key)}:{_normalise(value)}"
    return hashlib.md5(normalised.encode()).hexdigest()


def save_product(conn: sqlite3.Connection, product: dict) -> None:
    """Upsert a product and its variants/specs into the database."""
    now = datetime.now(timezone.utc).isoformat()

    conn.execute("""
        INSERT OR REPLACE INTO products
            (product_id, brand, name, url, rrp, current_price, to_price,
             is_discounted, savings, discount_pct, promotion, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        product["product_id"],
        product["brand"],
        product["name"],
        product["url"],
        product["rrp"],
        product["current_price"],
        product["to_price"],
        int(product["is_discounted"]),
        product["savings"],
        product["discount_pct"],
        product["promotion"],
        now,
    ))

    for v in product.get("variants", []):
        conn.execute("""
            INSERT OR REPLACE INTO variants
                (sku_id, product_id, size, colour, rrp, price, in_stock, stock_qty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            v["sku_id"],
            product["product_id"],
            v["size"],
            v["colour"],
            v["rrp"],
            v["price"],
            int(v["in_stock"]),
            v["stock_qty"],
        ))

    for key, value in product.get("specs", {}).items():
        h = compute_component_hash(key, value or "")
        conn.execute("""
            INSERT OR REPLACE INTO specs (product_id, key, value, component_hash)
            VALUES (?, ?, ?, ?)
        """, (product["product_id"], key, value, h))

    conn.commit()


def get_product_count(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) FROM products").fetchone()
    return row[0]


def get_all_products(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM products ORDER BY brand, name"
    ).fetchall()
