# Independent check of the task 178 pages: hub (/country/<slug>/) and health page (/country/<slug>/health/) for
# Ecuador, Cambodia, Zimbabwe, Guinea, Benin, Rwanda, Burundi, Bolivia, South Sudan and Tunisia.
# Reads the ORIGINAL UN WPP / WUP, World Bank, Ember and Global Carbon Project files (never src/data/wpp, src/data/wdi,
# src/data/energy or the profiles) and the built pages in dist/. Checks:
#   1. every World Bank, UN and energy statistic row on every page (value, year, world rank) against the original files;
#   2. every cell of the yearly health tables against the original World Bank files;
#   3. every number in the JSON-LD (headline, descriptions, FAQ) appears on the page;
#   4. the claims each page makes in its text, recomputed from the original files, including the data gaps it names;
#   5. no world rank quoted in the text is shared with another country (ties would make the place arbitrary).
# Country facts are compared with their originals by check-facts and the hand checks by check-country-pages.
#   python3 scripts/verify/batch-178.py   (after npm run build)
import sys, re, html, json, csv
sys.path.insert(0, 'scripts/verify')
from _wdi import wdi, ECON, claim, report, ordn, page_text
import _wdi
import _un as U

COUNTRIES = [('ecuador', 'ECU'), ('cambodia', 'KHM'), ('zimbabwe', 'ZWE'), ('guinea', 'GIN'), ('benin', 'BEN'),
             ('rwanda', 'RWA'), ('burundi', 'BDI'), ('bolivia', 'BOL'), ('south-sudan', 'SSD'), ('tunisia', 'TUN')]
Y = 2026

cat = {}
for sec in json.load(open('src/data/profile-stats.json'))['sections']:
    for st in sec['stats']:
        if 'id' in st and not st.get('planned'): cat[f"{sec['id']}.{st['id']}"] = st
code_of = dict((k, c) for c, k in re.findall(r"'([A-Z0-9.]+)': \{ key: '(\w+)'", open('scripts/build-wdi.mjs').read()))
_cache = {}
def W(key):
    c = code_of[key]
    if c not in _cache: _cache[c] = wdi(c)
    return _cache[c]
def V(key, iso, y): return W(key)[iso][y]
def S(key, iso): return W(key).get(iso, {})

from decimal import Decimal, ROUND_HALF_UP
def hu(v, d):  # round half up on the exact binary value, like JavaScript's toFixed / Math.round here
    return Decimal(v).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
fmt = {
    'int': lambda v: f"{hu(v, 0):,}", 'pct': lambda v: f"{hu(v, 1)}%".replace('-0.0%', '0.0%'), 'dec1': lambda v: f"{hu(v, 1)}", 'dec2': lambda v: f"{hu(v, 2)}",
    'usd': _wdi.usd, 'usdWhole': lambda v: f"${round(v):,}", 'intd': lambda v: f"Int${round(v):,}",
}
UNLIST = {k for k in U.raw if k != 'WORLD'}

# ---- energy originals (Ember, Global Carbon Project), read here independently --------------------------------
EN = {}   # key -> iso -> year -> value
EMBER = {'Total generation': ('gen', None), 'Renewables': (None, 'renShare'), 'Wind and solar': (None, 'wsShare'), 'Fossil': (None, 'fossilShare'), 'Hydro': (None, 'hydroShare')}
for r in csv.DictReader(open('data/raw/energy/ember-yearly-electricity-global.csv', encoding='utf-8')):
    m = EMBER.get(r['Electricity source'])
    if not m or r['Area type'] != 'Country or economy' or r['ISO 3 code'] not in UNLIST: continue
    for k, col in ((m[0], 'Generation (TWh)'), (m[1], 'Share of generation (%)')):
        if k and r[col] not in ('', None): EN.setdefault(k, {}).setdefault(r['ISO 3 code'], {})[int(r['Year'])] = float(r[col])
for r in csv.DictReader(open('data/raw/energy/GCB2026v11_MtCO2_flat.csv', encoding='utf-8')):
    iso = 'XKX' if r['ISO 3166-1 alpha-3'] == 'KSV' else r['ISO 3166-1 alpha-3']
    if iso not in UNLIST: continue
    if r['Total'] not in ('', None): EN.setdefault('co2', {}).setdefault(iso, {})[int(r['Year'])] = float(r['Total'])
    if r['Per Capita'] not in ('', None) and float(r['Per Capita']): EN.setdefault('co2pc', {}).setdefault(iso, {})[int(r['Year'])] = float(r['Per Capita'])
def en_rank(key, iso, low=False):
    y = max(EN[key][iso]); vals = {k: s[y] for k, s in EN[key].items() if y in s}
    order = sorted(vals.items(), key=lambda kv: ((kv[1] if low else -kv[1]), kv[0]))
    return [k for k, _ in order].index(iso) + 1, len(order), vals

def rank_wdi(key, iso, year, low, since=None):
    src = W(key); s0 = since or year - 5
    vals = {k: v[max(y for y in v if y >= s0)] for k, v in src.items() if k in ECON and any(y >= s0 for y in v)}
    order = sorted(vals.items(), key=lambda kv: ((kv[1] if low else -kv[1]), kv[0]))
    if iso not in vals: return None, len(order)
    return [k for k, _ in order].index(iso) + 1, len(order)

UNCOL = {'growthRatePct': ('PopGrowthRate', 1), 'densityPerKm2': ('PopDensity', 1), 'medianAge': ('MedianAgePop', 1),
         'fertility': ('TFR', 1), 'lifeExpectancy': ('LEx', 1), 'births': ('Births', 1000), 'deaths': ('Deaths', 1000), 'netMigrants': ('NetMigrations', 1000)}
def un_value(key, iso):
    if key == 'population': return U.P(iso, Y)
    if key == 'urbanPct': return float(U.urban(iso)[Y])
    col, k = UNCOL[key]; return U.f(iso, Y, col) * k
def un_rank(key, iso, low):
    col = 'TPopulation1July' if key == 'population' else 'PopDensity'
    vals = {k: float(v[Y][col]) for k, v in U.raw.items() if k != 'WORLD' and Y in v and v[Y][col]}
    order = sorted(vals.items(), key=lambda kv: ((kv[1] if low else -kv[1]), kv[0]))
    return [k for k, _ in order].index(iso) + 1, len(order)

def ld_text(p):
    out = []
    for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', p, re.S):
        for n in json.loads(html.unescape(s)).get('@graph', []):
            if n['@type'] in ('Article', 'Dataset'): out += [n.get('headline', ''), n.get('name', ''), n.get('description', '')]
            if n['@type'] == 'FAQPage': out += [x for q in n['mainEntity'] for x in (q['name'], q['acceptedAnswer']['text'])]
    return out

