// Hexagon world map (task 201, /map/). Everything here runs at build time; the page ships plain SVG + a small script.
//
// Geometry: a pointy-top hexagon lattice laid over the Natural Earth projection of the Natural Earth 1:50m country
// outlines (world-atlas, public domain), the same outlines the ranking maps use. A cell belongs to the country whose
// outline contains the cell centre. Countries and areas too small to own a cell centre get the nearest free sea cell
// (or, for an enclave, one cell taken from the country around it), so every place in the UN list is on the map.
// Lattice units are chosen so every vertex has whole-number coordinates (hex 14 wide, 16 tall: 1% wider than a
// regular hexagon), which keeps the SVG small.
//
// Lenses: every value comes from the generated data (UN WPP, World Bank WDI, Global Carbon Project) through the SAME
// ranking functions and year rules the ranking pages use, so a colour on the map, a value in the table and the
// ranking page always agree. Nothing is typed by hand. scripts/check-map.mjs re-checks the built page.
import { geoNaturalEarth1, geoContains, geoBounds, geoPath, geoCentroid } from 'd3-geo';
import { feature } from 'topojson-client';
import w50 from 'world-atlas/countries-50m.json';
import wppIndex from '../data/wpp/index.json';
import countryList from '../data/country-list.json';
import { worldData, byYear, CURRENT_YEAR, int, pct, people } from './figures';
import { aggregate, valueIn as wbIn, rankBy, rankingYear, coverageYear, usdWhole, econMeta } from './econ';
import { worldEnergy, valueIn as enIn, rankEnergy, energyYear, energyMeta } from './energy';
import { byPopulation, byDensity } from './popRankings';
import { commonName } from './names';

export const COLS = 120;
const DX = 14, DY = 12, HALF = 7;
export type LensKey = 'pop' | 'dens' | 'gdppc' | 'co2pc' | 'net' | 'forest';
export const LENS_ORDER: LensKey[] = ['pop', 'dens', 'gdppc', 'co2pc', 'net', 'forest'];

export type Lens = {
  key: LensKey; label: string; short: string; unit: string; colHead: string;
  year: number; projection: boolean; source: string; sourceUrl: string; href: string;
  rankLabel: string;      // text of the link to the ranking page, saying what that page ranks
  rankNote: string;       // '' when map ranks = ranking-page ranks; else what the map's own rank is by
  colors: string[]; n: number;
  world: { value: number; text: string };
  values: Map<string, { v: number; rank: number }>;
  table: (v: number) => string;   // table cell, full figure with commas
  card: (v: number) => string;    // tooltip / card / yield bar
  legend: { color: string; label: string; count: number }[];
  cls: (v: number) => number;
};
export type HexPlace = {
  iso3: string; name: string; href: string | null; region: string;
  cells: number; path: string | null; plain: number;
  label: { x: number; y: number; fs: number; big: boolean } | null;
  values: Record<LensKey, { v: number; rank: number } | null>;
  cls: Record<LensKey, number | null>;
};

// Plain land colours for the "Countries" view (neighbours never share one) and the no-data shade.
export const PLAIN = ['#ead9a6', '#bcd6a4', '#a9d1cc', '#e6bf9f', '#cdbfe0', '#e7b7bd', '#d6d0a0'];
export const NO_DATA = '#cfd6dc';
export const UNLISTED = '#e4e1d8';

const UN_SOURCE = 'UN World Population Prospects 2024';
const UN_URL = 'https://population.un.org/wpp/';

