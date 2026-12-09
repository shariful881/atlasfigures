// Hexagon world map checks (task 201), run after `astro build` (part of `npm run check`).
// Usage: node scripts/check-map.mjs [distDir]
// Recomputes every lens independently from the generated data files (src/data/wpp, wdi, energy — themselves checked
// against the original files by check-site / check-wdi / check-energy) and compares with the built /map/ page:
//   1. table = data: every UN country or area has a row; every cell equals the data for the lens year (or a dash
//      when there is none); ranks equal the full ranking; column years follow the ranking pages' year rules
//   2. map = table: one hexagon group per row; shade classes rise with the value; legend counts add up; the
//      first-view fill is the default lens colour
//   3. yield bar = world figures from the data
//   4. schema and dates: WebPage only (no schema for content not shown), Published/Updated = JSON-LD = sitemap
//   5. links: home teaser links to /map/, the preview image exists, the page links every lens's ranking page
//   6. ranks = ranking pages for population, density, GDP per person and internet; CO₂ per person and forest share
//      are map-only ranks and must say so; their links say what the linked page ranks
//   7. disputed areas (src/lib/hexmap.ts DISPUTED) are neutral and not clickable; Western Sahara keeps its territory
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from 'node-html-parser';

const DIST = process.argv[2] || 'dist';
const BASE = (process.env.SITE_BASE ?? '/atlasfigures').replace(/\/$/, '');
const CURRENT_YEAR = 2026;
const problems = [];
let checks = 0;
const ok = (cond, what) => { checks++; if (!cond) problems.push(what); return cond; };
const file = join(DIST, 'map', 'index.html');
if (!existsSync(file)) { console.error(`✗ Map check: ${file} missing`); process.exit(1); }
const root = parse(readFileSync(file, 'utf8'));
const text = (el) => el.text.replace(/\s+/g, ' ').trim();
const json = (p) => JSON.parse(readFileSync(p, 'utf8'));
const dir = (d) => readdirSync(d).filter((f) => f.endsWith('.json')).map((f) => json(join(d, f)));

// ---------- independent recomputation ----------
const wpp = dir('src/data/wpp/countries');
const wdi = dir('src/data/wdi/countries');
const WLD = json('src/data/wdi/aggregates.json').aggregates.find((a) => a.code === 'WLD').series;
const energy = json('src/data/energy/index.json');
const world = json('src/data/wpp/world.json').years.find((y) => y.year === CURRENT_YEAR);
const lastYear = (s) => s.at(-1)[0];
const coverage = (series, share) => {
  const n = new Map();
  for (const s of series) for (const [y] of s ?? []) n.set(y, (n.get(y) ?? 0) + 1);
  const mx = Math.max(...n.values());
  return Math.max(...[...n].filter(([, c]) => c >= share * mx).map(([y]) => y));
};
const at = (s, y) => (s ?? []).find(([x]) => x === y)?.[1];
const rank = (list) => list.filter((x) => x.v != null).sort((a, b) => b.v - a.v || a.iso3.localeCompare(b.iso3));
const int = (v) => Math.round(v).toLocaleString('en-US');
const years = {
  pop: CURRENT_YEAR, dens: CURRENT_YEAR,
  gdppc: lastYear(WLD.gdpPerCapita),
  co2pc: coverage(Object.values(energy.countries).map((c) => c.series.co2), 0.9),
  net: coverage(wdi.map((d) => d.series.internetPct), 0.8),
  forest: lastYear(WLD.forestArea),
};
const yr = (d, k) => d.years.find((y) => y.year === CURRENT_YEAR)[k];
const lenses = {
  pop: { fmt: int, list: rank(wpp.map((d) => ({ iso3: d.iso3, v: yr(d, 'population') }))), world: world.population },
  dens: { fmt: int, list: rank(wpp.map((d) => ({ iso3: d.iso3, v: yr(d, 'densityPerKm2') }))), world: world.densityPerKm2 },
  gdppc: { fmt: (v) => `$${int(v)}`, list: rank(wdi.map((d) => ({ iso3: d.iso3, v: at(d.series.gdpPerCapita, years.gdppc) }))), world: at(WLD.gdpPerCapita, years.gdppc) },
  co2pc: { fmt: (v) => v.toFixed(2), list: rank(Object.values(energy.countries).map((c) => ({ iso3: c.iso3, v: at(c.series.co2pc, years.co2pc) }))), world: at(energy.world.series.co2pc, years.co2pc) },
  net: { fmt: (v) => `${v.toFixed(1)}%`, list: rank(wdi.map((d) => ({ iso3: d.iso3, v: at(d.series.internetPct, years.net) }))), world: at(WLD.internetPct, years.net) },
  forest: { fmt: (v) => `${v.toFixed(1)}%`, list: rank(wdi.map((d) => ({ iso3: d.iso3, v: at(d.series.forestPct, years.forest) }))), world: at(WLD.forestPct, years.forest) },
};
const ORDER = ['pop', 'dens', 'gdppc', 'co2pc', 'net', 'forest'];
for (const k of ORDER) { const L = lenses[k]; L.byIso = new Map(L.list.map((x, i) => [x.iso3, { v: x.v, rank: i + 1 }])); }