counts = {'wdi rows': 0, 'un rows': 0, 'energy rows': 0, 'other rows': 0, 'table cells': 0, 'json-ld numbers': 0, 'claims': 0, 'untied ranks': 0}
def rows_check(slug, iso, p):
    for m in re.finditer(r'<tr data-stat="([\w.]+)"[^>]*>(.*?)</tr>', p, re.S):
        sid, body = m.group(1), m.group(2)
        cells = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td class="(?:sl-v|sl-y|sl-r)"[^>]*>(.*?)</td>', body, re.S)]
        val = html.unescape(re.sub(r'<[^>]+>', '', re.search(r'data-value[^>]*>(.*?)</span>', body, re.S).group(1))).strip()
        year, rk = (cells[1], cells[2]) if len(cells) >= 3 else ('', '')
        st = cat.get(sid)
        if st and st['src'] == 'wdi':
            s = S(st['key'], iso); y = max(s)
            claim(slug, f'{sid} year {year} = latest {y}', str(y) == year and y >= 2000)
            claim(slug, f'{sid} value {val} = {fmt[st["fmt"]](s[y])}', val == fmt[st['fmt']](s[y]))
            if st.get('rank'):
                r, n = rank_wdi(st['key'], iso, y, st['rank'] == 'low', st.get('since'))
                want = f"{ordn(r)} {'lowest' if st['rank'] == 'low' else 'highest'} of {n}" if r else ''
                claim(slug, f'{sid} rank {rk!r} = {want!r}', rk == want)
            counts['wdi rows'] += 1
        elif st and st['src'] == 'wpp':
            v = un_value(st['key'], iso)
            claim(slug, f'{sid} value {val} = {fmt[st["fmt"]](v)}', val == fmt[st['fmt']](v))
            if st.get('rank'):
                r, n = un_rank(st['key'], iso, st['rank'] == 'low')
                claim(slug, f'{sid} rank', rk == f"{ordn(r)} {'lowest' if st['rank'] == 'low' else 'highest'} of {n}")
            counts['un rows'] += 1
        elif st and st['src'] == 'energy':
            s = EN[st['key']][iso]; y = max(s)
            claim(slug, f'{sid} year {year} = {y}', year == str(y))
            claim(slug, f'{sid} value {val} = {fmt[st["fmt"]](s[y])}', val == fmt[st['fmt']](s[y]))
            r, n, _ = en_rank(st['key'], iso, st['rank'] == 'low')
            claim(slug, f'{sid} rank {rk!r}', rk == f"{ordn(r)} {'lowest' if st['rank'] == 'low' else 'highest'} of {n}")
            counts['energy rows'] += 1
        else:
            counts['other rows'] += 1

HCOL = {'u5': ('under5Mortality', 1), 'infant': ('infantMortality', 1), 'neonatal': ('neonatalMortality', 1), 'maternal': ('maternalMortality', 0),
        'measles': ('measlesVaccPct', 0), 'healthGdp': ('healthSpendPctGdp', 1), 'oop': ('outOfPocketPct', 1)}
def table_check(slug, iso, p):
    for m in re.finditer(r'<tr[^>]*data-year="(\d+)"[^>]*>(.*?)</tr>', p, re.S):
        y = int(m.group(1))
        for col, cell in re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', m.group(2), re.S):
            key, d = HCOL[col]; s = S(key, iso)
            want = f"{s[y]:,.{d}f}" if y in s else '–'
            claim(slug, f'table {y} {col} {cell!r} = {want!r}', html.unescape(cell).strip() == want)
            counts['table cells'] += 1

def ld_check(slug, p, t):
    for txt in ld_text(p):
        for num in re.findall(r'\d[\d,]*(?:\.\d+)?', txt):
            claim(slug, f'JSON-LD number {num!r} on page', num in t); counts['json-ld numbers'] += 1

pages = {}
for slug, iso in COUNTRIES:
    kinds = (('hub', f'dist/country/{slug}/index.html'), ('health', f'dist/country/{slug}/health/index.html'))
    for kind, path in kinds:
        p, t = page_text(path); pages[(slug, kind)] = t
        rows_check(f'{slug}/{kind}', iso, p); ld_check(f'{slug}/{kind}', p, t)
        if kind == 'health': table_check(f'{slug}/{kind}', iso, p)

# ---------------- claims in the text, recomputed ----------------
def C(slug, what, ok): claim(slug, what, ok); counts['claims'] += 1
since_of = {st['key']: st.get('since') for st in cat.values() if st['src'] == 'wdi'}
rank_by = {st['key']: st.get('rank') for st in cat.values() if st['src'] == 'wdi'}
R = lambda key, iso, low=False: rank_wdi(key, iso, max(S(key, iso)), low, since_of.get(key))
def top(key, iso):
    if rank_by.get(key) == 'low': r, n = R(key, iso, True); return n - r + 1
    return R(key, iso)[0]
def bottom(key, iso):
    if rank_by.get(key) == 'low': return R(key, iso, True)[0]
    r, n = R(key, iso); return n - r + 1
def untied(key, iso):   # no other economy shares the value the rank is computed on
    y = max(S(key, iso)); s0 = since_of.get(key) or y - 5
    vals = {k: v[max(yy for yy in v if yy >= s0)] for k, v in W(key).items() if k in ECON and any(yy >= s0 for yy in v)}
    counts['untied ranks'] += 1
    return sum(1 for k, x in vals.items() if x == vals[iso]) == 1
def etop(key, iso):
    r, n, vals = en_rank(key, iso); counts['untied ranks'] += 1
    return r if sum(1 for x in vals.values() if x == vals[iso]) == 1 else None
L = lambda key, iso: S(key, iso)[max(S(key, iso))]
LY = lambda key, iso: max(S(key, iso))
EL = lambda key, iso: EN[key][iso][max(EN[key][iso])]
B = lambda k: U.K(k, Y, 'Births'); D = lambda k: U.K(k, Y, 'Deaths'); NM = lambda k: U.K(k, Y, 'NetMigrations')
GR = lambda k: U.f(k, Y, 'PopGrowthRate')
urb = lambda k: float(U.urban(k)[Y])
def mx(d): return max(d, key=lambda y: (d[y], -y))
def mn(d): return min(d, key=lambda y: (d[y], y))
def s_from(key, iso, y0): return [v for y, v in sorted(S(key, iso).items()) if y >= y0]
def rising(vals): return all(b > a for a, b in zip(vals, vals[1:]))
def falling(vals): return all(b < a for a, b in zip(vals, vals[1:]))
dens_rank = lambda iso, low=False: un_rank('densityPerKm2', iso, low)[0]

def T(*keys_iso):
    return all(untied(k, i) for k, i in keys_iso)

def ebot(key, iso):   # place counted from the lowest value, None if tied
    r, n, vals = en_rank(key, iso, True); counts['untied ranks'] += 1
    return r if sum(1 for x in vals.values() if x == vals[iso]) == 1 else None
UNC = {'fertility': 'TFR', 'medianAge': 'MedianAgePop', 'lifeExp': 'LEx', 'growth': 'PopGrowthRate'}
def un_count(key, iso, higher):   # how many countries or areas have a higher (or lower) value in Y
    col = UNC[key]; me = U.f(iso, Y, col)
    return sum(1 for k in UNLIST if Y in U.raw[k] and ((U.f(k, Y, col) > me) if higher else (U.f(k, Y, col) < me)))
P = lambda key, iso, y: S(key, iso)[y]
first = lambda key, iso: min(S(key, iso))
def years_eq(key, iso, v): return [y for y, x in sorted(S(key, iso).items()) if x == v]


# helpers for "since" claims (same rules as src/lib/claims.ts, written again here)
def hs(key, iso, y):   # latest earlier year with a value >= the value in y; None = record high
    d = S(key, iso); v = d[y]; prev = [x for x in sorted(d) if x < y and d[x] >= v]; return prev[-1] if prev else None
def ls(key, iso, y):   # latest earlier year with a value <= the value in y; None = record low
    d = S(key, iso); v = d[y]; prev = [x for x in sorted(d) if x < y and d[x] <= v]; return prev[-1] if prev else None