// ---------- lenses ----------
function quantiles(vals: number[]) {
  const s = [...vals].sort((a, b) => a - b);
  const q = (p: number) => s[Math.min(s.length - 1, Math.floor(p * s.length))];
  return [q(0.2), q(0.4), q(0.6), q(0.8)];
}
function makeLens(base: Omit<Lens, 'legend' | 'cls'>, unListed: Set<string>, legendFmt: (v: number) => string): Lens {
  const onList = [...base.values].filter(([iso]) => unListed.has(iso)).map(([, x]) => x.v);
  const breaks = quantiles(onList);
  const cls = (v: number) => breaks.filter((b) => v >= b).length;
  const legend = base.colors.map((color, i) => ({
    color,
    label: i === 0 ? `Under ${legendFmt(breaks[0])}` : i === 4 ? `${legendFmt(breaks[3])} or more` : `${legendFmt(breaks[i - 1])} to under ${legendFmt(breaks[i])}`,
    count: onList.filter((v) => cls(v) === i).length,
  }));
  return { ...base, legend, cls };
}

function buildLenses(unListed: Set<string>): Lens[] {
  const wNow = byYear(worldData.years)[CURRENT_YEAR];
  const WLD = aggregate('WLD').series;
  const pop = byPopulation(), dens = byDensity();
  const gY = rankingYear('gdpPerCapita'), gdppc = rankBy('gdpPerCapita', gY);
  const cY = energyYear('co2'), co2 = rankEnergy('co2pc', cY);
  const nY = coverageYear('internetPct'), net = rankBy('internetPct', nY);
  const fY = rankingYear('forestArea'), forest = rankBy('forestPct', fY);
  const m = (rows: { iso3: string; value: number; rank: number }[]) => new Map(rows.map((r) => [r.iso3, { v: r.value, rank: r.rank }]));
  const popShort = (v: number) => (v >= 1e6 ? people(v) : `${int(v)} people`);
  const t2 = (v: number) => v.toFixed(2);
  return [
    makeLens({
      key: 'pop', label: 'Population', short: 'People', unit: 'people', colHead: 'Population',
      year: CURRENT_YEAR, projection: wNow.projection, source: UN_SOURCE, sourceUrl: UN_URL, href: '/rankings/population-by-country/', rankLabel: 'Population ranking', rankNote: '',
      colors: ['#dbe9f2', '#a9cbe0', '#6fa6c9', '#3a78a6', '#174a72'], n: pop.length,
      world: { value: wNow.population, text: people(wNow.population) },
      values: m(pop.map((e) => ({ iso3: e.iso3, value: e.now.population, rank: e.rank }))), table: int, card: popShort,
    }, unListed, (v) => (v >= 1e6 ? `${(v / 1e6).toFixed(1)}M` : int(v))),
    makeLens({
      key: 'dens', label: 'Population density', short: 'Density', unit: 'people per km² of land', colHead: 'People per km²',
      year: CURRENT_YEAR, projection: wNow.projection, source: UN_SOURCE, sourceUrl: UN_URL, href: '/rankings/population-density-by-country/', rankLabel: 'Population density ranking', rankNote: '',
      colors: ['#f6e7d4', '#ecc79c', '#dd9a5f', '#c06a2f', '#8a4317'], n: dens.length,
      world: { value: wNow.densityPerKm2, text: `${int(wNow.densityPerKm2)} per km²` },
      values: m(dens.map((e) => ({ iso3: e.iso3, value: e.now.densityPerKm2, rank: e.rank }))), table: int, card: (v) => `${int(v)} per km²`,
    }, unListed, int),
    makeLens({
      key: 'gdppc', label: 'GDP per person', short: 'GDP/person', unit: 'current US dollars', colHead: 'GDP per person (US$)',
      year: gY, projection: false, source: 'World Bank, World Development Indicators', sourceUrl: econMeta.sourceUrl, href: '/rankings/gdp-per-capita-by-country/', rankLabel: 'GDP per capita ranking', rankNote: '',
      colors: ['#e0f0e6', '#a9d6ba', '#6bb38b', '#2e7d5b', '#174d37'], n: gdppc.length,
      world: { value: wbIn(WLD.gdpPerCapita, gY)!, text: usdWhole(wbIn(WLD.gdpPerCapita, gY)!) },
      values: m(gdppc), table: usdWhole, card: usdWhole,
    }, unListed, usdWhole),
    makeLens({
      key: 'co2pc', label: 'CO₂ per person', short: 'CO₂/person', unit: 'tonnes of fossil CO₂ per person', colHead: 'CO₂ per person (t)',
      year: cY, projection: false, source: 'Global Carbon Project', sourceUrl: energyMeta.gcb.url, href: '/rankings/co2-emissions-by-country/', rankLabel: 'CO₂ emissions ranking (totals)', rankNote: 'per person',
      colors: ['#f3e0e0', '#e3b0ad', '#cc7a74', '#a8473f', '#6f2620'], n: co2.length,
      world: { value: enIn(worldEnergy.series.co2pc, cY)!, text: `${t2(enIn(worldEnergy.series.co2pc, cY)!)} t` },
      values: m(co2), table: t2, card: (v) => `${t2(v)} t`,
    }, unListed, (v) => `${v.toFixed(1)} t`),
    makeLens({
      key: 'net', label: 'Internet users', short: 'Online', unit: '% of people', colHead: 'Internet users (%)',
      year: nY, projection: false, source: 'World Bank, World Development Indicators (ITU data)', sourceUrl: econMeta.sourceUrl, href: '/rankings/internet-users-by-country/', rankLabel: 'Internet users ranking', rankNote: '',
      colors: ['#e8e4f3', '#c6bce4', '#9d8fd0', '#6f5fb3', '#463a82'], n: net.length,
      world: { value: wbIn(WLD.internetPct, nY)!, text: pct(wbIn(WLD.internetPct, nY)!) },
      values: m(net), table: pct, card: pct,
    }, unListed, (v) => `${Math.round(v)}%`),
    makeLens({
      key: 'forest', label: 'Forest cover', short: 'Forest', unit: '% of land area', colHead: 'Forest (% of land)',
      year: fY, projection: false, source: 'World Bank, World Development Indicators (FAO data)', sourceUrl: econMeta.sourceUrl, href: '/rankings/forest-area-by-country/', rankLabel: 'Forest area ranking', rankNote: 'by share of land',
      colors: ['#eef1d9', '#d0dca2', '#a4c068', '#6e9a3a', '#3f6b1f'], n: forest.length,
      world: { value: wbIn(WLD.forestPct, fY)!, text: pct(wbIn(WLD.forestPct, fY)!) },
      values: m(forest), table: pct, card: pct,
    }, unListed, (v) => `${Math.round(v)}%`),
  ];
}