// ---------- 1. table = data ----------
const rows = root.querySelectorAll('#hw-table tbody tr[data-iso3]');
ok(rows.length === wpp.length, `table has ${rows.length} rows, UN list has ${wpp.length}`);
ok(new Set(rows.map((r) => r.getAttribute('data-iso3'))).size === rows.length, 'table lists a country twice');
for (const k of ORDER) {
  const th = root.querySelector(`#hw-table th[data-k="${k}"]`);
  ok(th && Number(th.getAttribute('data-year')) === years[k], `table column ${k}: year ${th?.getAttribute('data-year')} ≠ ${years[k]} (ranking-page rule)`);
}
const tableVal = new Map(); // iso3 → k → value
for (const tr of rows) {
  const iso = tr.getAttribute('data-iso3');
  tableVal.set(iso, {});
  for (const k of ORDER) {
    const td = tr.querySelector(`td[data-k="${k}"]`);
    const want = lenses[k].byIso.get(iso);
    if (!ok(td, `table ${iso}: no ${k} cell`)) continue;
    if (want) {
      ok(text(td) === lenses[k].fmt(want.v), `table ${iso} ${k}: "${text(td)}" ≠ data ${lenses[k].fmt(want.v)}`);
      ok(Number(td.getAttribute('data-r')) === want.rank, `table ${iso} ${k}: rank ${td.getAttribute('data-r')} ≠ ${want.rank}`);
      tableVal.get(iso)[k] = want.v;
    } else ok(text(td) === '–' && !td.getAttribute('data-r'), `table ${iso} ${k}: shows "${text(td)}" but the data have no ${years[k]} figure`);
  }
}
// table starts in population order
const pops = rows.map((r) => tableVal.get(r.getAttribute('data-iso3')).pop);
ok(pops.every((v, i) => i === 0 || v <= pops[i - 1]), 'table is not sorted by population at first');

// ---------- 2. map = table ----------
const paths = root.querySelectorAll('path[data-iso3]');
ok(paths.length === rows.length && paths.every((p) => tableVal.has(p.getAttribute('data-iso3'))), `map has ${paths.length} hexagon groups for ${rows.length} table rows`);
for (const [i, k] of ORDER.entries()) {
  const leg = root.querySelector(`[data-legend="${k}"]`);
  const cols = leg.querySelectorAll('[data-col]').map((s) => s.getAttribute('data-col'));
  const items = paths.map((p) => ({ iso: p.getAttribute('data-iso3'), c: p.getAttribute('data-c').charAt(i), v: tableVal.get(p.getAttribute('data-iso3'))[k] }));
  for (const it of items) ok((it.c === '-') === (it.v == null), `map ${it.iso} ${k}: shade "${it.c}" but table value ${it.v ?? 'none'}`);
  const shaded = items.filter((x) => x.v != null).sort((a, b) => a.v - b.v);
  ok(shaded.every((x, j) => j === 0 || Number(x.c) >= Number(shaded[j - 1].c)), `map ${k}: shades do not rise with the value`);
  const counts = leg.querySelectorAll('.ct').map((c) => Number(text(c).replace(/[()]/g, '')));
  ok(counts.reduce((a, b) => a + b, 0) === shaded.length, `map ${k}: legend counts ${counts.join('+')} ≠ ${shaded.length} places with a figure`);
  ok(cols.length === 5 && counts.every((n, c) => n === shaded.filter((x) => Number(x.c) === c).length), `map ${k}: legend count per shade ≠ map`);
  if (k === 'pop') for (const p of paths) {
    const c = p.getAttribute('data-c').charAt(0);
    ok(p.getAttribute('fill') === (c === '-' ? root.querySelector('[data-hexworld]').getAttribute('data-nodata') : cols[Number(c)]), `map ${p.getAttribute('data-iso3')}: first-view fill is not the population shade`);
  }
  ok(Number(leg.getAttribute('data-year')) === years[k] && Number(leg.getAttribute('data-n')) === lenses[k].list.length, `legend ${k}: year or ranking size ≠ data`);
}