def above_since(key, iso, t):
    s = sorted(S(key, iso).items())
    if not s or s[-1][1] <= t: return None
    i = len(s) - 1
    while i > 0 and s[i - 1][1] > t: i -= 1
    return s[i][0]
def only_min(key, iso): d = S(key, iso); return list(d.values()).count(min(d.values())) == 1 and mn(d) == LY(key, iso)
def only_max(key, iso): d = S(key, iso); return list(d.values()).count(max(d.values())) == 1 and mx(d) == LY(key, iso)
def ratio(key, iso, y0): return L(key, iso) / P(key, iso, y0)
def nonincreasing(vals): return all(b <= a for a, b in zip(vals, vals[1:]))
TFR = lambda k: U.f(k, Y, 'TFR')
missing = lambda key, iso: not S(key, iso)

# Ecuador
h = S('homicideRate', 'ECU'); ms = S('measlesVaccPct', 'ECU'); tb = S('tbIncidence', 'ECU')
C('ecuador', 'hydro 7th; renewables > 75 same year; wind and solar 8th lowest', etop('hydroShare', 'ECU') == 7 and EL('renShare', 'ECU') > 75 and max(EN['renShare']['ECU']) == max(EN['hydroShare']['ECU']) and ebot('wsShare', 'ECU') == 8)
C('ecuador', 'homicide 5th, low 2017 and up every year since, 5.8-5.9x 2020 (2023)', top('homicideRate', 'ECU') == 5 and mn(h) == 2017 and rising(s_from('homicideRate', 'ECU', 2017)) and LY('homicideRate', 'ECU') == 2023 and 5.8 < L('homicideRate', 'ECU') / h[2020] < 5.9 and T(('homicideRate', 'ECU'),))
C('ecuador', 'Gini 7th; national poverty 20-25 in the same year', top('gini', 'ECU') == 7 and 20 < L('povertyNationalPct', 'ECU') < 25 and LY('povertyNationalPct', 'ECU') == LY('gini', 'ECU') and T(('gini', 'ECU'),))
C('ecuador', 'remittances 30th, up every year since 2015, > 3x 2015 (2025)', top('remittances', 'ECU') == 30 and rising(s_from('remittances', 'ECU', 2015)) and ratio('remittances', 'ECU', 2015) > 3 and LY('remittances', 'ECU') == 2025 and T(('remittances', 'ECU'),))
C('ecuador', 'women MPs 14th; external debt 25th, > 50% of GNI; 126 places with higher fertility, below 2', top('womenParliamentPct', 'ECU') == 14 and top('externalDebt', 'ECU') == 25 and L('externalDebtPctGni', 'ECU') > 50 and un_count('fertility', 'ECU', True) == 126 and TFR('ECU') < 2 and T(('womenParliamentPct', 'ECU'), ('externalDebt', 'ECU')))
C('ecuador/health', 'under-five down every year since 1960, 0.23-0.25 of 1990', first('under5Mortality', 'ECU') == 1960 and falling(list(S('under5Mortality', 'ECU').values())) and 0.23 < ratio('under5Mortality', 'ECU', 1990) < 0.25)
C('ecuador/health', 'measles at its 99 peak in 1999-2004 only, 25 points lower now; DPT lower', years_eq('measlesVaccPct', 'ECU', max(ms.values())) == list(range(1999, 2005)) and max(ms.values()) - L('measlesVaccPct', 'ECU') == 25 and L('dptVaccPct', 'ECU') < L('measlesVaccPct', 'ECU'))
C('ecuador/health', 'TB low 2020, up every year since (2024)', mn(tb) == 2020 and rising(s_from('tbIncidence', 'ECU', 2020)) and LY('tbIncidence', 'ECU') == 2024)
C('ecuador/health', 'spending per head record, > 10x 2000; out-of-pocket 0.49-0.50 of 2000', only_max('healthSpendPerCapita', 'ECU') and ratio('healthSpendPerCapita', 'ECU', 2000) > 10 and 0.49 < ratio('outOfPocketPct', 'ECU', 2000) < 0.5)
C('ecuador/health', 'stunting lowest of surveys since 1986 (2024); malaria peak 2001, < 0.1 now; road peak 2011; tobacco below 2000', only_min('stuntingPct', 'ECU') and LY('stuntingPct', 'ECU') == 2024 and first('stuntingPct', 'ECU') == 1986 and mx(S('malariaIncidence', 'ECU')) == 2001 and L('malariaIncidence', 'ECU') < 0.1 and mx(S('roadDeathsPer100k', 'ECU')) == 2011 and LY('roadDeathsPer100k', 'ECU') == 2019 and L('tobaccoPct', 'ECU') < P('tobaccoPct', 'ECU', 2000))

# Cambodia
C('cambodia', 'manufacturing 5th, record, 28-30; industry 10th', top('manufPctGdp', 'KHM') == 5 and only_max('manufPctGdp', 'KHM') and 28 < L('manufPctGdp', 'KHM') < 30 and top('industryPctGdp', 'KHM') == 10 and T(('manufPctGdp', 'KHM'), ('industryPctGdp', 'KHM')))
C('cambodia', 'women in labour force 7th, men 6th; unemployment 2nd lowest', top('lfpFemale', 'KHM') == 7 and top('lfpMale', 'KHM') == 6 and bottom('unemploymentPct', 'KHM') == 2 and T(('lfpFemale', 'KHM'), ('lfpMale', 'KHM'), ('unemploymentPct', 'KHM')))
C('cambodia', 'savings 11th; FDI share 20th', top('savingsPctGdp', 'KHM') == 11 and top('fdiPctGdp', 'KHM') == 20 and T(('savingsPctGdp', 'KHM'), ('fdiPctGdp', 'KHM')))
C('cambodia', 'protected land 16th; forest a little below it', top('protectedLandPct', 'KHM') == 16 and L('protectedLandPct', 'KHM') - 3 < L('forestPct', 'KHM') < L('protectedLandPct', 'KHM') and T(('protectedLandPct', 'KHM'),))
C('cambodia', 'revenue 18th lowest; education spending 18th lowest; accounts 20th lowest; fossil > 50, hydro > 25 (same year)', bottom('govRevenuePctGdp', 'KHM') == 18 and bottom('eduSpendPctGdp', 'KHM') == 18 and bottom('accountPct', 'KHM') == 20 and EL('fossilShare', 'KHM') > 50 and EL('hydroShare', 'KHM') > 25 and max(EN['fossilShare']['KHM']) == max(EN['renShare']['KHM']) and T(('govRevenuePctGdp', 'KHM'), ('eduSpendPctGdp', 'KHM'), ('accountPct', 'KHM')))
C('cambodia/health', 'under-five < 1/6 of 1990, down every year since 1996', L('under5Mortality', 'KHM') < P('under5Mortality', 'KHM', 1990) / 6 and falling(s_from('under5Mortality', 'KHM', 1996)))
C('cambodia/health', 'TB from 2000, down every year, 0.31-1/3 of 2000 (2024)', first('tbIncidence', 'KHM') == 2000 and falling(s_from('tbIncidence', 'KHM', 2000)) and 0.31 < ratio('tbIncidence', 'KHM', 2000) < 1 / 3 and LY('tbIncidence', 'KHM') == 2024)
C('cambodia/health', 'out-of-pocket 17th, low 2021', top('outOfPocketPct', 'KHM') == 17 and mn(S('outOfPocketPct', 'KHM')) == 2021 and untied('outOfPocketPct', 'KHM'))
C('cambodia/health', 'malaria lowest on record (2024), > 75 in 2000; tobacco < half 2000; undernourishment lowest (2024)', only_min('malariaIncidence', 'KHM') and LY('malariaIncidence', 'KHM') == 2024 and P('malariaIncidence', 'KHM', 2000) > 75 and L('tobaccoPct', 'KHM') < P('tobaccoPct', 'KHM', 2000) / 2 and only_min('undernourishedPct', 'KHM') and LY('undernourishedPct', 'KHM') == 2024)
C('cambodia/health', 'road deaths low 2012, up every year to 2019; stunting lowest since 1996 survey', mn(S('roadDeathsPer100k', 'KHM')) == 2012 and rising(s_from('roadDeathsPer100k', 'KHM', 2012)) and LY('roadDeathsPer100k', 'KHM') == 2019 and first('stuntingPct', 'KHM') == 1996 and mn(S('stuntingPct', 'KHM')) == LY('stuntingPct', 'KHM'))

