#!/usr/bin/env python3
"""Full SEO + guide audit of a built AtlasFigures site (SEO guide §9; first run 30 Nov 2026).

Build the launch state first, then audit it:
  SITE_URL=https://atlasfigures.com SITE_BASE=/ PUBLIC_INDEXABLE=true npx astro build
  python3 scripts/tools/seo-audit.py dist https://atlasfigures.com
Prints a summary and every issue group; writes /tmp/seo_audit.json. Checks title/description length and duplicates,
canonical, robots, one H1, heading skips, JSON-LD validity and required types per page type, banned schema, ISO dates,
dateModified = sitemap lastmod, closed FAQ/Sources, Report an error, live-counter label, images, internal links,
orphans, click depth from home, sitemap coverage, thin pages, og:image. (scripts/check-seo.mjs enforces the hard
rules on every build; this script is the wider periodic audit.)"""
import json, os, re, sys, collections, html
from urllib.parse import urlparse

DIST, ORIGIN = sys.argv[1], sys.argv[2].rstrip('/')

pages = {}
for root, _, files in os.walk(DIST):
    for f in files:
        if f == 'index.html':
            p = os.path.join(root, f)
            url = '/' + os.path.relpath(root, DIST).replace(os.sep, '/') + '/'
            url = '/' if url == '/./' else url
            pages[url] = open(p, encoding='utf-8').read()

