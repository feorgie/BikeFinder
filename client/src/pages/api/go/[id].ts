import type { APIRoute } from 'astro';
import { createClient } from '@supabase/supabase-js';

export const prerender = false;

const supabase = createClient(
  import.meta.env.PUBLIC_SUPABASE_URL,
  import.meta.env.SUPABASE_SERVICE_KEY || import.meta.env.PUBLIC_SUPABASE_ANON_KEY,
);

export const GET: APIRoute = async ({ params, request, cookies }) => {
  const productId = parseInt(params.id ?? '', 10);
  const url = new URL(request.url);
  const retailer = url.searchParams.get('retailer') ?? 'tredz';

  if (isNaN(productId)) {
    return new Response('Invalid product ID', { status: 400 });
  }

  // Look up the product URL
  const { data: product } = await supabase
    .from('products')
    .select('url')
    .eq('product_id', productId)
    .single();

  if (!product) {
    return new Response('Product not found', { status: 404 });
  }

  // Look up affiliate config
  const { data: retailerConfig } = await supabase
    .from('retailers')
    .select('affiliate_url_template')
    .eq('name', retailer)
    .eq('active', true)
    .single();

  // Build the redirect URL
  let redirectUrl = product.url;
  if (retailerConfig?.affiliate_url_template) {
    redirectUrl = retailerConfig.affiliate_url_template.replace('{{url}}', encodeURIComponent(product.url));
  }

  // Log the click (fire-and-forget)
  const sessionId = cookies.get('bf_session')?.value ?? crypto.randomUUID();
  cookies.set('bf_session', sessionId, { path: '/', maxAge: 60 * 60 * 24 * 30 });

  supabase.from('clicks').insert({
    product_id: productId,
    retailer,
    clicked_at: new Date().toISOString(),
    page_url: request.headers.get('referer'),
    session_id: sessionId,
  });

  return new Response(null, {
    status: 302,
    headers: { Location: redirectUrl },
  });
};