# Zimbabwe
C('zimbabwe', 'inflation 4th, > 100 in 2022 (last); > 500 in 2020, > 250 in 2019, < 1 in 2017', top('inflationPct', 'ZWE') == 4 and LY('inflationPct', 'ZWE') == 2022 and L('inflationPct', 'ZWE') > 100 and P('inflationPct', 'ZWE', 2020) > 500 and P('inflationPct', 'ZWE', 2019) > 250 and P('inflationPct', 'ZWE', 2017) < 1 and T(('inflationPct', 'ZWE'),))
C('zimbabwe', 'growth 10th; contraction 2019 and 2020, growth every year since', top('gdpGrowthPct', 'ZWE') == 10 and P('gdpGrowthPct', 'ZWE', 2019) < 0 and P('gdpGrowthPct', 'ZWE', 2020) < 0 and all(v > 0 for v in s_from('gdpGrowthPct', 'ZWE', 2021)) and T(('gdpGrowthPct', 'ZWE'),))
C('zimbabwe', '$3 poverty 12th, 48-50', top('povertyExtremePct', 'ZWE') == 12 and 48 < L('povertyExtremePct', 'ZWE') < 50 and T(('povertyExtremePct', 'ZWE'),))
C('zimbabwe', 'literacy > 90 (2019), up from 1992 and 1982, the only earlier readings; tertiary 17th lowest (17 - 1 lower)', LY('literacyPct', 'ZWE') == 2019 and L('literacyPct', 'ZWE') > 90 and sorted(S('literacyPct', 'ZWE')) == [1982, 1992, 2019] and P('literacyPct', 'ZWE', 1982) < P('literacyPct', 'ZWE', 1992) < L('literacyPct', 'ZWE') and bottom('tertiaryEnrolPct', 'ZWE') == 17 and T(('literacyPct', 'ZWE'), ('tertiaryEnrolPct', 'ZWE')))
C('zimbabwe', 'basic water 19th lowest; basic sanitation 20th lowest; revenue 4th lowest; hydro > 50', bottom('basicWaterPct', 'ZWE') == 19 and bottom('basicSanitationPct', 'ZWE') == 20 and bottom('govRevenuePctGdp', 'ZWE') == 4 and EL('hydroShare', 'ZWE') > 50 and T(('basicWaterPct', 'ZWE'), ('basicSanitationPct', 'ZWE'), ('govRevenuePctGdp', 'ZWE')))
C('zimbabwe/health', 'newborn 5th, up every year since 2013, > 1.6x 1990 (2024)', top('neonatalMortality', 'ZWE') == 5 and rising(s_from('neonatalMortality', 'ZWE', 2013)) and L('neonatalMortality', 'ZWE') > 1.6 * P('neonatalMortality', 'ZWE', 1990) and LY('neonatalMortality', 'ZWE') == 2024 and T(('neonatalMortality', 'ZWE'),))
C('zimbabwe/health', 'infant 6th, above 1990; under-five 17th, low 2018, up every year since', top('infantMortality', 'ZWE') == 6 and L('infantMortality', 'ZWE') > P('infantMortality', 'ZWE', 1990) and top('under5Mortality', 'ZWE') == 17 and mn(S('under5Mortality', 'ZWE')) == 2018 and rising(s_from('under5Mortality', 'ZWE', 2018)) and T(('infantMortality', 'ZWE'), ('under5Mortality', 'ZWE')))
C('zimbabwe/health', 'road deaths 2nd (2019), up every year from 2012', top('roadDeathsPer100k', 'ZWE') == 2 and LY('roadDeathsPer100k', 'ZWE') == 2019 and rising(s_from('roadDeathsPer100k', 'ZWE', 2012)) and P('roadDeathsPer100k', 'ZWE', 2012) < P('roadDeathsPer100k', 'ZWE', 2011) and T(('roadDeathsPer100k', 'ZWE'),))
C('zimbabwe/health', 'diabetes lowest; health share 15th lowest; out-of-pocket < 11', bottom('diabetesPct', 'ZWE') == 1 and bottom('healthSpendPctGdp', 'ZWE') == 15 and L('outOfPocketPct', 'ZWE') < 11 and T(('diabetesPct', 'ZWE'), ('healthSpendPctGdp', 'ZWE')))
C('zimbabwe/health', 'malaria peak 2007, lowest now (2024); undernourishment peak 2015, down every year since (2024); nurses record (2022)', mx(S('malariaIncidence', 'ZWE')) == 2007 and mn(S('malariaIncidence', 'ZWE')) == LY('malariaIncidence', 'ZWE') == 2024 and mx(S('undernourishedPct', 'ZWE')) == 2015 and falling(s_from('undernourishedPct', 'ZWE', 2015)) and LY('undernourishedPct', 'ZWE') == 2024 and mx(S('nursesPer1000', 'ZWE')) == LY('nursesPer1000', 'ZWE') == 2022)