// ---------- geometry ----------
// Places in the UN list with no outline of their own in Natural Earth 1:50m. French overseas departments are part
// of France's outline there and are split off by where each of France's polygons lies; four very small places get a
// cell next to the point below (approximate centre, used only to place the cell — not shown as data).
const FRANCE_PARTS: [string, (lon: number, lat: number) => boolean][] = [
  ['GUF', (lon, lat) => lon > -55 && lon < -51 && lat > 1 && lat < 7],
  ['GLP', (lon, lat) => lon > -62 && lon < -60.9 && lat > 15.7 && lat < 16.7],
  ['MTQ', (lon, lat) => lon > -61.4 && lon < -60.6 && lat > 14.2 && lat < 15],
  ['MYT', (lon, lat) => lon > 44.8 && lon < 45.5 && lat > -13.2 && lat < -12.5],
  ['REU', (lon, lat) => lon > 55 && lon < 56 && lat > -21.6 && lat < -20.7],
];
const POINTS: Record<string, [number, number]> = { GIB: [-5.35, 36.14], BES: [-68.26, 12.18], TUV: [179.2, -8.5], TKL: [-171.8, -9.2] };

// ---------- disputed areas (CLAUDE.md: neutral wording, no side taken) ----------
// Natural Earth draws de facto control, which would hand a disputed area to one side. Rules on this map:
//  - Western Sahara is an entry of its own in UN WPP, so every cell inside its full territory goes to ESH
//    (Natural Earth puts the part west of the berm in Morocco's outline; Morocco proper ends at 27°40′ N).
//  - Areas whose control is disputed between two entries of the UN list get the neutral colour and belong to no
//    country: owner "D:<key>". The polygons are coarse lon/lat outlines (a cell is about 300 km wide), used only to
//    decide which cell centres fall inside; they are not drawn and imply no position on any boundary.
//  - Natural Earth's separately drawn northern Cyprus and Siachen Glacier are neutral too.
//  - Areas inside one UN entry's recognised borders that the UN counts in that entry stay with it (Somaliland →
//    Somalia; Transnistria, Abkhazia and South Ossetia are not drawn separately by Natural Earth anyway).
// scripts/check-map.mjs checks that this list keeps its required areas and that no disputed cell is clickable.
export const WESTERN_SAHARA_NORTH = 27 + 40 / 60;
export const DISPUTED: { key: string; owners: string[]; poly: [number, number][]; note: string }[] = [
  { key: 'crimea', owners: ['RUS', 'UKR'], note: 'Crimea (Ukraine / Russia)',
    poly: [[32.4, 45.4], [33.6, 46.25], [34.6, 46.2], [35.2, 45.8], [36.65, 45.5], [36.65, 45.2], [35.5, 44.9], [34.5, 44.35], [33.4, 44.4], [32.4, 45.3]] },
  { key: 'kashmir', owners: ['IND', 'PAK', 'CHN'], note: 'Kashmir region incl. Aksai Chin (India / Pakistan / China)',
    poly: [[73.0, 32.5], [75.3, 32.3], [76.8, 32.9], [78.4, 32.5], [79.5, 32.6], [80.3, 35.4], [80.0, 35.9], [77.8, 35.5], [76.8, 35.7], [75.8, 36.9], [74.5, 37.1], [73.0, 36.8], [72.5, 35.5], [73.6, 34.7], [73.4, 33.8]] },
  { key: 'east-himalaya', owners: ['IND', 'CHN'], note: 'eastern Himalaya area claimed by both India and China',
    poly: [[91.6, 27.8], [92.1, 26.9], [93.8, 27.0], [95.2, 27.0], [95.9, 27.3], [96.9, 27.2], [97.4, 28.2], [96.6, 29.0], [95.4, 29.3], [94.2, 29.2], [92.6, 27.95]] },
  { key: 'golan', owners: ['ISR', 'SYR'], note: 'Golan Heights (Syria / Israel)', poly: [[35.62, 32.68], [35.95, 32.7], [35.92, 33.35], [35.75, 33.33], [35.62, 32.95]] },
  { key: 'abyei', owners: ['SDN', 'SSD'], note: 'Abyei (Sudan / South Sudan)', poly: [[27.83, 9.35], [29.0, 9.35], [29.0, 10.167], [27.83, 10.167]] },
  { key: 'halaib', owners: ['EGY', 'SDN'], note: "Hala'ib Triangle (Egypt / Sudan)", poly: [[34.0, 22.0], [36.9, 22.0], [35.7, 23.15], [35.2, 22.8]] },
  { key: 'kurils', owners: ['RUS', 'JPN'], note: 'southern Kuril Islands (Russia / Japan)', poly: [[145.4, 43.3], [149.0, 44.8], [148.7, 45.6], [146.5, 45.0], [145.3, 43.9]] },
  { key: 'ncyprus', owners: [], note: 'northern Cyprus (drawn separately by Natural Earth)', poly: [] },
];
const NE_NEUTRAL: Record<string, string> = { 'N. Cyprus': 'D:ncyprus', Somaliland: 'SOM', 'Siachen Glacier': 'D:kashmir' };
const inPoly = (lon: number, lat: number, poly: [number, number][]) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const isNeutral = (o: string | null) => o === '' || (o ?? '').startsWith('D:');

