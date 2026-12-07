// Static preview of the hexagon world map for the home page teaser (task 201): plain country colours, no figures,
// one path per colour so the file stays small. Built from the same grid as /map/ (src/lib/hexmap.ts).
import { hexWorld, PLAIN, UNLISTED } from '../lib/hexmap';

export function GET() {
  const hw = hexWorld();
  const groups = PLAIN.map((color, i) => ({ color, d: hw.places.filter((p) => p.path && p.plain === i).map((p) => p.path).join('') })).filter((g) => g.d);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${hw.W} ${hw.H}" width="${hw.W}" height="${hw.H}">`
    + `<defs><pattern id="s" width="14" height="24" patternUnits="userSpaceOnUse"><path d="M7 0L14 4V12L7 16L0 12V4ZM7 16V24" fill="none" stroke="#b9d4e1"/></pattern></defs>`
    + `<rect width="100%" height="100%" fill="#cfe4ee"/><rect width="100%" height="100%" fill="url(#s)"/>`
    + `<g stroke="#fff" stroke-opacity=".6" stroke-width="1.1">`
    + (hw.unlisted ? `<path fill="${UNLISTED}" d="${hw.unlisted}"/>` : '')
    + groups.map((g) => `<path fill="${g.color}" d="${g.d}"/>`).join('')
    + `</g><path fill="none" stroke="#4b5d6b" stroke-opacity=".75" stroke-width="1.5" stroke-linecap="round" d="${hw.borders}"/></svg>`;
  return new Response(svg, { headers: { 'Content-Type': 'image/svg+xml; charset=utf-8' } });
}