# Guinea
C('guinea', 'protected land 8th, > 40 (2025), < 31 in 2015', top('protectedLandPct', 'GIN') == 8 and LY('protectedLandPct', 'GIN') == 2025 and P('protectedLandPct', 'GIN', 2015) < 31 and L('protectedLandPct', 'GIN') > 40 and T(('protectedLandPct', 'GIN'),))
C('guinea', 'FDI 10th (2025), < 6 in 2024; growth 16th', top('fdiPctGdp', 'GIN') == 10 and LY('fdiPctGdp', 'GIN') == 2025 and P('fdiPctGdp', 'GIN', 2024) < 6 and top('gdpGrowthPct', 'GIN') == 16 and T(('fdiPctGdp', 'GIN'), ('gdpGrowthPct', 'GIN')))
C('guinea', 'literacy 5th lowest, < 40; pupils per teacher 18th', bottom('literacyPct', 'GIN') == 5 and L('literacyPct', 'GIN') < 40 and top('pupilTeacherPrimary', 'GIN') == 18 and T(('literacyPct', 'GIN'), ('pupilTeacherPrimary', 'GIN')))
C('guinea', 'hydro 19th, > 70; electricity 20th lowest, 50-55', etop('hydroShare', 'GIN') == 19 and EL('hydroShare', 'GIN') > 70 and bottom('electricityAccessPct', 'GIN') == 20 and 50 < L('electricityAccessPct', 'GIN') < 55 and T(('electricityAccessPct', 'GIN'),))
C('guinea', 'agriculture 12th; tourism receipts lowest; tariff 21st; farmland 18th', top('agriPctGdp', 'GIN') == 12 and bottom('tourismReceipts', 'GIN') == 1 and top('tariffPct', 'GIN') == 21 and top('agriLandPct', 'GIN') == 18 and T(('agriPctGdp', 'GIN'), ('tourismReceipts', 'GIN'), ('tariffPct', 'GIN'), ('agriLandPct', 'GIN')))
C('guinea/health', 'under-five 6th, down every year, 0.38-0.41 of 1990', top('under5Mortality', 'GIN') == 6 and falling(list(S('under5Mortality', 'GIN').values())) and 0.38 < ratio('under5Mortality', 'GIN', 1990) < 0.41 and T(('under5Mortality', 'GIN'),))
C('guinea/health', 'maternal 10th, lowest on record, 0.41-0.44 of 1990', top('maternalMortality', 'GIN') == 10 and mn(S('maternalMortality', 'GIN')) == LY('maternalMortality', 'GIN') and 0.41 < ratio('maternalMortality', 'GIN', 1990) < 0.44 and T(('maternalMortality', 'GIN'),))
C('guinea/health', 'malaria 11th, peak 2012 (2024)', top('malariaIncidence', 'GIN') == 11 and untied('malariaIncidence', 'GIN') and mx(S('malariaIncidence', 'GIN')) == 2012 and LY('malariaIncidence', 'GIN') == 2024)
C('guinea/health', 'measles 14th lowest, below its only peak in 2011', bottom('measlesVaccPct', 'GIN') == 14 and untied('measlesVaccPct', 'GIN') and years_eq('measlesVaccPct', 'GIN', max(S('measlesVaccPct', 'GIN').values())) == [2011] and L('measlesVaccPct', 'GIN') < P('measlesVaccPct', 'GIN', 2011))
C('guinea/health', 'beds 5th lowest (2011); spending per head record; out-of-pocket > 50; no tobacco series', bottom('hospitalBedsPer1000', 'GIN') == 5 and untied('hospitalBedsPer1000', 'GIN') and LY('hospitalBedsPer1000', 'GIN') == 2011 and mx(S('healthSpendPerCapita', 'GIN')) == LY('healthSpendPerCapita', 'GIN') and L('outOfPocketPct', 'GIN') > 50 and missing('tobaccoPct', 'GIN'))

# Benin
C('benin', 'growth 11th (2025), highest since 1990 (1990 itself higher)', top('gdpGrowthPct', 'BEN') == 11 and LY('gdpGrowthPct', 'BEN') == 2025 and hs('gdpGrowthPct', 'BEN', 2025) == 1990 and P('gdpGrowthPct', 'BEN', 1990) > L('gdpGrowthPct', 'BEN') and T(('gdpGrowthPct', 'BEN'),))
C('benin', 'high-tech share 18th (2024), > 30, < 5 in 2023', top('hiTechExportsPct', 'BEN') == 18 and LY('hiTechExportsPct', 'BEN') == 2024 and P('hiTechExportsPct', 'BEN', 2023) < 5 and L('hiTechExportsPct', 'BEN') > 30 and T(('hiTechExportsPct', 'BEN'),))
C('benin', 'women in labour force 10th; unemployment 13th lowest', top('lfpFemale', 'BEN') == 10 and bottom('unemploymentPct', 'BEN') == 13 and T(('lfpFemale', 'BEN'), ('unemploymentPct', 'BEN')))
C('benin', 'safe water 9th lowest, < 20; basic sanitation 9th lowest; PM2.5 24th', bottom('safeWaterPct', 'BEN') == 9 and L('safeWaterPct', 'BEN') < 20 and bottom('basicSanitationPct', 'BEN') == 9 and top('pm25', 'BEN') == 24 and T(('safeWaterPct', 'BEN'), ('basicSanitationPct', 'BEN'), ('pm25', 'BEN')))
C('benin', 'literacy 11th lowest, 50-52; external debt 25th; arable 24th; secondary enrolment 18th lowest', bottom('literacyPct', 'BEN') == 11 and 50 < L('literacyPct', 'BEN') < 52 and top('externalDebtPctGni', 'BEN') == 25 and top('arableLandPct', 'BEN') == 24 and bottom('secondaryEnrolPct', 'BEN') == 18 and T(('literacyPct', 'BEN'), ('externalDebtPctGni', 'BEN'), ('arableLandPct', 'BEN'), ('secondaryEnrolPct', 'BEN')))
ml = S('malariaIncidence', 'BEN')
C('benin/health', 'malaria highest of all, lowest in its own series (2024), down every year since 2021, peak 2005', top('malariaIncidence', 'BEN') == 1 and untied('malariaIncidence', 'BEN') and only_min('malariaIncidence', 'BEN') and LY('malariaIncidence', 'BEN') == 2024 and falling([ml[y] for y in range(2021, 2025)]) and mx(ml) == 2005)
C('benin/health', 'under-five 12th, down every year, 0.42-0.45 of 1990', top('under5Mortality', 'BEN') == 12 and falling(list(S('under5Mortality', 'BEN').values())) and 0.42 < ratio('under5Mortality', 'BEN', 1990) < 0.45 and T(('under5Mortality', 'BEN'),))
C('benin/health', 'maternal 8th, above its 2007 low, 0.73-0.76 of 1990', top('maternalMortality', 'BEN') == 8 and mn(S('maternalMortality', 'BEN')) == 2007 and L('maternalMortality', 'BEN') > P('maternalMortality', 'BEN', 2007) and 0.73 < ratio('maternalMortality', 'BEN', 1990) < 0.76 and T(('maternalMortality', 'BEN'),))
C('benin/health', 'measles lowest since 1988 (2024), no rise since 2016', ls('measlesVaccPct', 'BEN', 2024) == 1988 and nonincreasing(s_from('measlesVaccPct', 'BEN', 2016)) and LY('measlesVaccPct', 'BEN') == 2024)
C('benin/health', 'spending per head 18th lowest yet a record; share 22nd lowest; doctors record; beds 9th lowest; tobacco 0.50-0.53 of 2000', bottom('healthSpendPerCapita', 'BEN') == 18 and only_max('healthSpendPerCapita', 'BEN') and bottom('healthSpendPctGdp', 'BEN') == 22 and only_max('doctorsPer1000', 'BEN') and bottom('hospitalBedsPer1000', 'BEN') == 9 and 0.5 < ratio('tobaccoPct', 'BEN', 2000) < 0.53 and T(('healthSpendPerCapita', 'BEN'), ('healthSpendPctGdp', 'BEN'), ('hospitalBedsPer1000', 'BEN')))