type Cell = { r: number; c: number; owner: string | null; fixed?: boolean; ll?: [number, number] };

function computeGrid() {
  const isoByLoc = new Map((wppIndex as any).countries.map((c: any) => [String(c.locId).padStart(3, '0'), c.iso3]));
  const raw = (feature(w50 as any, (w50 as any).objects.countries) as any).features.filter((f: any) => f.id !== '010');
  // owner key per outline: UN ISO3, or '' for land with no separate entry in the UN list
  const feats: { f: any; key: string }[] = [];
  for (const f of raw) {
    if (f.id === '250' && f.geometry.type === 'MultiPolygon') {
      for (const coords of f.geometry.coordinates) {
        const part = { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: coords } };
        const [lon, lat] = geoCentroid(part as any);
        feats.push({ f: part, key: FRANCE_PARTS.find(([, t]) => t(lon, lat))?.[0] ?? 'FRA' });
      }
      continue;
    }
    const key = f.id ? (isoByLoc.get(f.id) as string | undefined) ?? '' : f.properties?.name === 'Kosovo' ? 'XKX' : NE_NEUTRAL[f.properties?.name] ?? '';
    feats.push({ f, key });
  }
  const W = COLS * DX + HALF;
  const all = { type: 'FeatureCollection', features: feats.map((x) => x.f) } as any;
  const proj = geoNaturalEarth1().fitWidth(W, all);
  const b = geoPath(proj).bounds(all);
  const [tx, ty] = proj.translate();
  proj.translate([tx, ty - b[0][1] + 6]);
  const ROWS = Math.floor((b[1][1] - b[0][1] + 6) / DY) + 1;
  const H = ROWS * DY + 4;
  const boxes = feats.map((x) => geoBounds(x.f));
  const centre = (r: number, c: number) => [c * DX + (r % 2 ? HALF : 0) + HALF, r * DY + 8] as [number, number];

  const cells: Cell[][] = [];
  for (let r = 0; r < ROWS; r++) {
    cells.push([]);
    for (let c = 0; c < COLS; c++) {
      const cell: Cell = { r, c, owner: null };
      cells[r].push(cell);
      const [x, y] = centre(r, c);
      const ll = proj.invert!([x, y]);
      if (!ll) continue;
      const back = proj(ll)!;
      if (Math.hypot(back[0] - x, back[1] - y) > 0.5) continue; // outside the projection's outline
      const [lon, lat] = ll;
      cell.ll = [lon, lat];
      for (let i = 0; i < feats.length; i++) {
        const [[x0, y0], [x1, y1]] = boxes[i];
        if (lat < y0 || lat > y1) continue;
        if (x0 <= x1 ? lon < x0 || lon > x1 : lon < x0 && lon > x1) continue;
        if (geoContains(feats[i].f, ll)) { cell.owner = feats[i].key; break; }
      }
    }
  }
  // disputed-area rules (see DISPUTED above)
  for (const row of cells) for (const x of row) {
    if (!x.owner || !x.ll) continue;
    const [lon, lat] = x.ll;
    if (x.owner === 'MAR' && lat < WESTERN_SAHARA_NORTH) x.owner = 'ESH';
    const d = DISPUTED.find((a) => a.owners.includes(x.owner!) && inPoly(lon, lat, a.poly));
    if (d) x.owner = `D:${d.key}`;
    if (isNeutral(x.owner)) x.fixed = true;
  }
  const count = new Map<string, number>();
  const tally = () => { count.clear(); for (const row of cells) for (const x of row) if (x.owner) count.set(x.owner, (count.get(x.owner) ?? 0) + 1); };
  tally();

  // Places without a cell, largest population first: nearest free sea cell, or one cell from a country with ≥ 4.
  const pointOf = new Map<string, [number, number]>();
  for (const x of feats) if (x.key && !isNeutral(x.key) && !pointOf.has(x.key)) {
    // centroid of the place's largest polygon part (a multi-island place gets its main island)
    const g = x.f.geometry;
    const parts = g.type === 'MultiPolygon' ? g.coordinates.map((p: any) => ({ type: 'Polygon', coordinates: p })) : [g];
    const areaOf = (p: any) => geoPath(proj).area(p);
    const main = parts.sort((a: any, z: any) => areaOf(z) - areaOf(a))[0];
    pointOf.set(x.key, proj(geoCentroid(main))!);
  }
  for (const [iso, ll] of Object.entries(POINTS)) pointOf.set(iso, proj(ll)!);
  const missing = (wppIndex as any).countries
    .filter((c: any) => !count.has(c.iso3) && pointOf.has(c.iso3))
    .sort((a: any, z: any) => z.population - a.population);
  for (const m of missing) {
    const [px, py] = pointOf.get(m.iso3)!;
    let best: Cell | null = null, bestD = Infinity;
    for (const row of cells) for (const x of row) {
      if (x.fixed) continue;
      const free = x.owner === null || (!isNeutral(x.owner) && (count.get(x.owner) ?? 0) >= 4);
      if (!free) continue;
      const [cx, cy] = centre(x.r, x.c);
      const d = Math.hypot(cx - px, cy - py);
      if (d < bestD) { bestD = d; best = x; }
    }
    if (best) {
      if (best.owner) count.set(best.owner, count.get(best.owner)! - 1);
      best.owner = m.iso3; best.fixed = true; count.set(m.iso3, 1);
    }
  }
  tally();
  return { cells, W, H, ROWS, centre, count };
}

