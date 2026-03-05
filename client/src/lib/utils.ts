/** Base path for internal links (strips trailing slash) */
export const base = import.meta.env.BASE_URL.replace(/\/$/, '');

/** Format a price in GBP */
export function formatPrice(price: number | null | undefined): string {
  if (price == null) return 'N/A';
  return `\u00a3${price.toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/** Generate a URL-friendly slug from brand + name + product_id */
export function makeSlug(brand: string, name: string, productId: number): string {
  const text = `${brand} ${name}`
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');
  return `${text}-${productId}`;
}

/** Extract product_id from a slug (last segment after final hyphen) */
export function productIdFromSlug(slug: string): number {
  const parts = slug.split('-');
  return parseInt(parts[parts.length - 1], 10);
}
