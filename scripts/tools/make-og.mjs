// Share images (og:image) per site section, 1200×630 (SEO audit 30 Nov 2026, #8).
// Run by hand when the wording or design changes: node scripts/tools/make-og.mjs  → public/og/<section>.png
// Needs Playwright + Chrome (the screenshot tool used for the owner's review screenshots).
import { chromium } from '/opt/npm-tools/node_modules/playwright-core/index.mjs';
import { readFileSync } from 'node:fs';
const font = readFileSync(new URL('../../node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2', import.meta.url)).toString('base64');
const S = {
  home: ['Every country, told on its own terms', 'Population, economy, rankings and time — every figure sourced'],
  population: ['Population of every country', 'UN figures from 1950 with projections to 2100'],
  economy: ['Economies of the world', 'GDP, income, prices, jobs and trade — World Bank data'],
  rankings: ['Countries ranked', 'Maps, tables and downloadable data on dozens of measures'],
  time: ['World clock and time zones', 'Local time, sunrise, time differences and holidays'],
  about: ['Sourced, checked, explained', 'How AtlasFigures builds every figure from the original data'],
};
const contours = Array.from({ length: 9 }, (_, i) => `<ellipse cx="1010" cy="120" rx="${120 + i * 70}" ry="${80 + i * 52}" fill="none" stroke="rgba(255,255,255,${0.16 - i * 0.012})" stroke-width="2"/>`).join('');
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome' });
const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
for (const [key, [title, sub]] of Object.entries(S)) {
  await p.setContent(`<html><head><style>
    @font-face { font-family: SG; src: url(data:font/woff2;base64,${font}) format('woff2'); font-weight: 100 900; }
    body { margin: 0; width: 1200px; height: 630px; font-family: SG, sans-serif; background: #123b5a; color: #fff; position: relative; overflow: hidden; }
    svg { position: absolute; inset: 0; }
    .wrap { position: absolute; left: 80px; top: 80px; right: 120px; }
    .logo { display: flex; align-items: center; gap: 16px; font-size: 38px; font-weight: 800; letter-spacing: -.5px; }
    .dot { width: 46px; height: 46px; border-radius: 50%; border: 4px solid #fff; display: grid; place-items: center; }
    .dot i { width: 18px; height: 18px; border-radius: 50%; background: #2e7d5b; display: block; }
    h1 { font-size: 76px; line-height: 1.04; margin: 120px 0 26px; letter-spacing: -1.5px; font-weight: 800; max-width: 900px; }
    p { font-size: 34px; margin: 0; color: #d9e8ee; font-weight: 500; max-width: 900px; }
    .bar { position: absolute; left: 0; right: 0; bottom: 0; height: 14px; background: linear-gradient(90deg, #2e7d5b, #d9e8ee); }
  </style></head><body><svg width="1200" height="630">${contours}</svg>
  <div class="wrap"><div class="logo"><span class="dot"><i></i></span>AtlasFigures</div><h1>${title}</h1><p>${sub}</p></div><div class="bar"></div></body></html>`);
  await p.waitForTimeout(150);
  await p.screenshot({ path: `public/og/${key}.png` });
}
await b.close();
console.log('wrote', Object.keys(S).length, 'images to public/og/');