def strip(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

def ptype(u):
    if u == '/': return 'home'
    if u in ('/population/', '/economy/', '/rankings/', '/country/', '/time/'): return 'hub'
    if re.match(r'^/country/[^/]+/$', u): return 'country-hub'
    if re.match(r'^/country/[^/]+/[^/]+/$', u): return 'country-topic'
    if u == '/population/world/': return 'world'
    if u.startswith('/rankings/'): return 'ranking'
    if u == '/time/converter/': return 'tool'
    if re.match(r'^/time/[^/]+-to-[^/]+/$', u): return 'time-pair'
    if u.startswith('/time/'): return 'time-city'
    if u.startswith('/holidays/') or u.startswith('/countdown/'): return 'holiday'
    if u in ('/more/',): return 'app'
    return 'info'

REQ = {
    'country-topic': {'Article', 'Dataset', 'FAQPage', 'BreadcrumbList'},
    'world': {'Article', 'BreadcrumbList'},
    'ranking': {'Article', 'ItemList', 'BreadcrumbList'},
    'hub': {'CollectionPage', 'ItemList', 'BreadcrumbList'},
    'time-city': {'WebPage', 'BreadcrumbList'},
    'time-pair': {'WebPage', 'BreadcrumbList'},
    'holiday': {'WebPage', 'BreadcrumbList'},
    'home': {'WebSite', 'Organization'},
}

issues = collections.defaultdict(list)   # code -> [(url, detail)]
def add(code, url, detail=''): issues[code].append((url, detail))

titles, descs, h1s = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
links_in = collections.defaultdict(set)
outlinks = {}
info = {}

sitemap = open(os.path.join(DIST, 'sitemap.xml')).read()
sm = dict(re.findall(r'<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?', sitemap))
sm_paths = {urlparse(k).path: v for k, v in sm.items()}

def types_in(node, out):
    if isinstance(node, dict):
        t = node.get('@type')
        if isinstance(t, list): out.update(t)
        elif t: out.add(t)
        for v in node.values(): types_in(v, out)
    elif isinstance(node, list):
        for v in node: types_in(v, out)

def find_key(node, key, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key: out.append(v)
            find_key(v, key, out)
    elif isinstance(node, list):
        for v in node: find_key(v, key, out)

for u, h in sorted(pages.items()):
    t = ptype(u)
    head = h[:h.find('</head>')]
    body = h[h.find('<body'):]
    robots = re.search(r'<meta name="robots" content="([^"]+)"', head)
    robots = robots.group(1) if robots else ''
    noindex = 'noindex' in robots
    info[u] = {'type': t, 'noindex': noindex}
    # title / description
    m = re.search(r'<title>(.*?)</title>', head, re.S)
    title = html.unescape(m.group(1).strip()) if m else ''
    m = re.search(r'<meta name="description" content="([^"]*)"', head)
    desc = html.unescape(m.group(1)) if m else ''
    if not title: add('title-missing', u)
    elif len(title) > 65: add('title-long', u, f'{len(title)}: {title}')
    elif len(title) < 25: add('title-short', u, f'{len(title)}: {title}')
    if not desc: add('desc-missing', u)
    elif len(desc) > 165: add('desc-long', u, f'{len(desc)}')
    elif len(desc) < 70: add('desc-short', u, f'{len(desc)}: {desc}')
    if not noindex:
        titles[title].append(u); descs[desc].append(u)
    # canonical
    m = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    can = m.group(1) if m else ''
    if not can: add('canonical-missing', u)
    elif can != ORIGIN + u: add('canonical-not-self', u, can)
    if 'nosnippet' in robots or 'max-snippet' in robots: add('nosnippet', u, robots)
    # html lang, viewport
    if '<html lang="en"' not in h[:200]: add('lang-missing', u)
    # H1
    hs1 = re.findall(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    if len(hs1) != 1: add('h1-count', u, str(len(hs1)))
    if hs1 and not noindex: h1s[strip(hs1[0])].append(u)
    # heading order (skips)
    levels = [int(x) for x in re.findall(r'<h([1-6])[\s>]', body)]
    prev = 0
    for lv in levels:
        if prev and lv > prev + 1: add('heading-skip', u, f'h{prev}->h{lv}'); break
        prev = lv
    # JSON-LD
    lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    types, graph = set(), []
    for ld in lds:
        try:
            d = json.loads(ld); graph.append(d); types_in(d, types)
        except Exception as e:
            add('jsonld-invalid', u, str(e)[:80])
    if not lds and t != 'app': add('jsonld-missing', u)
    need = REQ.get(t, set())
    miss = need - types
    if miss: add('schema-missing-type', u, f'{t}: missing {sorted(miss)}')
    if 'Event' in types: add('schema-event', u)
    for bad in ('HowTo', 'Review', 'AggregateRating', 'ClaimReview'):
        if bad in types: add('schema-banned', u, bad)
    dates = []
    for k in ('datePublished', 'dateModified'):
        vals = []; find_key(graph, k, vals)
        for v in vals:
            if not re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$', str(v)): add('date-format', u, f'{k}={v}')
        dates.append(vals)
    dm = dates[1][0][:10] if dates[1] else None
    info[u]['dateModified'] = dm
    # FAQ open / sources
    for d in re.findall(r'<details([^>]*)>', body):
        if re.search(r'\bopen\b', d): add('details-open', u, d.strip()[:60])
    has_sources = bool(re.search(r'<details[^>]*>\s*<summary[^>]*>[^<]*(Sources|sources)', body)) or 'class="sources' in body
    content_types = ('country-topic', 'world', 'ranking', 'time-city', 'time-pair', 'holiday', 'tool', 'country-hub')
    if t in content_types and not has_sources: add('sources-missing', u)
    if t in content_types and 'Report an error' not in body: add('report-error-missing', u)
    # visible Updated date vs dateModified vs sitemap
    vis = re.search(r'Updated[^<]{0,20}<time[^>]*datetime="([0-9-]+)', body) or re.search(r'Updated:?\s*(?:<[^>]+>\s*)*(\d{1,2} [A-Z][a-z]+ \d{4})', body)
    smv = sm_paths.get(u)
    if not noindex:
        if u not in sm_paths: add('sitemap-missing', u)
        if dm and smv and dm != smv: add('lastmod-mismatch', u, f'dateModified {dm} vs sitemap {smv}')
    elif u in sm_paths: add('sitemap-has-noindex', u)
    # live counter label
    if 'live-counter' in body or 'class="lc' in body:
        if 'Estimate based on UN projections' not in body: add('counter-label-missing', u)
    # images
    for img in re.findall(r'<img\b[^>]*>', body):
        if not re.search(r'\balt=', img): add('img-alt-missing', u, img[:80])
        if not (re.search(r'\bwidth=', img) and re.search(r'\bheight=', img)): add('img-size-missing', u, img[:80])
    # links
    hrefs = set()
    for href in re.findall(r'<a\b[^>]*href="([^"#?]*)', body):
        if href.startswith(ORIGIN): href = href[len(ORIGIN):]
        if href.startswith('/') and not href.startswith('//'):
            if not re.search(r'\.[a-z0-9]+$', href) and not href.endswith('/'): href += '/'
            hrefs.add(href)
        if href.startswith('http://'): add('http-link', u, href)
    outlinks[u] = hrefs
    for x in hrefs:
        if x != u: links_in[x].add(u)
    # thin content: words in <main>
    mm = re.search(r'<main[^>]*>(.*?)</main>', body, re.S)
    words = len(strip(re.sub(r'<(script|style|svg|nav)[^>]*>.*?</\1>', ' ', mm.group(1) if mm else body, flags=re.S)).split())
    info[u]['words'] = words
    if not noindex and t not in ('tool', 'app') and words < 300: add('thin', u, f'{words} words')
    # og
    if not noindex and '<meta property="og:image"' not in head: add('og-image-missing', u)

# duplicates
for k, d in (('dup-title', titles), ('dup-desc', descs), ('dup-h1', h1s)):
    for v, us in d.items():
        if len(us) > 1: add(k, us[0], f'{len(us)} pages: {v[:70]} :: ' + ', '.join(us[:5]))

# orphans & click depth
from collections import deque
depth = {'/': 0}; q = deque(['/'])
while q:
    x = q.popleft()
    for y in outlinks.get(x, ()):
        if y in pages and y not in depth:
            depth[y] = depth[x] + 1; q.append(y)
for u in pages:
    if info[u]['noindex']: continue
    if u not in depth: add('unreachable-from-home', u)
    elif depth[u] > 3: add('deep', u, f'depth {depth[u]}')
    if u != '/' and not (links_in[u] - {u}): add('orphan', u)
# broken internal links
for u, hs in outlinks.items():
    for x in hs:
        if x.startswith('/') and not re.search(r'\.[a-z0-9]+$', x) and x not in pages:
            add('broken-link', u, x)
# sitemap entries not built
for p in sm_paths:
    if p not in pages: add('sitemap-404', p)

types = collections.Counter(i['type'] for i in info.values())
summary = {
    'pages': len(pages), 'by_type': types, 'indexable': sum(not i['noindex'] for i in info.values()),
    'sitemap_urls': len(sm_paths), 'max_depth': max(depth.values()),
    'depth_hist': collections.Counter(depth.values()),
}
print(json.dumps({k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in summary.items()}, indent=1))
for code in sorted(issues):
    v = issues[code]
    print(f'\n## {code}: {len(v)}')
    for u, d in v[:8]: print(f'  {u}  {d}')
json.dump({'summary': {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in summary.items()},
           'issues': {k: v for k, v in issues.items()}, 'info': info}, open('/tmp/seo_audit.json', 'w'), indent=1, default=str)