# Rwanda
C('rwanda', 'women MPs highest (2025); above 60 since 2013, above half since 2008', top('womenParliamentPct', 'RWA') == 1 and LY('womenParliamentPct', 'RWA') == 2025 and above_since('womenParliamentPct', 'RWA', 60) == 2013 and above_since('womenParliamentPct', 'RWA', 50) == 2008 and T(('womenParliamentPct', 'RWA'),))
C('rwanda', 'density 20th; arable 7th, 48-50; farmland 13th', dens_rank('RWA') == 20 and top('arableLandPct', 'RWA') == 7 and 48 < L('arableLandPct', 'RWA') < 50 and top('agriLandPct', 'RWA') == 13 and T(('arableLandPct', 'RWA'), ('agriLandPct', 'RWA')))
C('rwanda', 'growth 6th; GDP per head 18th lowest', top('gdpGrowthPct', 'RWA') == 6 and bottom('gdpPerCapita', 'RWA') == 18 and T(('gdpGrowthPct', 'RWA'), ('gdpPerCapita', 'RWA')))
C('rwanda', 'pupils per teacher 20th (nineteen higher); gross primary enrolment 2nd, > 140', top('pupilTeacherPrimary', 'RWA') == 20 and top('primaryEnrolPct', 'RWA') == 2 and L('primaryEnrolPct', 'RWA') > 140 and T(('pupilTeacherPrimary', 'RWA'), ('primaryEnrolPct', 'RWA')))
C('rwanda', 'CO2 per head 12th lowest; external debt 13th; internet 22nd lowest; $8.30 poverty 17th, > 85', ebot('co2pc', 'RWA') == 12 and top('externalDebtPctGni', 'RWA') == 13 and bottom('internetPct', 'RWA') == 22 and top('poverty830Pct', 'RWA') == 17 and L('poverty830Pct', 'RWA') > 85 and T(('externalDebtPctGni', 'RWA'), ('internetPct', 'RWA'), ('poverty830Pct', 'RWA')))
ml = S('malariaIncidence', 'RWA')
C('rwanda/health', 'out-of-pocket 7th lowest, lowest on record (2023), down every year since 2017, peak 2002', bottom('outOfPocketPct', 'RWA') == 7 and untied('outOfPocketPct', 'RWA') and only_min('outOfPocketPct', 'RWA') and LY('outOfPocketPct', 'RWA') == 2023 and falling(s_from('outOfPocketPct', 'RWA', 2017)) and mx(S('outOfPocketPct', 'RWA')) == 2002)
C('rwanda/health', 'under-five lowest, down every year since 1996, 0.24-0.26 of 1990', only_min('under5Mortality', 'RWA') and falling(s_from('under5Mortality', 'RWA', 1996)) and 0.24 < ratio('under5Mortality', 'RWA', 1990) < 0.26)
C('rwanda/health', 'maternal lowest on record, < 1/5 of 1990', only_min('maternalMortality', 'RWA') and L('maternalMortality', 'RWA') < P('maternalMortality', 'RWA', 1990) / 5)
C('rwanda/health', 'malaria peak 2017, up 40-50% in 2024 (more than two-fifths), 0.1-1/9 of peak', mx(ml) == 2017 and LY('malariaIncidence', 'RWA') == 2024 and 1.4 < ml[2024] / ml[2023] < 1.5 and 0.1 < ml[2024] / ml[2017] < 1 / 9)
C('rwanda/health', 'diabetes 2nd lowest; undernourishment 19th yet lowest on record; tobacco < 1/4 of 2000; DPT and measles >= 95 same year', bottom('diabetesPct', 'RWA') == 2 and top('undernourishedPct', 'RWA') == 19 and only_min('undernourishedPct', 'RWA') and L('tobaccoPct', 'RWA') < P('tobaccoPct', 'RWA', 2000) / 4 and L('dptVaccPct', 'RWA') >= 95 and L('measlesVaccPct', 'RWA') >= 95 and LY('dptVaccPct', 'RWA') == LY('measlesVaccPct', 'RWA') and T(('diabetesPct', 'RWA'), ('undernourishedPct', 'RWA')))

# Burundi
C('burundi', 'GDP per head, PPP and GNI per head all lowest', bottom('gdpPerCapita', 'BDI') == 1 and bottom('gdpPerCapitaPpp', 'BDI') == 1 and bottom('gniPerCapita', 'BDI') == 1 and T(('gdpPerCapita', 'BDI'), ('gdpPerCapitaPpp', 'BDI'), ('gniPerCapita', 'BDI')))
C('burundi', 'farm jobs highest > 85; services lowest; industry 2nd lowest', top('empAgriPct', 'BDI') == 1 and L('empAgriPct', 'BDI') > 85 and bottom('empSrvPct', 'BDI') == 1 and bottom('empIndPct', 'BDI') == 2 and T(('empAgriPct', 'BDI'), ('empSrvPct', 'BDI'), ('empIndPct', 'BDI')))
C('burundi', 'electricity 5th lowest, 20-21; internet 2nd lowest; CO2 per head 2nd lowest', bottom('electricityAccessPct', 'BDI') == 5 and 20 < L('electricityAccessPct', 'BDI') < 21 and bottom('internetPct', 'BDI') == 2 and ebot('co2pc', 'BDI') == 2 and T(('electricityAccessPct', 'BDI'), ('internetPct', 'BDI')))
C('burundi', 'inflation 8th (2025), highest since 1979; $3 poverty 5th, 74-75', top('inflationPct', 'BDI') == 8 and LY('inflationPct', 'BDI') == 2025 and hs('inflationPct', 'BDI', 2025) == 1979 and top('povertyExtremePct', 'BDI') == 5 and 74 < L('povertyExtremePct', 'BDI') < 75 and T(('inflationPct', 'BDI'), ('povertyExtremePct', 'BDI')))
C('burundi', '7 places with higher fertility, 7 younger; savings 4th; reserves 3rd lowest', un_count('fertility', 'BDI', True) == 7 and un_count('medianAge', 'BDI', False) == 7 and top('savingsPctGdp', 'BDI') == 4 and bottom('reserves', 'BDI') == 3 and T(('savingsPctGdp', 'BDI'), ('reserves', 'BDI')))
C('burundi/health', 'stunting highest (2024), > 50 in every survey, peak 2000', top('stuntingPct', 'BDI') == 1 and untied('stuntingPct', 'BDI') and LY('stuntingPct', 'BDI') == 2024 and min(S('stuntingPct', 'BDI').values()) > 50 and mx(S('stuntingPct', 'BDI')) == 2000)
C('burundi/health', 'malaria 6th; spending per head 8th lowest yet a record; share of GDP > 9', top('malariaIncidence', 'BDI') == 6 and bottom('healthSpendPerCapita', 'BDI') == 8 and only_max('healthSpendPerCapita', 'BDI') and L('healthSpendPctGdp', 'BDI') > 9 and T(('malariaIncidence', 'BDI'), ('healthSpendPerCapita', 'BDI')))
C('burundi/health', 'maternal 14th, lowest on record, 0.24-0.27 of 1990', top('maternalMortality', 'BDI') == 14 and mn(S('maternalMortality', 'BDI')) == LY('maternalMortality', 'BDI') and 0.24 < ratio('maternalMortality', 'BDI', 1990) < 0.27 and T(('maternalMortality', 'BDI'),))
C('burundi/health', 'doctors 6th lowest; TB from 2000, down every year, < 0.4 of 2000', bottom('doctorsPer1000', 'BDI') == 6 and first('tbIncidence', 'BDI') == 2000 and falling(list(S('tbIncidence', 'BDI').values())) and ratio('tbIncidence', 'BDI', 2000) < 0.4 and T(('doctorsPer1000', 'BDI'),))
C('burundi/health', 'road deaths 9th, series high (2019), up every year from 2014; no undernourishment series', top('roadDeathsPer100k', 'BDI') == 9 and only_max('roadDeathsPer100k', 'BDI') and LY('roadDeathsPer100k', 'BDI') == 2019 and rising(s_from('roadDeathsPer100k', 'BDI', 2014)) and missing('undernourishedPct', 'BDI') and T(('roadDeathsPer100k', 'BDI'),))

