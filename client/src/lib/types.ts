export interface Product {
  product_id: number;
  brand: string;
  name: string;
  url: string;
  slug: string;
  rrp: number | null;
  current_price: number | null;
  to_price: number | null;
  is_discounted: boolean;
  savings: number;
  discount_pct: number;
  promotion: string;
  scraped_at: string;
}

export interface Variant {
  sku_id: number;
  product_id: number;
  size: string | null;
  colour: string | null;
  rrp: number | null;
  price: number | null;
  in_stock: boolean;
  stock_qty: number;
}

export interface Spec {
  product_id: number;
  key: string;
  value: string | null;
  component_hash: string;
}

export interface Retailer {
  id: number;
  name: string;
  affiliate_url_template: string;
  active: boolean;
}

export interface Click {
  id: number;
  product_id: number;
  retailer: string;
  clicked_at: string;
  page_url: string | null;
  session_id: string | null;
}
