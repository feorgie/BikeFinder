/**
 * Data access layer — reads from local SQLite in dev, Supabase in production.
 *
 * Uses better-sqlite3 when no Supabase credentials are configured.
 * All functions return plain objects matching the Supabase row shapes.
 */

import { createRequire } from 'module';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';
import type { Product, Variant, Spec } from './types';
import { makeSlug } from './utils';

const supabaseUrl = import.meta.env.PUBLIC_SUPABASE_URL;
const supabaseKey = import.meta.env.PUBLIC_SUPABASE_ANON_KEY;
const useSupabase = Boolean(supabaseUrl && supabaseKey);

// ---------------------------------------------------------------------------
// Supabase path
// ---------------------------------------------------------------------------
async function getSupabase() {
  const { createClient } = await import('@supabase/supabase-js');
  return createClient(supabaseUrl, supabaseKey);
}

// ---------------------------------------------------------------------------
// SQLite path (dev only)
// ---------------------------------------------------------------------------
const require = createRequire(import.meta.url);

function getSqlite() {
  const Database = require('better-sqlite3');
  const __dirname = dirname(fileURLToPath(import.meta.url));
  const dbPath = resolve(__dirname, '../../..', 'scraperV2/bikes.db');
  return new Database(dbPath, { readonly: true });
}

/** Add slug field to a product row from SQLite */
function addSlug(row: any): Product {
  return {
    ...row,
    is_discounted: Boolean(row.is_discounted),
    slug: makeSlug(row.brand, row.name, row.product_id),
  };
}

/** Convert SQLite integer booleans to JS booleans for variants */
function fixVariant(row: any): Variant {
  return { ...row, in_stock: Boolean(row.in_stock) };
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

export async function getAllProducts(): Promise<Product[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('products').select('*').order('brand');
    return (data ?? []) as Product[];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT * FROM products ORDER BY brand, name').all();
  db.close();
  return rows.map(addSlug);
}

export async function getProductsByIds(ids: number[]): Promise<Product[]> {
  if (ids.length === 0) return [];
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('products').select('*').in('product_id', ids).order('current_price');
    return (data ?? []) as Product[];
  }
  const db = getSqlite();
  const placeholders = ids.map(() => '?').join(',');
  const rows = db.prepare(`SELECT * FROM products WHERE product_id IN (${placeholders}) ORDER BY current_price`).all(...ids);
  db.close();
  return rows.map(addSlug);
}

export async function getProduct(productId: number): Promise<Product | null> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('products').select('*').eq('product_id', productId).single();
    return (data as Product) ?? null;
  }
  const db = getSqlite();
  const row = db.prepare('SELECT * FROM products WHERE product_id = ?').get(productId);
  db.close();
  return row ? addSlug(row) : null;
}

export async function getTopDeals(limit = 6): Promise<Product[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('products').select('*').eq('is_discounted', true)
      .order('discount_pct', { ascending: false }).limit(limit);
    return (data ?? []) as Product[];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT * FROM products WHERE is_discounted = 1 ORDER BY discount_pct DESC LIMIT ?').all(limit);
  db.close();
  return rows.map(addSlug);
}

export async function getBrandCounts(): Promise<Map<string, number>> {
  const products = await getAllProducts();
  const counts = new Map<string, number>();
  for (const p of products) {
    counts.set(p.brand, (counts.get(p.brand) ?? 0) + 1);
  }
  return counts;
}

export async function getVariants(productId: number): Promise<Variant[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('variants').select('*').eq('product_id', productId).order('size');
    return (data ?? []) as Variant[];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT * FROM variants WHERE product_id = ? ORDER BY size').all(productId);
  db.close();
  return rows.map(fixVariant);
}

export async function getSpecs(productId: number): Promise<Spec[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('specs').select('*').eq('product_id', productId).order('key');
    return (data ?? []) as Spec[];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT * FROM specs WHERE product_id = ? ORDER BY key').all(productId);
  db.close();
  return rows as Spec[];
}

export async function getAllSpecs(): Promise<Spec[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('specs').select('component_hash, key, value');
    return (data ?? []) as Spec[];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT component_hash, key, value FROM specs').all();
  db.close();
  return rows as Spec[];
}

export async function getProductIdsByComponentHash(hash: string): Promise<number[]> {
  if (useSupabase) {
    const sb = await getSupabase();
    const { data } = await sb.from('specs').select('product_id').eq('component_hash', hash);
    return [...new Set((data ?? []).map((r: any) => r.product_id))];
  }
  const db = getSqlite();
  const rows = db.prepare('SELECT DISTINCT product_id FROM specs WHERE component_hash = ?').all(hash);
  db.close();
  return rows.map((r: any) => r.product_id);
}
