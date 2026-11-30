// SEO rules from the audit of 30 November 2026 (claude/atlasfigures-seo-audit-2026-11-30.md), checked on every build
// for every page of every tab. Run after `astro build`: node scripts/check-seo.mjs [distDir]
//   1. <title> ≤ 65 characters and meta description 50–165 characters on indexable pages
//      (Base.astro already shortens via src/lib/seo.ts; this catches what it cannot shorten — rewrite those).
//   2. No two indexable pages share a title or description, also with country names and numbers swapped.
//   3. A real 404 page exists (noindex, not in the sitemap) — without it Cloudflare answers every unknown URL with
//      the home page and status 200.
//   4. Country topic pages (/country/<slug>/<topic>/) link to their country hub when the hub exists.
//   5. No identical <h2> twice on one page; og:image points to a file that exists.
import { readFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const DIST = process.argv[2] || 'dist';
const BASE = (process.env.SITE_BASE ?? '/atlasfigures').replace(/\/$/, '');
const list = JSON.parse(readFileSync('src/data/country-list.json', 'utf8')).countries;
const errors = [];
const fail = (where, msg) => errors.push(`${where}: ${msg}`);
const un = (s) => s.replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>');

// every name a country is written with → <c>, longest first ("Republic of the Congo" before "Congo")
const names = [...new Set(list.flatMap((c) => [c.name, c.unName, c.demonym].filter(Boolean)))].sort((a, b) => b.length - a.length);
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const nameRe = new RegExp(`\\b(${names.map(esc).join('|')})('s)?\\b`, 'g');
const norm = (s) => s.replace(nameRe, '<c>').replace(/[$€£]?\d[\d,.]*\s*(%|M|B|T|million|billion|trillion)?/gi, '<n>').replace(/\s+/g, ' ').trim().toLowerCase();

const pages = [];
(function walk(d) {
  for (const f of readdirSync(d)) {
    const p = join(d, f);
    if (statSync(p).isDirectory()) walk(p);
    else if (f === 'index.html') pages.push({ url: '/' + p.slice(DIST.length + 1).replace(/index\.html$/, ''), html: readFileSync(p, 'utf8') });
  }
})(DIST);
const hubs = new Set(pages.filter((p) => /^\/country\/[^/]+\/$/.test(p.url)).map((p) => p.url));

const seenT = new Map(), seenD = new Map();
let checks = 0;
for (const { url, html } of pages) {
  const head = html.slice(0, html.indexOf('</head>'));
  const noindex = /<meta name="robots" content="[^"]*noindex/.test(head);
  const title = un(head.match(/<title>([\s\S]*?)<\/title>/)?.[1].trim() ?? '');
  const desc = un(head.match(/<meta name="description" content="([^"]*)"/)?.[1] ?? '');
  const appPage = url === '/more/';
  if (!noindex && !appPage) {
    checks += 4;
    if (title.length > 65) fail(url, `title is ${title.length} characters (max 65 — rewrite it shorter): "${title}"`);
    if (desc.length > 165) fail(url, `description is ${desc.length} characters (max 165): "${desc}"`);
    if (desc.length < 50) fail(url, `description is only ${desc.length} characters (min 50): "${desc}"`);
    for (const [map, text, what] of [[seenT, title, 'title'], [seenD, desc, 'description']]) {
      const k = norm(text);
      if (map.has(k)) fail(url, `${what} matches ${map.get(k)} with names/numbers swapped: "${text}"`);
      else map.set(k, url);
    }
  }
  // 4. topic page → its country hub
  const m = url.match(/^\/country\/([^/]+)\/[^/]+\/$/);
  if (m && hubs.has(`/country/${m[1]}/`)) {
    checks++;
    if (!html.includes(`href="${BASE}/country/${m[1]}/"`)) fail(url, `does not link to its country hub /country/${m[1]}/`);
  }
  // 5. repeated identical h2, og:image file
  const body = html.slice(html.indexOf('<body'));
  const h2 = [...body.matchAll(/<h2[^>]*>([\s\S]*?)<\/h2>/g)].map((x) => un(x[1].replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim());
  const dup = h2.find((h, i) => h2.indexOf(h) !== i);
  checks++;
  if (dup) fail(url, `the same <h2> appears twice: "${dup}"`);
  const og = head.match(/<meta property="og:image" content="https?:\/\/[^/]+([^"]+)"/)?.[1];
  checks++;
  if (!og || !existsSync(join(DIST, og.replace(BASE, '')))) fail(url, `og:image file missing: ${og}`);
}

// 3. 404 page
const nf = join(DIST, '404.html');
checks += 2;
if (!existsSync(nf)) fail('/404.html', 'missing — add src/pages/404.astro');
else if (!/<meta name="robots" content="[^"]*noindex/.test(readFileSync(nf, 'utf8'))) fail('/404.html', 'must be noindex');
const sitemap = existsSync(join(DIST, 'sitemap.xml')) ? readFileSync(join(DIST, 'sitemap.xml'), 'utf8') : '';
if (/\/404\b/.test(sitemap)) fail('sitemap.xml', 'lists the 404 page');

if (errors.length) {
  console.error(`✗ SEO check: ${errors.length} problem(s)\n  ` + errors.slice(0, 60).join('\n  '));
  process.exit(1);
}
console.log(`✓ SEO check passed: ${checks} checks on ${pages.length} pages (title/description length and uniqueness, 404 page, country-hub links, headings, share images).`);
