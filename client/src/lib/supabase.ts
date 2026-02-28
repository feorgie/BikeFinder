import { createClient, type SupabaseClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.PUBLIC_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.PUBLIC_SUPABASE_ANON_KEY;

function createSupabaseClient(): SupabaseClient {
  if (!supabaseUrl || !supabaseAnonKey) {
    console.warn(
      'Supabase credentials missing — queries will return empty data. ' +
      'Set PUBLIC_SUPABASE_URL and PUBLIC_SUPABASE_ANON_KEY in .env',
    );
    // Chainable stub: every method returns itself, awaiting resolves to { data: [] }
    const emptyResult = { data: [], error: null, count: null, status: 200, statusText: 'OK' };
    const stub: any = new Proxy({}, {
      get(_target, prop) {
        if (prop === 'then') {
          // Make it thenable — resolves to empty result when awaited
          return (resolve: (v: any) => void) => resolve(emptyResult);
        }
        // Any method call (.from, .select, .eq, .order, .single, etc.) returns the stub
        return (..._args: any[]) => stub;
      },
    });
    return stub;
  }
  return createClient(supabaseUrl, supabaseAnonKey);
}

export const supabase = createSupabaseClient();
