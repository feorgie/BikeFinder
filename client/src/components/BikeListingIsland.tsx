import { useState, useMemo } from 'react';
import { formatPrice, makeSlug } from '../lib/utils';

interface Product {
  product_id: number;
  brand: string;
  name: string;
  rrp: number | null;
  current_price: number | null;
  is_discounted: boolean;
  savings: number;
  discount_pct: number;
  promotion: string;
  slug: string;
}

type SortKey = 'brand' | 'price-asc' | 'price-desc' | 'discount';

interface Props {
  products: Product[];
  brands: string[];
}

export default function BikeListingIsland({ products, brands }: Props) {
  const [selectedBrands, setSelectedBrands] = useState<Set<string>>(new Set());
  const [maxPrice, setMaxPrice] = useState<number>(Infinity);
  const [minDiscount, setMinDiscount] = useState<number>(0);
  const [discountedOnly, setDiscountedOnly] = useState(false);
  const [sortBy, setSortBy] = useState<SortKey>('brand');

  const priceMax = useMemo(
    () => Math.max(...products.map((p) => p.current_price ?? 0)),
    [products],
  );

  const filtered = useMemo(() => {
    let result = products.filter((p) => {
      if (selectedBrands.size > 0 && !selectedBrands.has(p.brand)) return false;
      if (p.current_price != null && p.current_price > maxPrice) return false;
      if (discountedOnly && !p.is_discounted) return false;
      if (p.discount_pct < minDiscount) return false;
      return true;
    });

    result.sort((a, b) => {
      switch (sortBy) {
        case 'price-asc':
          return (a.current_price ?? 0) - (b.current_price ?? 0);
        case 'price-desc':
          return (b.current_price ?? 0) - (a.current_price ?? 0);
        case 'discount':
          return b.discount_pct - a.discount_pct;
        default:
          return a.brand.localeCompare(b.brand) || a.name.localeCompare(b.name);
      }
    });

    return result;
  }, [products, selectedBrands, maxPrice, discountedOnly, minDiscount, sortBy]);

  function toggleBrand(brand: string) {
    setSelectedBrands((prev) => {
      const next = new Set(prev);
      if (next.has(brand)) next.delete(brand);
      else next.add(brand);
      return next;
    });
  }

  return (
    <div className="flex flex-col lg:flex-row gap-8">
      {/* Filter sidebar */}
      <aside className="lg:w-64 shrink-0">
        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-6 sticky top-4">
          {/* Sort */}
          <div>
            <label className="block text-sm font-semibold mb-2">Sort by</label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortKey)}
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
            >
              <option value="brand">Brand (A-Z)</option>
              <option value="price-asc">Price (low to high)</option>
              <option value="price-desc">Price (high to low)</option>
              <option value="discount">Biggest discount</option>
            </select>
          </div>

          {/* Price */}
          <div>
            <label className="block text-sm font-semibold mb-2">
              Max price: {maxPrice === Infinity ? 'Any' : formatPrice(maxPrice)}
            </label>
            <input
              type="range"
              min={0}
              max={priceMax}
              step={50}
              value={maxPrice === Infinity ? priceMax : maxPrice}
              onChange={(e) => {
                const v = Number(e.target.value);
                setMaxPrice(v >= priceMax ? Infinity : v);
              }}
              className="w-full"
            />
          </div>

          {/* Discount filter */}
          <div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={discountedOnly}
                onChange={(e) => setDiscountedOnly(e.target.checked)}
              />
              On sale only
            </label>
            {discountedOnly && (
              <div className="mt-2">
                <label className="block text-sm mb-1">Min discount: {minDiscount}%</label>
                <input
                  type="range"
                  min={0}
                  max={80}
                  step={5}
                  value={minDiscount}
                  onChange={(e) => setMinDiscount(Number(e.target.value))}
                  className="w-full"
                />
              </div>
            )}
          </div>

          {/* Brand filter */}
          <div>
            <div className="text-sm font-semibold mb-2">Brand</div>
            <div className="max-h-48 overflow-y-auto space-y-1">
              {brands.map((brand) => (
                <label key={brand} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedBrands.has(brand)}
                    onChange={() => toggleBrand(brand)}
                  />
                  {brand}
                </label>
              ))}
            </div>
          </div>

          {(selectedBrands.size > 0 || maxPrice !== Infinity || discountedOnly) && (
            <button
              onClick={() => {
                setSelectedBrands(new Set());
                setMaxPrice(Infinity);
                setDiscountedOnly(false);
                setMinDiscount(0);
              }}
              className="text-sm text-emerald-700 hover:underline"
            >
              Clear all filters
            </button>
          )}
        </div>
      </aside>

      {/* Results */}
      <div className="flex-1">
        <p className="text-sm text-gray-500 mb-4">{filtered.length} bikes</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map((bike) => (
            <a
              key={bike.product_id}
              href={`/bikes/${bike.slug || makeSlug(bike.brand, bike.name, bike.product_id)}`}
              className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow block"
            >
              <div className="text-xs text-gray-500 mb-1">{bike.brand}</div>
              <h3 className="font-semibold text-sm text-gray-900 mb-2 line-clamp-2">{bike.name}</h3>
              <div className="flex items-baseline gap-2">
                <span className="text-base font-bold text-emerald-700">
                  {formatPrice(bike.current_price)}
                </span>
                {bike.is_discounted && bike.rrp && (
                  <>
                    <span className="text-xs text-gray-400 line-through">
                      {formatPrice(bike.rrp)}
                    </span>
                    <span className="text-xs font-semibold text-red-600">
                      -{bike.discount_pct}%
                    </span>
                  </>
                )}
              </div>
              {bike.promotion && (
                <div className="mt-2 text-xs text-amber-700 bg-amber-50 px-2 py-0.5 rounded inline-block">
                  {bike.promotion}
                </div>
              )}
            </a>
          ))}
        </div>
        {filtered.length === 0 && (
          <p className="text-gray-500 text-center py-12">No bikes match your filters.</p>
        )}
      </div>
    </div>
  );
}