function hexPath(list: Cell[], centre: (r: number, c: number) => [number, number]) {
  let out = '', px = 0, py = 0;
  list.forEach((cell, i) => {
    const [x, cy] = centre(cell.r, cell.c);
    const y = cy - 8;
    out += i ? `m${x - px} ${y - py}` : `M${x} ${y}`;
    out += 'l7 4v8l-7 4-7-4v-8z';
    px = x; py = y;
  });
  return out;
}

let cache: ReturnType<typeof build> | null = null;
export const hexWorld = () => (cache ??= build());

function build() {
  const { cells, W, H, ROWS, centre, count } = computeGrid();
  const un = (wppIndex as any).countries as { iso3: string; region: string }[];
  const unSet = new Set(un.map((c) => c.iso3));
  const lenses = buildLenses(unSet);
  const clist = new Map((countryList as any).countries.map((c: any) => [c.iso3, c]));
  const href = (iso3: string) => {
    const c: any = clist.get(iso3);
    if (!c || !(c.pages ?? []).length) return null;
    if (c.pages.includes('hub')) return `/country/${c.slug}/`;
    return `/country/${c.slug}/${c.pages.includes('population') ? 'population' : c.pages[0]}/`;
  };
  const at = (r: number, c: number) => (r >= 0 && r < ROWS && c >= 0 && c < COLS ? cells[r][c] : null);
  const se = (x: Cell) => at(x.r + 1, x.r % 2 ? x.c + 1 : x.c);
  const sw = (x: Cell) => at(x.r + 1, x.r % 2 ? x.c : x.c - 1);
  const ne = (x: Cell) => at(x.r - 1, x.r % 2 ? x.c + 1 : x.c);
  const nw = (x: Cell) => at(x.r - 1, x.r % 2 ? x.c : x.c - 1);
  const nbrs = (x: Cell) => [at(x.r, x.c - 1), at(x.r, x.c + 1), ne(x), nw(x), se(x), sw(x)];

  // cells per owner, in row order
  const byOwner = new Map<string, Cell[]>();
  for (const row of cells) for (const x of row) if (x.owner !== null) {
    if (!byOwner.has(x.owner)) byOwner.set(x.owner, []);
    byOwner.get(x.owner)!.push(x);
  }

  // Plain colours: greedy, largest first, never the same colour as a neighbour.
  const adj = new Map<string, Set<string>>();
  for (const [o, list] of byOwner) if (!isNeutral(o)) {
    const s = new Set<string>();
    for (const x of list) for (const n of nbrs(x)) if (n?.owner && !isNeutral(n.owner) && n.owner !== o) s.add(n.owner);
    adj.set(o, s);
  }
  const plain = new Map<string, number>();
  for (const o of [...adj.keys()].sort((a, z) => byOwner.get(z)!.length - byOwner.get(a)!.length || a.localeCompare(z))) {
    const used = new Set([...adj.get(o)!].map((n) => plain.get(n)).filter((v) => v != null));
    plain.set(o, [...PLAIN.keys()].find((i) => !used.has(i)) ?? 0);
  }

  // Borders between two different owners (each edge once: E, SE, SW of every cell).
  let borders = '';
  for (const row of cells) for (const x of row) {
    if (x.owner === null) continue;
    const [cx, cy] = centre(x.r, x.c);
    const e = at(x.r, x.c + 1), s1 = se(x), s2 = sw(x);
    if (e && e.owner !== null && e.owner !== x.owner) borders += `M${cx + 7} ${cy - 4}v8`;
    if (s1 && s1.owner !== null && s1.owner !== x.owner) borders += `M${cx + 7} ${cy + 4}l-7 4`;
    if (s2 && s2.owner !== null && s2.owner !== x.owner) borders += `M${cx} ${cy + 8}l-7-4`;
  }

  const places: HexPlace[] = un.map((u) => {
    const list = byOwner.get(u.iso3) ?? [];
    const values = Object.fromEntries(lenses.map((l) => [l.key, l.values.get(u.iso3) ?? null])) as HexPlace['values'];
    const cls = Object.fromEntries(lenses.map((l) => [l.key, values[l.key] ? l.cls(values[l.key]!.v) : null])) as HexPlace['cls'];
    let label: HexPlace['label'] = null;
    if (list.length >= 9) {
      const pts = list.map((x) => centre(x.r, x.c));
      const mx = pts.reduce((a, p) => a + p[0], 0) / pts.length, my = pts.reduce((a, p) => a + p[1], 0) / pts.length;
      const [lx, ly] = pts.reduce((b, p) => (Math.hypot(p[0] - mx, p[1] - my) < Math.hypot(b[0] - mx, b[1] - my) ? p : b));
      label = { x: lx, y: ly + 3, fs: Math.round(Math.min(26, 7 + Math.sqrt(list.length) * 1.15)), big: list.length >= 40 };
    }
    return {
      iso3: u.iso3, name: commonName(u.iso3), href: href(u.iso3), region: u.region,
      cells: list.length, path: list.length ? hexPath(list, centre) : null, plain: plain.get(u.iso3) ?? 0,
      label, values, cls,
    };
  });
  const unlisted = hexPath(byOwner.get('') ?? [], centre);
  const disputed = DISPUTED.map((a) => ({ key: a.key, note: a.note, cells: (byOwner.get(`D:${a.key}`) ?? []).length, path: hexPath(byOwner.get(`D:${a.key}`) ?? [], centre) }));
  if (process.env.HEXMAP_DEBUG) for (const a of DISPUTED) console.log(`[hexmap] ${a.key}: ${(byOwner.get(`D:${a.key}`) ?? []).map((c) => c.ll!.map((v) => v.toFixed(2)).join('/')).join(', ') || 'no cell'}`), console.log(`[hexmap] ESH ${(byOwner.get('ESH') ?? []).length} cells, MAR ${(byOwner.get('MAR') ?? []).length}`);
  const totalCells = [...byOwner.values()].reduce((a, l) => a + l.length, 0);
  const neutralCells = [...byOwner].filter(([o]) => isNeutral(o)).reduce((a, [, l]) => a + l.length, 0);
  return { W, H, places, lenses, borders, unlisted, disputed, totalCells, neutralCells, unlistedCells: (byOwner.get('') ?? []).length, count, cellsOf: (iso3: string) => count.get(iso3) ?? 0 };
}
