// The old GitHub Pages copy (shariful881.github.io/atlasfigures/) becomes a redirect to atlasfigures.com
// (SEO audit 30 Nov 2026, #10: one site, one version). GitHub Pages cannot send real 301s, so every page is
// replaced by a tiny page with a canonical link to the same path on atlasfigures.com, a noindex tag, an
// instant meta refresh and a JavaScript redirect that keeps the #anchor. Unknown paths go through 404.html.
// Usage (deploy.yml, after `npm run build` with SITE_BASE=/atlasfigures): node scripts/build-redirect-site.mjs dist redirect
import { readdirSync, statSync, mkdirSync, writeFileSync, rmSync, existsSync, copyFileSync } from 'node:fs';
import { join, dirname } from 'node:path';

const [SRC = 'dist', OUT = 'redirect'] = process.argv.slice(2);
const TARGET = 'https://atlasfigures.com';
const BASE = '/atlasfigures';

const page = (path) => `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AtlasFigures has moved to atlasfigures.com</title>
<meta name="robots" content="noindex, follow">
<link rel="canonical" href="${TARGET}${path}">
<meta http-equiv="refresh" content="0; url=${TARGET}${path}">
<script>location.replace(${JSON.stringify(TARGET + path)} + location.hash);</script>
</head><body><p>AtlasFigures has moved. Continue to <a href="${TARGET}${path}">${TARGET}${path}</a>.</p></body></html>
`;
// unknown addresses: strip the /atlasfigures base and send the rest of the path to the new domain
const notFound = `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AtlasFigures has moved to atlasfigures.com</title>
<meta name="robots" content="noindex, follow">
<script>var p = location.pathname.replace(/^${BASE.replace('/', '\\/')}/, '') || '/'; location.replace(${JSON.stringify(TARGET)} + p + location.search + location.hash);</script>
</head><body><p>AtlasFigures has moved to <a href="${TARGET}/">${TARGET}</a>.</p></body></html>
`;

if (existsSync(OUT)) rmSync(OUT, { recursive: true });
let n = 0;
(function walk(d) {
  for (const f of readdirSync(d)) {
    const p = join(d, f);
    if (statSync(p).isDirectory()) { walk(p); continue; }
    const rel = p.slice(SRC.length);                 // e.g. /country/bangladesh/population/index.html
    const out = join(OUT, rel);
    mkdirSync(dirname(out), { recursive: true });
    if (f === 'index.html') { writeFileSync(out, page(rel.replace(/index\.html$/, ''))); n++; }
    else if (f === '404.html') writeFileSync(out, notFound);
    else if (/\.(csv|ics|json|webmanifest|png|svg|ico)$/.test(f)) copyFileSync(p, out); // downloads and icons keep working
  }
})(SRC);
writeFileSync(join(OUT, '404.html'), notFound);
// a service worker installed from the old address removes itself and its caches, so returning visitors reach the redirects
writeFileSync(join(OUT, 'sw.js'), `self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) await caches.delete(k);
  await self.registration.unregister();
  for (const c of await self.clients.matchAll({ type: 'window' })) c.navigate(c.url);
})()));
`);
writeFileSync(join(OUT, 'robots.txt'), `User-agent: *\nDisallow:\n\nSitemap: ${TARGET}/sitemap.xml\n`);
console.log(`✓ redirect site: ${n} pages → ${TARGET} in ${OUT}/`);
