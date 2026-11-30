// Search-result length rules (SEO guide §1; audit 30 Nov 2026).
// Pages keep writing their own title and description; Base.astro passes them through
// these two functions so what reaches <title> and <meta name="description"> fits the
// space Google shows. Nothing is added or reworded — only whole trailing parts are
// dropped — so every claim left in the result was already checked on the page.
// scripts/check-seo.mjs fails the build when a page still ends up too long.

export const BRAND = ' | AtlasFigures';
export const TITLE_MAX = 60;       // target (guide: ≤ ~60)
export const TITLE_HARD_MAX = 65;  // build fails above this
export const DESC_MAX = 160;       // target
export const DESC_HARD_MAX = 165;  // build fails above this

/** Drop the brand, then trailing comma-separated parts after the first ": ", until the title fits. */
export function seoTitle(title: string): string {
  if (title.length <= TITLE_MAX) return title;
  let core = title.endsWith(BRAND) ? title.slice(0, -BRAND.length) : title;
  if (core.length <= TITLE_MAX) return core;
  const i = core.indexOf(': ');
  if (i < 0) return core;
  const head = core.slice(0, i);
  const parts = core.slice(i + 2).split(/, |; /);
  const seps = core.slice(i + 2).match(/, |; /g) ?? [];
  const join = (n: number) => parts.slice(0, n).map((x, k) => (k ? seps[k - 1] : '') + x).join('');
  // keep the page's own words: if the first part is only a figure ("35.7 Million"), keep the part after it too
  const minParts = /^[$€£]?[\d.,]+\s*(%|[MBT]|Million|Billion|Trillion)?$/i.test(parts[0]) && parts.length > 1 ? 2 : 1;
  let n = parts.length;
  while (n > minParts && `${head}: ${join(n)}`.length > TITLE_MAX) n--;
  core = `${head}: ${join(n)}`;
  // a list cut down to one item must not end on "and …" leftovers
  return core.replace(/,? (and|or)$/, '');
}

/** Cut a sentence at its last clause break (", " / "; " / " — ") that fits in `room`, ending with a full stop. */
function clauseCut(sentence: string, room: number, min: number): string {
  const cut = Math.max(...[', ', '; ', ' — ', ': '].map((b) => sentence.lastIndexOf(b, room - 1)));
  if (cut < min) return '';
  return sentence.slice(0, cut).replace(/,? (and|or|with|while|but|as|so)$/, '').replace(/[,;:]$/, '') + '.';
}

/** Keep whole sentences while they fit; fill a short result with the next sentence cut at a clause break. */
export function seoDescription(desc: string): string {
  const d = desc.replace(/\s+/g, ' ').trim();
  if (d.length <= DESC_MAX) return d;
  // sentence ends: . ! ? followed by a space and a capital, digit or quote — never the point inside "2.1" or "$1.5"
  const sentences = d.split(/(?<=[.!?])\s+(?=[A-Z0-9"'(“‘$€£])/).map((s) => s.trim()).filter(Boolean);
  let out = '';
  let k = 0;
  for (; k < sentences.length; k++) {
    const next = out ? `${out} ${sentences[k]}` : sentences[k];
    if (next.length > DESC_MAX) break;
    out = next;
  }
  if (!out) return clauseCut(sentences[0], DESC_MAX, 45) || sentences[0];
  if (out.length < 110 && k < sentences.length) {
    const part = clauseCut(sentences[k], DESC_MAX - out.length - 1, 30);
    if (part) out = `${out} ${part}`;
  }
  return out;
}