# Bolivia
C('bolivia', 'reserves 20th lowest (2025), lowest since 1993; peak 2014 > 15 billion', bottom('reserves', 'BOL') == 20 and LY('reserves', 'BOL') == 2025 and mx(S('reserves', 'BOL')) == 2014 and ls('reserves', 'BOL', 2025) == 1993 and P('reserves', 'BOL', 2014) > 15e9 and T(('reserves', 'BOL'),))
C('bolivia', 'growth 6th lowest (2025), contraction in 2024 after growth in 2023; inflation 13th, highest since 1991', bottom('gdpGrowthPct', 'BOL') == 6 and LY('gdpGrowthPct', 'BOL') == 2025 and P('gdpGrowthPct', 'BOL', 2024) < 0 and P('gdpGrowthPct', 'BOL', 2023) > 0 and top('inflationPct', 'BOL') == 13 and hs('inflationPct', 'BOL', 2025) == 1991 and T(('gdpGrowthPct', 'BOL'), ('inflationPct', 'BOL')))
C('bolivia', 'forest area 14th; forest share 50-51; density 20th lowest', top('forestArea', 'BOL') == 14 and 50 < L('forestPct', 'BOL') < 51 and dens_rank('BOL', True) == 20 and T(('forestArea', 'BOL'),))
C('bolivia', 'women MPs 4th, majority; women in labour force 11th', top('womenParliamentPct', 'BOL') == 4 and L('womenParliamentPct', 'BOL') > 50 and top('lfpFemale', 'BOL') == 11 and T(('womenParliamentPct', 'BOL'), ('lfpFemale', 'BOL')))
C('bolivia', 'education spending 19th; arable per person 16th; Gini 21st; wind and solar 18th lowest', top('eduSpendPctGdp', 'BOL') == 19 and top('arableHaPerPerson', 'BOL') == 16 and top('gini', 'BOL') == 21 and ebot('wsShare', 'BOL') == 18 and T(('eduSpendPctGdp', 'BOL'), ('arableHaPerPerson', 'BOL'), ('gini', 'BOL')))
ms = S('measlesVaccPct', 'BOL')
C('bolivia/health', 'DPT down every year since 2021 (2024), only peak 2011; measles best in 2003 and 2011, lower now', LY('dptVaccPct', 'BOL') == 2024 and falling(s_from('dptVaccPct', 'BOL', 2021)) and years_eq('dptVaccPct', 'BOL', max(S('dptVaccPct', 'BOL').values())) == [2011] and years_eq('measlesVaccPct', 'BOL', max(ms.values())) == [2003, 2011] and L('measlesVaccPct', 'BOL') < max(ms.values()))
C('bolivia/health', 'undernourishment 26th, low 2019, up every year since (2024)', top('undernourishedPct', 'BOL') == 26 and untied('undernourishedPct', 'BOL') and mn(S('undernourishedPct', 'BOL')) == 2019 and rising(s_from('undernourishedPct', 'BOL', 2019)) and LY('undernourishedPct', 'BOL') == 2024)
C('bolivia/health', 'TB low 2020, up every year since (2024)', mn(S('tbIncidence', 'BOL')) == 2020 and rising(s_from('tbIncidence', 'BOL', 2020)) and LY('tbIncidence', 'BOL') == 2024)
C('bolivia/health', 'spending per head peak 2021, down every year since; out-of-pocket low 2020, up every year since', mx(S('healthSpendPerCapita', 'BOL')) == 2021 and falling(s_from('healthSpendPerCapita', 'BOL', 2021)) and mn(S('outOfPocketPct', 'BOL')) == 2020 and rising(s_from('outOfPocketPct', 'BOL', 2020)))
C('bolivia/health', 'under-five down every year, < 1/7 of 1990; tobacco 0.40-0.42 of 2000', falling(list(S('under5Mortality', 'BOL').values())) and L('under5Mortality', 'BOL') < P('under5Mortality', 'BOL', 1990) / 7 and 0.4 < ratio('tobaccoPct', 'BOL', 2000) < 0.42)

# South Sudan
C('south-sudan', 'electricity lowest, < 6; internet lowest (2019)', bottom('electricityAccessPct', 'SSD') == 1 and L('electricityAccessPct', 'SSD') < 6 and bottom('internetPct', 'SSD') == 1 and LY('internetPct', 'SSD') == 2019 and T(('electricityAccessPct', 'SSD'), ('internetPct', 'SSD')))
C('south-sudan', 'national poverty > 80 (not ranked); $3 poverty 3rd, > 75 (2016)', L('povertyNationalPct', 'SSD') > 80 and LY('povertyNationalPct', 'SSD') == 2016 and top('povertyExtremePct', 'SSD') == 3 and LY('povertyExtremePct', 'SSD') == 2016 and L('povertyExtremePct', 'SSD') > 75 and T(('povertyExtremePct', 'SSD'),))
C('south-sudan', 'GDP series ends 2015; inflation 5th (2024); reserves lowest', LY('gdp', 'SSD') == 2015 and LY('gdpPerCapita', 'SSD') == 2015 and top('inflationPct', 'SSD') == 5 and LY('inflationPct', 'SSD') == 2024 and bottom('reserves', 'SSD') == 1 and T(('inflationPct', 'SSD'), ('reserves', 'SSD')))
C('south-sudan', 'primary completion lowest (2015); out of school 11th; basic water 3rd lowest < 40; sanitation 4th lowest; same year', bottom('primaryCompletionPct', 'SSD') == 1 and LY('primaryCompletionPct', 'SSD') == 2015 and top('outOfSchoolPrimary', 'SSD') == 11 and bottom('basicWaterPct', 'SSD') == 3 and L('basicWaterPct', 'SSD') < 40 and bottom('basicSanitationPct', 'SSD') == 4 and LY('basicWaterPct', 'SSD') == LY('basicSanitationPct', 'SSD') and T(('primaryCompletionPct', 'SSD'), ('outOfSchoolPrimary', 'SSD'), ('basicWaterPct', 'SSD'), ('basicSanitationPct', 'SSD')))
C('south-sudan', 'two places with lower life expectancy; industry jobs lowest; CO2 per head 18th lowest', un_count('lifeExp', 'SSD', False) == 2 and bottom('empIndPct', 'SSD') == 1 and ebot('co2pc', 'SSD') == 18 and T(('empIndPct', 'SSD'),))
C('south-sudan/health', 'newborn and infant highest (2024, same number of countries); under-five 5th', top('neonatalMortality', 'SSD') == 1 and top('infantMortality', 'SSD') == 1 and top('under5Mortality', 'SSD') == 5 and LY('neonatalMortality', 'SSD') == LY('infantMortality', 'SSD') == 2024 and R('neonatalMortality', 'SSD')[1] == R('infantMortality', 'SSD')[1] and T(('neonatalMortality', 'SSD'), ('infantMortality', 'SSD'), ('under5Mortality', 'SSD')))
C('south-sudan/health', 'maternal lowest in series; doctors 2nd lowest (2022), series from 2018', only_min('maternalMortality', 'SSD') and bottom('doctorsPer1000', 'SSD') == 2 and LY('doctorsPer1000', 'SSD') == 2022 and first('doctorsPer1000', 'SSD') == 2018 and T(('doctorsPer1000', 'SSD'),))
C('south-sudan/health', 'health share 12th; spending per head highest since the series starts in 2017 (2023)', top('healthSpendPctGdp', 'SSD') == 12 and only_max('healthSpendPerCapita', 'SSD') and first('healthSpendPerCapita', 'SSD') == 2017 and LY('healthSpendPerCapita', 'SSD') == 2023 and T(('healthSpendPctGdp', 'SSD'),))
C('south-sudan/health', 'road deaths 7th, up every year from 2000, 1.9-2x', top('roadDeathsPer100k', 'SSD') == 7 and first('roadDeathsPer100k', 'SSD') == 2000 and rising(list(S('roadDeathsPer100k', 'SSD').values())) and 1.9 < ratio('roadDeathsPer100k', 'SSD', 2000) < 2 and T(('roadDeathsPer100k', 'SSD'),))
C('south-sudan/health', 'TB 19th, from 2011, down every year; malaria 18th, lowest on record; no tobacco, no beds', top('tbIncidence', 'SSD') == 19 and first('tbIncidence', 'SSD') == 2011 and falling(list(S('tbIncidence', 'SSD').values())) and top('malariaIncidence', 'SSD') == 18 and only_min('malariaIncidence', 'SSD') and missing('tobaccoPct', 'SSD') and missing('hospitalBedsPer1000', 'SSD') and T(('tbIncidence', 'SSD'), ('malariaIncidence', 'SSD')))

