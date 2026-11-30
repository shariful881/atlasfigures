// Monthly Google Search Console report (owner's request, 30 Nov 2026).
// Reads the Search Console API for sc-domain:atlasfigures.com with a short-lived token from
// .github/workflows/gsc-report.yml (GitHub OIDC -> Workload Identity -> gsc-reader service account,
// Restricted user in Search Console; no key file anywhere). Writes Markdown to stdout.
//   GSC_TOKEN=<access token> node scripts/tools/gsc-report.mjs [YYYY-MM]
// Without a month it reports the previous calendar month. Read-only: changes nothing in Search Console.

const SITE = 'sc-domain:atlasfigures.com';
const token = process.env.GSC_TOKEN;
if (!token) { console.error('GSC_TOKEN is not set'); process.exit(1); }

const arg = process.argv[2];
const now = new Date();
const [y, m] = arg ? arg.split('-').map(Number) : [now.getUTCMonth() === 0 ? now.getUTCFullYear() - 1 : now.getUTCFullYear(), now.getUTCMonth() === 0 ? 12 : now.getUTCMonth()];
const pad = (n) => String(n).padStart(2, '0');
const start = `${y}-${pad(m)}-01`;
const end = `${y}-${pad(m)}-${pad(new Date(Date.UTC(y, m, 0)).getUTCDate())}`;
const prevY = m === 1 ? y - 1 : y, prevM = m === 1 ? 12 : m - 1;
const prevStart = `${prevY}-${pad(prevM)}-01`;
const prevEnd = `${prevY}-${pad(prevM)}-${pad(new Date(Date.UTC(prevY, prevM, 0)).getUTCDate())}`;

const api = 'https://searchconsole.googleapis.com/webmasters/v3/sites/' + encodeURIComponent(SITE);
const call = async (url, body) => {
  const r = await fetch(url, {
    method: body ? 'POST' : 'GET',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
};
const query = (startDate, endDate, dimensions = [], rowLimit = 25) =>
  call(`${api}/searchAnalytics/query`, { startDate, endDate, dimensions, rowLimit, dataState: 'final' }).then((d) => d.rows || []);

const int = (n) => Math.round(n).toLocaleString('en-US');
const pct = (n) => `${(n * 100).toFixed(1)}%`;
const pos = (n) => n.toFixed(1);
const change = (a, b) => (b ? `${a >= b ? '+' : ''}${(((a - b) / b) * 100).toFixed(1)}%` : 'n/a');
const table = (rows, label) => rows.length
  ? [`| ${label} | Clicks | Impressions | CTR | Position |`, '|---|---:|---:|---:|---:|',
     ...rows.map((r) => `| ${String(r.keys[0]).replace(/\|/g, '\\|')} | ${int(r.clicks)} | ${int(r.impressions)} | ${pct(r.ctr)} | ${pos(r.position)} |`)].join('\n')
  : '_No data for this month._';

const [[tot], [prev], queries, pages, countries, devices, sitemaps] = await Promise.all([
  query(start, end).then((r) => (r.length ? r : [{ clicks: 0, impressions: 0, ctr: 0, position: 0 }])),
  query(prevStart, prevEnd).then((r) => (r.length ? r : [{ clicks: 0, impressions: 0, ctr: 0, position: 0 }])),
  query(start, end, ['query']),
  query(start, end, ['page']),
  query(start, end, ['country'], 10),
  query(start, end, ['device'], 5),
  call(`${api}/sitemaps`).then((d) => d.sitemap || []).catch(() => []),
]);

const out = [
  `# Search Console report: ${start} to ${end}`,
  '',
  `Property \`${SITE}\`. Final data only (Google needs about 2–3 days after the month ends).`,
  '',
  '## Totals',
  '',
  '| | This month | Previous month | Change |',
  '|---|---:|---:|---:|',
  `| Clicks | ${int(tot.clicks)} | ${int(prev.clicks)} | ${change(tot.clicks, prev.clicks)} |`,
  `| Impressions | ${int(tot.impressions)} | ${int(prev.impressions)} | ${change(tot.impressions, prev.impressions)} |`,
  `| CTR | ${pct(tot.ctr)} | ${pct(prev.ctr)} | |`,
  `| Average position | ${tot.position ? pos(tot.position) : '–'} | ${prev.position ? pos(prev.position) : '–'} | |`,
  '',
  '## Top 25 search queries', '', table(queries, 'Query'), '',
  '## Top 25 pages', '', table(pages.map((r) => ({ ...r, keys: [String(r.keys[0]).replace('https://atlasfigures.com', '')] })), 'Page'), '',
  '## Top 10 countries', '', table(countries.map((r) => ({ ...r, keys: [String(r.keys[0]).toUpperCase()] })), 'Country'), '',
  '## Devices', '', table(devices, 'Device'), '',
  '## Sitemaps', '',
  sitemaps.length
    ? sitemaps.map((s) => `- ${s.path}: last downloaded ${s.lastDownloaded || 'never'}, ${s.errors || 0} errors, ${s.warnings || 0} warnings`).join('\n')
    : '_No sitemap submitted yet (submit it at launch, task 23)._',
  '',
];
console.log(out.join('\n'));
