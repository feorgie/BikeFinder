import { useState, useMemo, useEffect } from 'react';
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
  base: string;
  specFilters: Record<string, string[]>;
  productSpecs: Record<number, Record<string, string>>;
}

export default function BikeListingIsland({ products, brands, base, specFilters, productSpecs }: Props) {
  const [selectedBrands, setSelectedBrands] = useState<Set<string>>(new Set());
  const [maxPrice, setMaxPrice] = useState<number>(Infinity);
  const [minDiscount, setMinDiscount] = useState<number>(0);
  const [discountedOnly, setDiscountedOnly] = useState(false);
  const [sortBy, setSortBy] = useState<SortKey>('brand');
  const [selectedSpecs, setSelectedSpecs] = useState<Record<string, string>>({});

  const specKeys = useMemo(() => Object.keys(specFilters).sort(), [specFilters]);

  // Read ?spec=Key:Value from URL on mount
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const specParam = params.get('spec');
    if (specParam) {
      const colonIdx = specParam.indexOf(':');
      if (colonIdx > 0) {
        const key = specParam.slice(0, colonIdx);
        const value = specParam.slice(colonIdx + 1);
        if (specFilters[key]?.includes(value)) {
          setSelectedSpecs({ [key]: value });
        }
      }
    }
  }, []);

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
      for (const [key, value] of Object.entries(selectedSpecs)) {
        if (!value) continue;
        const pSpecs = productSpecs[p.product_id];
        if (!pSpecs || pSpecs[key] !== value) return false;
      }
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
  }, [products, selectedBrands, maxPrice, discountedOnly, minDiscount, sortBy, selectedSpecs, productSpecs]);

  function toggleBrand(brand: string) {
    setSelectedBrands((prev) => {
      const next = new Set(prev);
      if (next.has(brand)) next.delete(brand);
      else next.add(brand);
      return next;
    });
  }

  function setSpecFilter(key: string, value: string) {
    setSelectedSpecs((prev) => {
      const next = { ...prev };
      if (value) next[key] = value;
      else delete next[key];
      return next;
    });
  }

  const hasActiveFilters = selectedBrands.size > 0 || maxPrice !== Infinity || discountedOnly || Object.keys(selectedSpecs).length > 0;

  return (
    <div className="flex flex-col lg:flex-row gap-8">
      {/* Filter sidebar */}
      <aside className="lg:w-64 shrink-0">
        <div className="bg-panel border-2 border-ink p-4 space-y-6 sticky top-4">
          <div className="font-heading text-sm uppercase tracking-wider border-b-2 border-ink pb-2 mb-4">Filters</div>

          {/* Sort */}
          <div>
            <label className="block text-xs font-bold uppercase tracking-widest mb-2">Sort by</label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortKey)}
              className="w-full border-2 border-ink bg-cream px-3 py-2 text-sm font-body"
            >
              <option value="brand">Brand (A-Z)</option>
              <option value="price-asc">Price (low to high)</option>
              <option value="price-desc">Price (high to low)</option>
              <option value="discount">Biggest discount</option>
            </select>
          </div>

          {/* Price */}
          <div>
            <label className="block text-xs font-bold uppercase tracking-widest mb-2">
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
              className="w-full accent-hot"
            />
          </div>

          {/* Discount filter */}
          <div>
            <label className="flex items-center gap-2 text-sm font-bold">
              <input
                type="checkbox"
                checked={discountedOnly}
                onChange={(e) => setDiscountedOnly(e.target.checked)}
                className="accent-hot"
              />
              On sale only
            </label>
            {discountedOnly && (
              <div className="mt-2">
                <label className="block text-xs mb-1 uppercase tracking-wider">Min discount: {minDiscount}%</label>
                <input
                  type="range"
                  min={0}
                  max={80}
                  step={5}
                  value={minDiscount}
                  onChange={(e) => setMinDiscount(Number(e.target.value))}
                  className="w-full accent-hot"
                />
              </div>
            )}
          </div>

          {/* Brand filter */}
          <div>
            <div className="text-xs font-bold uppercase tracking-widest mb-2">Brand</div>
            <div className="max-h-48 overflow-y-auto space-y-1">
              {brands.map((brand) => (
                <label key={brand} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedBrands.has(brand)}
                    onChange={() => toggleBrand(brand)}
                    className="accent-hot"
                  />
                  {brand}
                </label>
              ))}
            </div>
          </div>

          {/* Spec filters */}
          {specKeys.map((key) => (
            <div key={key}>
              <label className="block text-xs font-bold uppercase tracking-widest mb-2">{key}</label>
              <select
                value={selectedSpecs[key] || ''}
                onChange={(e) => setSpecFilter(key, e.target.value)}
                className="w-full border-2 border-ink bg-cream px-3 py-2 text-sm font-body"
              >
                <option value="">Any</option>
                {specFilters[key].map((val) => (
                  <option key={val} value={val}>{val}</option>
                ))}
              </select>
            </div>
          ))}

          {hasActiveFilters && (
            <button
              onClick={() => {
                setSelectedBrands(new Set());
                setMaxPrice(Infinity);
                setDiscountedOnly(false);
                setMinDiscount(0);
                setSelectedSpecs({});
              }}
              className="text-sm font-bold text-hot hover:underline uppercase tracking-wider"
            >
              Clear all filters
            </button>
          )}
        </div>
      </aside>

      {/* Results */}
      <div className="flex-1">
        <p className="text-sm text-ink/50 mb-4 font-bold uppercase tracking-wider">{filtered.length} bikes</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map((bike) => (
            <a
              key={bike.product_id}
              href={`${base}/bikes/${bike.slug || makeSlug(bike.brand, bike.name, bike.product_id)}`}
              className="bg-panel border-2 border-ink p-4 block card-hover relative"
            >
              <div className="text-xs font-bold uppercase tracking-widest text-olive mb-1">{bike.brand}</div>
              <h3 className="font-heading text-sm text-ink mb-2 line-clamp-2">{bike.name}</h3>
              <div className="flex items-baseline gap-2">
                <span className="font-heading text-lg text-hot">
                  {formatPrice(bike.current_price)}
                </span>
                {bike.is_discounted && bike.rrp && (
                  <>
                    <span className="text-xs text-ink/40 line-through">
                      {formatPrice(bike.rrp)}
                    </span>
                  </>
                )}
              </div>
              {bike.is_discounted && bike.discount_pct > 0 && (
                <span className="absolute top-2 right-2 bg-hot text-cream font-heading text-xs px-2 py-0.5 rotate-2">
                  -{bike.discount_pct}%
                </span>
              )}
              {bike.promotion && (
                <div className="mt-2 text-xs font-bold text-ink bg-cream border border-ink px-2 py-0.5 inline-block">
                  {bike.promotion}
                </div>
              )}
            </a>
          ))}
        </div>
        {filtered.length === 0 && (
          <p className="text-ink/50 text-center py-12 font-heading text-lg uppercase">No bikes match your filters.</p>
        )}
      </div>
    </div>
  );
}