// ---------- 3. yield bar ----------
const worldText = {
  pop: `${(world.population / 1e9).toFixed(2)} billion`, dens: `${int(world.densityPerKm2)} per km²`,
  gdppc: `$${int(lenses.gdppc.world)}`, co2pc: `${lenses.co2pc.world.toFixed(2)} t`, net: `${lenses.net.world.toFixed(1)}%`, forest: `${lenses.forest.world.toFixed(1)}%`,
};
for (const k of ORDER) {
  const v = root.querySelector(`[data-yv="${k}"]`);
  ok(v && text(v) === worldText[k] && v.getAttribute('data-world') === worldText[k], `yield bar ${k}: "${v && text(v)}" ≠ world ${worldText[k]}`);
}

// ---------- 4. schema and dates ----------
const meta = json('src/data/pages/map.json');
const graph = root.querySelectorAll('script[type="application/ld+json"]').flatMap((s) => JSON.parse(s.text)['@graph'] ?? []);
const types = graph.map((n) => n['@type']);
const wp = graph.find((n) => n['@type'] === 'WebPage');
ok(wp, 'no WebPage in JSON-LD');
ok(!types.some((t) => ['FAQPage', 'Dataset', 'Article', 'Event'].includes(t)), `unexpected schema types: ${types.join(', ')}`);
ok(wp?.datePublished?.startsWith(meta.published) && wp?.dateModified?.startsWith(meta.updated), 'WebPage dates ≠ src/data/pages/map.json');
ok(wp?.name === text(root.querySelector('h1')), 'WebPage name ≠ H1');
const times = root.querySelectorAll('time').map((t) => t.getAttribute('datetime'));
ok(times.includes(meta.published) && times.includes(meta.updated), 'Published/Updated dates not shown on the page');
const sitemap = readFileSync(join(DIST, 'sitemap.xml'), 'utf8');
ok(sitemap.includes(`${BASE}/map/</loc><lastmod>${meta.updated}</lastmod>`), `sitemap lastmod for /map/ ≠ Updated ${meta.updated}`);
const src = root.querySelector('details#sources');
ok(src && !src.hasAttribute('open') && /Report an error/.test(text(src)), 'Sources accordion missing, open, or without "Report an error"');

// ---------- 5. links ----------
const home = parse(readFileSync(join(DIST, 'index.html'), 'utf8'));
ok(home.querySelectorAll('a').some((a) => a.getAttribute('href') === `${BASE}/map/`), 'home page does not link to /map/');
const img = home.querySelector('.map-teaser img');
ok(img && img.getAttribute('width') && img.getAttribute('height') && img.getAttribute('loading') === 'lazy' && existsSync(join(DIST, img.getAttribute('src').slice(BASE.length))), 'home teaser image missing, without size, not lazy, or file not built');
for (const slug of ['population-by-country', 'population-density-by-country', 'gdp-per-capita-by-country', 'co2-emissions-by-country', 'internet-users-by-country', 'forest-area-by-country']) {
  ok(root.querySelectorAll('a').some((a) => a.getAttribute('href') === `${BASE}/rankings/${slug}/`), `map page does not link to /rankings/${slug}/`);
}

