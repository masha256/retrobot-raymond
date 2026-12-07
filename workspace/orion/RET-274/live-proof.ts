// RET-274 live proof: the fee buys adapter (patched) against the live Hyperliquid info API, as the planned 14-day
// backfill (no history rows: af_buys_direct is purged) and as a routine 7-day run. Read-only; writes nothing.
import { getAdapter } from '../../src/ingest/adapters/registry.js';

const NAMES: Record<string, string> = { assistance_fund: '0xfefefefefefefefefefefefefefefefefefefefe', system_interest: '0x5000000000000000000000000000000000000000' };
const http = {
  async postJson(url: string, body: unknown) {
    for (let i = 0; i < 6; i++) {
      const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
      if (r.status === 429) { await new Promise((s) => setTimeout(s, 2000 * (i + 1))); continue; }
      if (!r.ok) throw new Error(`${r.status}`);
      return await r.json();
    }
    throw new Error('429');
  },
};
const params = { fund: 'assistance_fund', interest: 'system_interest', pair: '@107', days: 7, history_metric: 'flow_usd.af_buys_direct' };
for (const backfillDays of [14, undefined]) {
  const ctx = {
    asset: { external_ids: { hyperliquid_info: 'https://api.hyperliquid.xyz/info' } },
    nowIso: new Date().toISOString(), http, contract: (n: string) => NAMES[n], observations: async () => [],
    ...(backfillDays !== undefined ? { backfillDays } : {}),
  } as never;
  const v = await getAdapter('hype.fund_fee_buys_daily').run(ctx, params);
  if (v.kind !== 'daily_series') throw new Error(v.kind);
  console.log(`== backfillDays ${backfillDays ?? 'routine'}`);
  for (const p of v.points) console.log(p.day, (p.value / 1e6).toFixed(3), ((p.slice as { reserve_netted: number }).reserve_netted / 1e6).toFixed(3));
  console.log(v.detail);
}