# Tunisia
C('tunisia', 'unemployment 16th, above 14 since 2011; youth 9th, > 38', top('unemploymentPct', 'TUN') == 16 and top('youthUnemploymentPct', 'TUN') == 9 and above_since('unemploymentPct', 'TUN', 14) == 2011 and L('youthUnemploymentPct', 'TUN') > 38 and T(('unemploymentPct', 'TUN'), ('youthUnemploymentPct', 'TUN')))
C('tunisia', 'women in labour force 19th lowest, 25-27; accounts women < 27, men > 49, same year', bottom('lfpFemale', 'TUN') == 19 and 25 < L('lfpFemale', 'TUN') < 27 and L('accountMalePct', 'TUN') > 49 and L('accountFemalePct', 'TUN') < 27 and LY('accountFemalePct', 'TUN') == LY('accountMalePct', 'TUN') and T(('lfpFemale', 'TUN'),))
C('tunisia', 'fossil 6th (2025); renewables 7th lowest; wind and solar > 98% of renewables', etop('fossilShare', 'TUN') == 6 and ebot('renShare', 'TUN') == 7 and max(EN['fossilShare']['TUN']) == 2025 and EL('wsShare', 'TUN') / EL('renShare', 'TUN') > 0.98)
C('tunisia', 'education spending 29th; freshwater withdrawals 19th, > 90', top('eduSpendPctGdp', 'TUN') == 29 and top('freshwaterWithdrawPct', 'TUN') == 19 and L('freshwaterWithdrawPct', 'TUN') > 90 and T(('eduSpendPctGdp', 'TUN'), ('freshwaterWithdrawPct', 'TUN')))
C('tunisia', 'external debt 21st; savings 12th lowest; industry jobs 8th; forest < 5', top('externalDebtPctGni', 'TUN') == 21 and bottom('savingsPctGdp', 'TUN') == 12 and top('empIndPct', 'TUN') == 8 and L('forestPct', 'TUN') < 5 and T(('externalDebtPctGni', 'TUN'), ('savingsPctGdp', 'TUN'), ('empIndPct', 'TUN')))
C('tunisia/health', 'diabetes 32nd (2024), > 15, < 10 in 2011, two estimates; tobacco 52nd, 0.73-0.76 of 2000', top('diabetesPct', 'TUN') == 32 and LY('diabetesPct', 'TUN') == 2024 and L('diabetesPct', 'TUN') > 15 and P('diabetesPct', 'TUN', 2011) < 10 and len(S('diabetesPct', 'TUN')) == 2 and top('tobaccoPct', 'TUN') == 52 and 0.73 < ratio('tobaccoPct', 'TUN', 2000) < 0.76 and T(('diabetesPct', 'TUN'), ('tobaccoPct', 'TUN')))
C('tunisia/health', 'health share record (2023), up every year since 2018; per head record', only_max('healthSpendPctGdp', 'TUN') and rising(s_from('healthSpendPctGdp', 'TUN', 2018)) and only_max('healthSpendPerCapita', 'TUN') and LY('healthSpendPctGdp', 'TUN') == 2023)
C('tunisia/health', 'under-five lowest, down every year since 2014, 0.21-0.23 of 1990; maternal lowest, 0.41-0.44 of 1990', only_min('under5Mortality', 'TUN') and falling(s_from('under5Mortality', 'TUN', 2014)) and 0.21 < ratio('under5Mortality', 'TUN', 1990) < 0.23 and only_min('maternalMortality', 'TUN') and 0.41 < ratio('maternalMortality', 'TUN', 1990) < 0.44)
C('tunisia/health', 'road deaths lowest (2019), down every year since 2016, peak 2005; no malaria; TB low 2009; DPT and measles >= 95', only_min('roadDeathsPer100k', 'TUN') and falling(s_from('roadDeathsPer100k', 'TUN', 2016)) and mx(S('roadDeathsPer100k', 'TUN')) == 2005 and LY('roadDeathsPer100k', 'TUN') == 2019 and missing('malariaIncidence', 'TUN') and mn(S('tbIncidence', 'TUN')) == 2009 and L('dptVaccPct', 'TUN') >= 95 and L('measlesVaccPct', 'TUN') >= 95)


# QA round (task 178 review): wording that depends on exact values
C('cambodia', 'FAQ names total revenue (not tax): revenue 18th lowest, page shows the revenue figure', bottom('govRevenuePctGdp', 'KHM') == 18 and f"{hu(L('govRevenuePctGdp', 'KHM'), 1)}%" in pages[('cambodia', 'hub')] and 'income does Cambodia' in pages[('cambodia', 'hub')])
C('south-sudan', 'out of school shown as 1.2 million', f"{hu(L('outOfSchoolPrimary', 'SSD') / 1e6, 1)} million primary-age" in pages[('south-sudan', 'hub')])
C('bolivia', '2014 reserves shown as $15.1 billion', f"${hu(P('reserves', 'BOL', 2014) / 1e9, 1)} billion" in pages[('bolivia', 'hub')] and 'billion dollars' not in pages[('bolivia', 'hub')])
C('bolivia/health', 'peak spending per head shown as $276', f"${round(max(S('healthSpendPerCapita', 'BOL').values())):,} a head" in pages[('bolivia', 'health')])
C('zimbabwe', 'literacy 1992 and 1982 shown (data update 2027-01-01)', f"up from {hu(P('literacyPct', 'ZWE', 1992), 1)}% in 1992 and {hu(P('literacyPct', 'ZWE', 1982), 1)}% in 1982" in pages[('zimbabwe', 'hub')])
C('rwanda', 'nineteen systems with more pupils per teacher', 'exceeded in nineteen of' in pages[('rwanda', 'hub')] and top('pupilTeacherPrimary', 'RWA') - 1 == 19)
C('ecuador/health', 'malaria shown with two decimals', f"{hu(L('malariaIncidence', 'ECU'), 2)} cases for each" in pages[('ecuador', 'health')])
C('cambodia/health', 'malaria shown with two decimals', f"{hu(L('malariaIncidence', 'KHM'), 2)} for every 1,000" in pages[('cambodia', 'health')])

print(', '.join(f'{v} {k}' for k, v in counts.items()))
report()