// ---------- 6. ranks = ranking pages (population, density, GDP per person, internet); CO₂ and forest are map-only ----------
const PAGE_RANKS = { pop: 'population-by-country', dens: 'population-density-by-country', gdppc: 'gdp-per-capita-by-country', net: 'internet-users-by-country' };
for (const [k, slug] of Object.entries(PAGE_RANKS)) {
  const pg = parse(readFileSync(join(DIST, 'rankings', slug, 'index.html'), 'utf8'));
  const pr = new Map(pg.querySelectorAll('tr[data-iso3][data-rank]').map((tr) => [tr.getAttribute('data-iso3'), tr.getAttribute('data-rank')]));
  ok(pr.size > 100, `ranking page ${slug}: no ranked rows found`);
  for (const tr of rows) {
    const iso = tr.getAttribute('data-iso3'), r = tr.querySelector(`td[data-k="${k}"]`)?.getAttribute('data-r');
    if (r || pr.has(iso)) ok(r === pr.get(iso), `rank ${k} ${iso}: map ${r ?? 'none'} ≠ /rankings/${slug}/ ${pr.get(iso) ?? 'none'}`);
  }
}
for (const [k, words] of [['co2pc', 'per person'], ['forest', 'by share of land']]) {
  const leg = root.querySelector(`[data-legend="${k}"]`);
  ok(leg?.getAttribute('data-rnote') === words && text(leg).includes(`Ranks on this map are ${words}`), `lens ${k}: map-only rank not labelled "${words}"`);
}
const linkText = (slug) => root.querySelectorAll('a').filter((a) => a.getAttribute('href') === `${BASE}/rankings/${slug}/`).map(text);
ok(linkText('co2-emissions-by-country').every((t) => /totals/.test(t) || !/CO₂/.test(t)) && linkText('co2-emissions-by-country').some((t) => /totals/.test(t)), 'CO₂ ranking link does not say it ranks totals');
ok(linkText('forest-area-by-country').some((t) => t === 'Forest area ranking'), 'forest link does not say "Forest area ranking"');

// ---------- 7. disputed areas: neutral, not clickable; Western Sahara whole ----------
const hexSrc = readFileSync('src/lib/hexmap.ts', 'utf8');
for (const key of ['crimea', 'kashmir', 'golan', 'abyei', 'halaib', 'kurils', 'ncyprus']) ok(new RegExp(`key: '${key}'`).test(hexSrc), `DISPUTED list in src/lib/hexmap.ts lost "${key}"`);
const disp = root.querySelectorAll('path[data-disp]');
const cellsIn = (p) => (p.getAttribute('d').match(/z/g) || []).length;
for (const key of ['crimea', 'kashmir']) ok(disp.some((p) => p.getAttribute('data-disp') === key && cellsIn(p) > 0), `disputed area ${key} has no neutral cell on the map`);
ok(disp.every((p) => !p.getAttribute('data-iso3') && p.getAttribute('fill') === hexSrc.match(/UNLISTED = '([^']+)'/)?.[1]), 'a disputed cell is attributed to a country or not in the neutral colour');
ok(/Disputed area — not assigned on this map/.test(readFileSync('src/components/HexWorld.astro', 'utf8')), 'disputed-area tooltip text missing');
ok(/Somaliland: 'SOM'/.test(hexSrc) && !/key: 'somaliland'/.test(hexSrc) && !disp.some((p) => p.getAttribute('data-disp') === 'somaliland'), 'Somaliland cells must belong to Somalia (SOM), which UN WPP counts it in');
const cellsOf = (iso) => cellsIn(paths.find((p) => p.getAttribute('data-iso3') === iso));
ok(cellsOf('ESH') * 3 > cellsOf('MAR'), `Western Sahara has ${cellsOf('ESH')} cells, Morocco ${cellsOf('MAR')}: the whole territory should be ESH`);
ok(/imply no position on any boundary or territorial claim/.test(text(root.querySelector('article'))), 'reference-only sentence missing');

if (problems.length) {
  console.log(`\n✗ Map check: ${problems.length} problem(s)\n`);
  for (const p of problems.slice(0, 60)) console.log('  - ' + p);
  process.exit(1);
}
console.log(`✓ Map check passed: ${checks} checks (/map/ table = data for ${rows.length} places × ${ORDER.length} lenses, map = table, yield bar, schema/dates/sitemap, links).`);
