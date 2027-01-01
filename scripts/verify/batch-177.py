# Independent check of the task 177 pages: hub (/country/<slug>/) and health page (/country/<slug>/health/) for
# Malawi, Zambia, Chad, Kazakhstan, Somalia, Chile, Senegal, Guatemala, Romania and the Netherlands.
# Reads the ORIGINAL UN WPP / WUP, World Bank, Ember and Global Carbon Project files (never src/data/wpp, src/data/wdi,
# src/data/energy or the profiles) and the built pages in dist/. Checks:
#   1. every World Bank, UN and energy statistic row on every page (value, year, world rank) against the original files;
#   2. every cell of the yearly health tables against the original World Bank files;
#   3. every number in the JSON-LD (headline, descriptions, FAQ) appears on the page;
#   4. the claims each page makes in its text, recomputed from the original files, including the data gaps it names;
#   5. no world rank quoted in the text is shared with another country (ties would make the place arbitrary).
# Country facts are compared with their originals by check-facts and the hand checks by check-country-pages.
#   python3 scripts/verify/batch-177.py   (after npm run build)
import sys, re, html, json, csv
sys.path.insert(0, 'scripts/verify')
from _wdi import wdi, ECON, claim, report, ordn, page_text
import _wdi
import _un as U

COUNTRIES = [('malawi', 'MWI'), ('zambia', 'ZMB'), ('chad', 'TCD'), ('kazakhstan', 'KAZ'), ('somalia', 'SOM'),
             ('chile', 'CHL'), ('senegal', 'SEN'), ('guatemala', 'GTM'), ('romania', 'ROU'), ('netherlands', 'NLD')]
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

# Malawi
C('malawi', 'electricity 3rd lowest, under 20; clean cooking under 5 (its rank is tied, so not quoted)', bottom('electricityAccessPct', 'MWI') == 3 and L('electricityAccessPct', 'MWI') < 20 and L('cleanCookingPct', 'MWI') < 5 and T(('electricityAccessPct', 'MWI'),))
C('malawi', 'hydro 13th; renewables > 95 in the same year', etop('hydroShare', 'MWI') == 13 and EL('renShare', 'MWI') > 95 and max(EN['renShare']['MWI']) == max(EN['hydroShare']['MWI']))
C('malawi', 'extreme poverty 4th, > 75; GDP per head 4th lowest', top('povertyExtremePct', 'MWI') == 4 and L('povertyExtremePct', 'MWI') > 75 and bottom('gdpPerCapita', 'MWI') == 4 and T(('povertyExtremePct', 'MWI'), ('gdpPerCapita', 'MWI')))
C('malawi', 'pupils per teacher 9th; gross primary enrolment 3rd; tertiary 2nd lowest', top('pupilTeacherPrimary', 'MWI') == 9 and top('primaryEnrolPct', 'MWI') == 3 and bottom('tertiaryEnrolPct', 'MWI') == 2 and T(('pupilTeacherPrimary', 'MWI'), ('primaryEnrolPct', 'MWI'), ('tertiaryEnrolPct', 'MWI')))
C('malawi', 'inflation 10th; farm jobs 8th; arable 12th; CO2 per head 5th lowest', top('inflationPct', 'MWI') == 10 and top('empAgriPct', 'MWI') == 8 and top('arableLandPct', 'MWI') == 12 and ebot('co2pc', 'MWI') == 5 and T(('inflationPct', 'MWI'), ('empAgriPct', 'MWI'), ('arableLandPct', 'MWI')))
u = S('under5Mortality', 'MWI'); m = S('maternalMortality', 'MWI'); ml = S('malariaIncidence', 'MWI'); tb = S('tbIncidence', 'MWI'); und = S('undernourishedPct', 'MWI')
C('malawi/health', 'u5 jumps in 2001 only, chart subtitle names it', u[2001] > u[2000] and u[2002] < u[2000] and all(u[y] - u[y - 1] < 1 for y in range(1991, 2025) if y != 2001) and f'{hu(u[2001], 1)} in 2001 is as published' in pages[('malawi', 'health')])
# ml = S('malariaIncidence', 'MWI'); tb = S('tbIncidence', 'MWI'); und = S('undernourishedPct', 'MWI')
C('malawi/health', 'u5 0.19–0.21 of 1990; maternal 0.19–0.21 of 1990 and lowest in series', 0.19 < L('under5Mortality', 'MWI') / u[1990] < 0.21 and 0.19 < L('maternalMortality', 'MWI') / m[1990] < 0.21 and mn(m) == LY('maternalMortality', 'MWI'))
C('malawi/health', 'doctors 3rd lowest; nurses 10th lowest', bottom('doctorsPer1000', 'MWI') == 3 and bottom('nursesPer1000', 'MWI') == 10 and T(('doctorsPer1000', 'MWI'), ('nursesPer1000', 'MWI')))
C('malawi/health', 'malaria 9th, up each year 2021–2024', top('malariaIncidence', 'MWI') == 9 and untied('malariaIncidence', 'MWI') and LY('malariaIncidence', 'MWI') == 2024 and rising([ml[y] for y in range(2021, 2025)]))
C('malawi/health', 'TB peak 2003, down every year since, < 1/3 of peak', mx(tb) == 2003 and falling(s_from('tbIncidence', 'MWI', 2003)) and LY('tbIncidence', 'MWI') == 2024 and L('tbIncidence', 'MWI') < tb[2003] / 3)
C('malawi/health', 'undernourishment 16th, series high now, low 2011; tobacco < 2000/2.5; road 13th', top('undernourishedPct', 'MWI') == 16 and mx(und) == LY('undernourishedPct', 'MWI') and mn(und) == 2011 and L('tobaccoPct', 'MWI') < P('tobaccoPct', 'MWI', 2000) / 2.5 and top('roadDeathsPer100k', 'MWI') == 13 and T(('undernourishedPct', 'MWI'), ('roadDeathsPer100k', 'MWI')))

# Zambia
C('zambia', 'Gini 3rd; national poverty 5th; $3 poverty 5th > 70', top('gini', 'ZMB') == 3 and top('povertyNationalPct', 'ZMB') == 5 and top('povertyExtremePct', 'ZMB') == 5 and L('povertyExtremePct', 'ZMB') > 70 and T(('gini', 'ZMB'), ('povertyNationalPct', 'ZMB'), ('povertyExtremePct', 'ZMB')))
C('zambia', 'hydro 11th; electricity 50–55', etop('hydroShare', 'ZMB') == 11 and 50 < L('electricityAccessPct', 'ZMB') < 55)
C('zambia', 'protected land 11th > 40; forest area 18th; external debt 10th > 100', top('protectedLandPct', 'ZMB') == 11 and L('protectedLandPct', 'ZMB') > 40 and top('forestArea', 'ZMB') == 18 and top('externalDebtPctGni', 'ZMB') == 10 and L('externalDebtPctGni', 'ZMB') > 100 and T(('protectedLandPct', 'ZMB'), ('forestArea', 'ZMB'), ('externalDebtPctGni', 'ZMB')))
C('zambia', 'internet 17th lowest; inflation 17th; farm jobs 18th; 13 places grow faster', bottom('internetPct', 'ZMB') == 17 and top('inflationPct', 'ZMB') == 17 and top('empAgriPct', 'ZMB') == 18 and un_count('growth', 'ZMB', True) == 13 and T(('internetPct', 'ZMB'), ('inflationPct', 'ZMB'), ('empAgriPct', 'ZMB')))
und = S('undernourishedPct', 'ZMB'); tb = S('tbIncidence', 'ZMB'); oop = S('outOfPocketPct', 'ZMB'); nur = S('nursesPer1000', 'ZMB'); m = S('maternalMortality', 'ZMB'); doc = S('doctorsPer1000', 'ZMB'); dia = S('diabetesPct', 'ZMB')
C('zambia/health', 'undernourishment 4th > 40, low 2018; TB down every year from 2000, 0.35–0.37 of 2000', top('undernourishedPct', 'ZMB') == 4 and L('undernourishedPct', 'ZMB') > 40 and mn(und) == 2018 and first('tbIncidence', 'ZMB') == 2000 and falling(s_from('tbIncidence', 'ZMB', 2000)) and 0.35 < L('tbIncidence', 'ZMB') / tb[2000] < 0.37 and T(('undernourishedPct', 'ZMB'),))
C('zambia/health', 'oop < 1/4 of 2000; nurses > 4x 2010 (2022); maternal 1/7.5–1/7 of 1990', L('outOfPocketPct', 'ZMB') < oop[2000] / 4 and L('nursesPer1000', 'ZMB') > 4 * nur[2010] and LY('nursesPer1000', 'ZMB') == 2022 and m[1990] / 7.5 < L('maternalMortality', 'ZMB') < m[1990] / 7)
C('zambia/health', 'malaria 19th, low 2009; doctors > 5.9x the 2006 low; u5 one in 20.5–21.5; diabetes > 2x 2011', top('malariaIncidence', 'ZMB') == 19 and untied('malariaIncidence', 'ZMB') and mn(S('malariaIncidence', 'ZMB')) == 2009 and mn(doc) == 2006 and L('doctorsPer1000', 'ZMB') > 5.9 * doc[2006] and 20.5 < 1000 / L('under5Mortality', 'ZMB') < 21.5 and dia[2024] > 2 * dia[2011])

# Chad
C('chad', 'highest fertility; 3 younger; 1 lower life expectancy', un_count('fertility', 'TCD', True) == 0 and un_count('medianAge', 'TCD', False) == 3 and un_count('lifeExp', 'TCD', False) == 1)
C('chad', 'literacy lowest < 1/3; electricity and basic sanitation 2nd lowest', bottom('literacyPct', 'TCD') == 1 and L('literacyPct', 'TCD') < 100 / 3 and bottom('electricityAccessPct', 'TCD') == 2 and bottom('basicSanitationPct', 'TCD') == 2 and T(('literacyPct', 'TCD'), ('electricityAccessPct', 'TCD'), ('basicSanitationPct', 'TCD')))
C('chad', 'farm jobs 4th; services jobs 3rd lowest; agriculture share 4th', top('empAgriPct', 'TCD') == 4 and bottom('empSrvPct', 'TCD') == 3 and top('agriPctGdp', 'TCD') == 4 and T(('empAgriPct', 'TCD'), ('empSrvPct', 'TCD'), ('agriPctGdp', 'TCD')))
C('chad', 'prices fell, 4th lowest; land 21st; accounts 5th lowest; CO2 per head 6th lowest', L('inflationPct', 'TCD') < 0 and bottom('inflationPct', 'TCD') == 4 and top('landArea', 'TCD') == 21 and bottom('accountPct', 'TCD') == 5 and ebot('co2pc', 'TCD') == 6 and T(('inflationPct', 'TCD'), ('landArea', 'TCD'), ('accountPct', 'TCD')))
m = S('maternalMortality', 'TCD'); ms = S('measlesVaccPct', 'TCD'); dp = S('dptVaccPct', 'TCD'); oop = S('outOfPocketPct', 'TCD')
C('chad/health', 'maternal 2nd, peak 2009, lower every year since; u5 4th, one in 10–10.5', top('maternalMortality', 'TCD') == 2 and mx(m) == 2009 and falling(s_from('maternalMortality', 'TCD', 2009)) and top('under5Mortality', 'TCD') == 4 and 10 < 1000 / L('under5Mortality', 'TCD') < 10.5 and T(('maternalMortality', 'TCD'), ('under5Mortality', 'TCD')))
C('chad/health', 'nurses and beds lowest (beds 2020)', bottom('nursesPer1000', 'TCD') == 1 and bottom('hospitalBedsPer1000', 'TCD') == 1 and LY('hospitalBedsPer1000', 'TCD') == 2020 and T(('nursesPer1000', 'TCD'), ('hospitalBedsPer1000', 'TCD')))
C('chad/health', 'measles and DPT at series highs (2024); measles up every year since 2019, DPT since 2017', mx(ms) == 2024 and list(ms.values()).count(ms[2024]) == 1 and rising(s_from('measlesVaccPct', 'TCD', 2019)) and mx(dp) == 2024 and list(dp.values()).count(dp[2024]) == 1 and rising(s_from('dptVaccPct', 'TCD', 2017)))
C('chad/health', 'oop peak 2020, 31st, > 50; newborn 11th; undernourishment 9th; tobacco below 2000', mx(oop) == 2020 and top('outOfPocketPct', 'TCD') == 31 and L('outOfPocketPct', 'TCD') > 50 and top('neonatalMortality', 'TCD') == 11 and top('undernourishedPct', 'TCD') == 9 and L('tobaccoPct', 'TCD') < P('tobaccoPct', 'TCD', 2000) and T(('outOfPocketPct', 'TCD'), ('neonatalMortality', 'TCD'), ('undernourishedPct', 'TCD')))

# Kazakhstan
C('kazakhstan', 'arable per person 1st; land 9th; farmland share 9th; density 16th lowest', top('arableHaPerPerson', 'KAZ') == 1 and top('landArea', 'KAZ') == 9 and top('agriLandPct', 'KAZ') == 9 and dens_rank('KAZ', True) == 16 and T(('arableHaPerPerson', 'KAZ'), ('landArea', 'KAZ'), ('agriLandPct', 'KAZ')))
C('kazakhstan', 'CO2 per head 11th, total 19th; fossil power > 85 (2025)', etop('co2pc', 'KAZ') == 11 and etop('co2', 'KAZ') == 19 and EL('fossilShare', 'KAZ') > 85 and max(EN['fossilShare']['KAZ']) == 2025)
C('kazakhstan', 'high-tech 11th > 40; growth 23rd; inflation 21st; external debt 13th; forest 21st lowest', top('hiTechExportsPct', 'KAZ') == 11 and L('hiTechExportsPct', 'KAZ') > 40 and top('gdpGrowthPct', 'KAZ') == 23 and top('inflationPct', 'KAZ') == 21 and top('externalDebt', 'KAZ') == 13 and bottom('forestPct', 'KAZ') == 21 and T(('hiTechExportsPct', 'KAZ'), ('gdpGrowthPct', 'KAZ'), ('inflationPct', 'KAZ'), ('externalDebt', 'KAZ'), ('forestPct', 'KAZ')))
rd = S('roadDeathsPer100k', 'KAZ'); tb = S('tbIncidence', 'KAZ'); bd = S('hospitalBedsPer1000', 'KAZ'); m = S('maternalMortality', 'KAZ'); hp = S('healthSpendPerCapita', 'KAZ')
C('kazakhstan/health', 'road peak 2006, < 1/3 now (2019); TB 0.19–0.21 of 2003 peak', mx(rd) == 2006 and L('roadDeathsPer100k', 'KAZ') < rd[2006] / 3 and LY('roadDeathsPer100k', 'KAZ') == 2019 and mx(tb) == 2003 and 0.19 < L('tbIncidence', 'KAZ') / tb[2003] < 0.21)
C('kazakhstan/health', 'beds < half of 1991 peak (2020); maternal peak 1995, < 1/7; u5 < 1/5 of 1990', mx(bd) == 1991 and L('hospitalBedsPer1000', 'KAZ') < bd[1991] / 2 and LY('hospitalBedsPer1000', 'KAZ') == 2020 and mx(m) == 1995 and L('maternalMortality', 'KAZ') < m[1995] / 7 and L('under5Mortality', 'KAZ') < P('under5Mortality', 'KAZ', 1990) / 5)
C('kazakhstan/health', 'spending per head record, 9.9–10x 2000; share 34th lowest < 4; tobacco < 0.61 of 2000; newborn < 1/6 of 2000', mx(hp) == LY('healthSpendPerCapita', 'KAZ') and 9.9 < L('healthSpendPerCapita', 'KAZ') / hp[2000] < 10 and bottom('healthSpendPctGdp', 'KAZ') == 34 and L('healthSpendPctGdp', 'KAZ') < 4 and L('tobaccoPct', 'KAZ') < 0.61 * P('tobaccoPct', 'KAZ', 2000) and L('neonatalMortality', 'KAZ') < P('neonatalMortality', 'KAZ', 2000) / 6 and T(('healthSpendPctGdp', 'KAZ'),))

# Somalia
C('somalia', '2nd highest fertility, 2nd fastest growth, 2nd youngest', un_count('fertility', 'SOM', True) == 1 and un_count('growth', 'SOM', True) == 1 and un_count('medianAge', 'SOM', False) == 1)
C('somalia', 'household consumption 1st > 100; imports 25th; tax and revenue as published hundreds of times GDP (> 20,000%), same year', top('householdConsPctGdp', 'SOM') == 1 and L('householdConsPctGdp', 'SOM') > 100 and top('importsPctGdp', 'SOM') == 25 and L('taxRevenuePctGdp', 'SOM') > 20000 and L('govRevenuePctGdp', 'SOM') > 20000 and LY('taxRevenuePctGdp', 'SOM') == LY('govRevenuePctGdp', 'SOM') and T(('householdConsPctGdp', 'SOM'), ('importsPctGdp', 'SOM')))
C('somalia', 'wind and solar 16th; the rest fossil', etop('wsShare', 'SOM') == 16 and abs(EL('wsShare', 'SOM') + EL('fossilShare', 'SOM') - 100) < 0.1)
C('somalia', 'primary and secondary enrolment lowest; GDP per head 6th lowest; unemployment 9th; cereal yield 3rd lowest', bottom('primaryEnrolPct', 'SOM') == 1 and bottom('secondaryEnrolPct', 'SOM') == 1 and bottom('gdpPerCapita', 'SOM') == 6 and top('unemploymentPct', 'SOM') == 9 and bottom('cerealYield', 'SOM') == 3 and T(('primaryEnrolPct', 'SOM'), ('secondaryEnrolPct', 'SOM'), ('gdpPerCapita', 'SOM'), ('unemploymentPct', 'SOM'), ('cerealYield', 'SOM')))
und = S('undernourishedPct', 'SOM'); m = S('maternalMortality', 'SOM'); hp = S('healthSpendPerCapita', 'SOM'); ms = S('measlesVaccPct', 'SOM')
C('somalia/health', 'undernourishment 1st > 50, peak 2010, > 50 every year since', top('undernourishedPct', 'SOM') == 1 and untied('undernourishedPct', 'SOM') and mx(und) == 2010 and all(v > 50 for y, v in und.items() if y >= 2010))
C('somalia/health', 'u5 3rd, newborn 4th, > 1 in 10; maternal 6th, 0.40–0.42 of 1990', top('under5Mortality', 'SOM') == 3 and top('neonatalMortality', 'SOM') == 4 and 1000 / L('under5Mortality', 'SOM') < 10 and top('maternalMortality', 'SOM') == 6 and 0.40 < L('maternalMortality', 'SOM') / m[1990] < 0.42 and T(('under5Mortality', 'SOM'), ('neonatalMortality', 'SOM'), ('maternalMortality', 'SOM')))
C('somalia/health', 'spending per head 3rd lowest, series high, series from 2013', bottom('healthSpendPerCapita', 'SOM') == 3 and untied('healthSpendPerCapita', 'SOM') and mx(hp) == LY('healthSpendPerCapita', 'SOM') and min(hp) == 2013)
C('somalia/health', 'measles below 2022 peak; doctors and nurses end 2014; no tobacco; TB 0.42–0.44 of 2000', mx(ms) == 2022 and L('measlesVaccPct', 'SOM') < ms[2022] and LY('doctorsPer1000', 'SOM') == 2014 and LY('nursesPer1000', 'SOM') == 2014 and not S('tobaccoPct', 'SOM') and 0.42 < L('tbIncidence', 'SOM') / P('tbIncidence', 'SOM', 2000) < 0.44)

# Chile
C('chile', 'fertility: 13 lower; net migration > natural increase > 0', un_count('fertility', 'CHL', False) == 13 and NM('CHL') > B('CHL') - D('CHL') > 0)
C('chile', 'tertiary 10th > 100; wind and solar 11th of 95 (2025)', top('tertiaryEnrolPct', 'CHL') == 10 and L('tertiaryEnrolPct', 'CHL') > 100 and untied('tertiaryEnrolPct', 'CHL') and etop('wsShare', 'CHL') == 11 and max(EN['wsShare']['CHL']) == 2025 and en_rank('wsShare', 'CHL')[1] == 95)
C('chile', 'Gini > 40 (rank tied, not quoted); tariff 8th lowest; GDP 45th; cereal 17th; protected sea 11th', L('gini', 'CHL') > 40 and bottom('tariffPct', 'CHL') == 8 and top('gdp', 'CHL') == 45 and top('cerealYield', 'CHL') == 17 and top('protectedMarinePct', 'CHL') == 11 and T(('tariffPct', 'CHL'), ('gdp', 'CHL'), ('cerealYield', 'CHL'), ('protectedMarinePct', 'CHL')))
hg = S('healthSpendPctGdp', 'CHL'); doc = S('doctorsPer1000', 'CHL'); nur = S('nursesPer1000', 'CHL'); oop = S('outOfPocketPct', 'CHL'); bd = S('hospitalBedsPer1000', 'CHL'); tb = S('tbIncidence', 'CHL')
C('chile/health', 'health share 23rd > 10, up every year from 2012 (2024)', top('healthSpendPctGdp', 'CHL') == 23 and untied('healthSpendPctGdp', 'CHL') and L('healthSpendPctGdp', 'CHL') > 10 and LY('healthSpendPctGdp', 'CHL') == 2024 and rising(s_from('healthSpendPctGdp', 'CHL', 2012)))
C('chile/health', 'doctors 3–3.1x 1990; nurses > 4x 2010; both 2023', 3 < L('doctorsPer1000', 'CHL') / doc[1990] < 3.1 and L('nursesPer1000', 'CHL') > 4 * nur[2010] and LY('doctorsPer1000', 'CHL') == 2023 and LY('nursesPer1000', 'CHL') == 2023)
C('chile/health', 'oop low 2020, +10 points (2024); tobacco 41st < 0.6 of 2000; diabetes 53rd, 11.5–13', mn(oop) == 2020 and L('outOfPocketPct', 'CHL') > oop[2020] + 10 and LY('outOfPocketPct', 'CHL') == 2024 and top('tobaccoPct', 'CHL') == 41 and L('tobaccoPct', 'CHL') < 0.6 * P('tobaccoPct', 'CHL', 2000) and top('diabetesPct', 'CHL') == 53 and 11.5 < L('diabetesPct', 'CHL') < 13 and T(('tobaccoPct', 'CHL'), ('diabetesPct', 'CHL')))
C('chile/health', 'beds lowest on record, < 1970 peak / 1.9; TB low 2020, higher now', mx(bd) == 1970 and L('hospitalBedsPer1000', 'CHL') < bd[1970] / 1.9 and mn(bd) == LY('hospitalBedsPer1000', 'CHL') and mn(tb) == 2020 and L('tbIncidence', 'CHL') > tb[2020])

# Senegal
C('senegal', 'growth 24th > 6; external debt 5th > 125; current account 10th lowest (2023)', top('gdpGrowthPct', 'SEN') == 24 and L('gdpGrowthPct', 'SEN') > 6 and top('externalDebtPctGni', 'SEN') == 5 and L('externalDebtPctGni', 'SEN') > 125 and bottom('currentAccountPctGdp', 'SEN') == 10 and LY('currentAccountPctGdp', 'SEN') == 2023 and T(('gdpGrowthPct', 'SEN'), ('externalDebtPctGni', 'SEN'), ('currentAccountPctGdp', 'SEN')))
C('senegal', 'education spending 22nd; out of school 17th; literacy 10th lowest, 50–51; PM2.5 21st; remittance share 33rd (2023)', top('eduSpendPctGdp', 'SEN') == 22 and top('outOfSchoolPrimary', 'SEN') == 17 and bottom('literacyPct', 'SEN') == 10 and 50 < L('literacyPct', 'SEN') < 51 and top('pm25', 'SEN') == 21 and top('remittancesPctGdp', 'SEN') == 33 and LY('remittancesPctGdp', 'SEN') == 2023 and LY('remittances', 'SEN') == 2023 and T(('eduSpendPctGdp', 'SEN'), ('outOfSchoolPrimary', 'SEN'), ('literacyPct', 'SEN'), ('pm25', 'SEN'), ('remittancesPctGdp', 'SEN')))
ml = S('malariaIncidence', 'SEN'); m = S('maternalMortality', 'SEN'); ms = S('measlesVaccPct', 'SEN')
C('senegal/health', 'tobacco 0.33–0.36 of 2000 (rank tied, not quoted); diabetes 12th lowest', 0.33 < L('tobaccoPct', 'SEN') / P('tobaccoPct', 'SEN', 2000) < 0.36 and bottom('diabetesPct', 'SEN') == 12 and T(('diabetesPct', 'SEN'),))
C('senegal/health', 'malaria < 1/6 of 2000 (2024), low 2009; undernourishment at its low (2024)', L('malariaIncidence', 'SEN') < ml[2000] / 6 and LY('malariaIncidence', 'SEN') == 2024 and mn(ml) == 2009 and mn(S('undernourishedPct', 'SEN')) == LY('undernourishedPct', 'SEN') == 2024)
C('senegal/health', 'nurses 8th lowest; beds 20th lowest; maternal low 2022, slightly higher 2023; u5 0.26–0.27 of 1990; measles below 2016 peak', bottom('nursesPer1000', 'SEN') == 8 and bottom('hospitalBedsPer1000', 'SEN') == 20 and mn(m) == 2022 and L('maternalMortality', 'SEN') > m[2022] and LY('maternalMortality', 'SEN') == 2023 and 0.26 < L('under5Mortality', 'SEN') / P('under5Mortality', 'SEN', 1990) < 0.27 and mx(ms) == 2016 and L('measlesVaccPct', 'SEN') < ms[2016] and T(('nursesPer1000', 'SEN'), ('hospitalBedsPer1000', 'SEN')))

# Guatemala
C('guatemala', 'remittances 9th in dollars, 13th by share > 20', top('remittances', 'GTM') == 9 and top('remittancesPctGdp', 'GTM') == 13 and L('remittancesPctGdp', 'GTM') > 20 and T(('remittances', 'GTM'), ('remittancesPctGdp', 'GTM')))
C('guatemala', 'national poverty 9th > 50; Gini 12th; R&D lowest; homicide 17th; revenue 12th lowest', top('povertyNationalPct', 'GTM') == 9 and L('povertyNationalPct', 'GTM') > 50 and top('gini', 'GTM') == 12 and bottom('rdSpendPctGdp', 'GTM') == 1 and top('homicideRate', 'GTM') == 17 and bottom('govRevenuePctGdp', 'GTM') == 12 and T(('povertyNationalPct', 'GTM'), ('gini', 'GTM'), ('rdSpendPctGdp', 'GTM'), ('homicideRate', 'GTM'), ('govRevenuePctGdp', 'GTM')))
C('guatemala', "men's participation 20th; accounts < 40; GDP 68th", top('lfpMale', 'GTM') == 20 and L('accountPct', 'GTM') < 40 and top('gdp', 'GTM') == 68 and T(('lfpMale', 'GTM'), ('gdp', 'GTM')))
st = S('stuntingPct', 'GTM'); rd = S('roadDeathsPer100k', 'GTM'); dp = S('dptVaccPct', 'GTM')
C('guatemala/health', 'stunting 5th > 45, lowest since first survey 1987 (2021)', top('stuntingPct', 'GTM') == 5 and untied('stuntingPct', 'GTM') and L('stuntingPct', 'GTM') > 45 and min(st) == 1987 and LY('stuntingPct', 'GTM') == 2021 and mn(st) == 2021)
C('guatemala/health', 'oop 22nd > 55; beds 9th lowest, < half of 1990; malaria < 2000/30', top('outOfPocketPct', 'GTM') == 22 and L('outOfPocketPct', 'GTM') > 55 and bottom('hospitalBedsPer1000', 'GTM') == 9 and L('hospitalBedsPer1000', 'GTM') < P('hospitalBedsPer1000', 'GTM', 1990) / 2 and L('malariaIncidence', 'GTM') < P('malariaIncidence', 'GTM', 2000) / 30 and T(('outOfPocketPct', 'GTM'), ('hospitalBedsPer1000', 'GTM')))
C('guatemala/health', 'road deaths series high (2019), > 5x the 2005 low; diabetes > 1 in 8; maternal 0.34–0.36 of 1990; u5 < 1990/3.5; DPT below 2012 peak; undernourishment at its low', mx(rd) == LY('roadDeathsPer100k', 'GTM') == 2019 and mn(rd) == 2005 and L('roadDeathsPer100k', 'GTM') > 5 * rd[2005] and L('diabetesPct', 'GTM') > 12.5 and 0.34 < L('maternalMortality', 'GTM') / P('maternalMortality', 'GTM', 1990) < 0.36 and L('under5Mortality', 'GTM') < P('under5Mortality', 'GTM', 1990) / 3.5 and mx(dp) == 2012 and L('dptVaccPct', 'GTM') < dp[2012] and mn(S('undernourishedPct', 'GTM')) == LY('undernourishedPct', 'GTM'))

# Romania
r = D('ROU') / B('ROU')
C('romania', 'shrinking; deaths exceed births by > 75,000; net emigration; 1.45–1.46 deaths per birth', GR('ROU') < 0 and D('ROU') - B('ROU') > 75000 and NM('ROU') < 0 and 1.45 < r < 1.46)
C('romania', 'industry jobs 10th > 30; budget 11th lowest < -8; remittances 22nd; arable 19th; GDP 40th; inflation 35th', top('empIndPct', 'ROU') == 10 and L('empIndPct', 'ROU') > 30 and bottom('budgetBalancePctGdp', 'ROU') == 11 and L('budgetBalancePctGdp', 'ROU') < -8 and top('remittances', 'ROU') == 22 and top('arableLandPct', 'ROU') == 19 and top('gdp', 'ROU') == 40 and top('inflationPct', 'ROU') == 35 and T(('empIndPct', 'ROU'), ('budgetBalancePctGdp', 'ROU'), ('remittances', 'ROU'), ('arableLandPct', 'ROU'), ('gdp', 'ROU'), ('inflationPct', 'ROU')))
ms = S('measlesVaccPct', 'ROU'); dp = S('dptVaccPct', 'ROU'); u = S('under5Mortality', 'ROU'); tb = S('tbIncidence', 'ROU')
C('romania/health', 'beds 8th (2022); measles = series low in 1988, 2023, 2024; DPT lowest in 2023 and 2024', top('hospitalBedsPer1000', 'ROU') == 8 and untied('hospitalBedsPer1000', 'ROU') and LY('hospitalBedsPer1000', 'ROU') == 2022 and years_eq('measlesVaccPct', 'ROU', min(ms.values())) == [1988, 2023, 2024] and years_eq('dptVaccPct', 'ROU', min(dp.values())) == [2023, 2024])
C('romania/health', 'u5 low 2021, up each year to 2024; tobacco 30th; TB peak 2002, < 1/3; maternal 0.10–0.11 of 1990', mn(u) == 2021 and rising([u[y] for y in range(2021, 2025)]) and LY('under5Mortality', 'ROU') == 2024 and top('tobaccoPct', 'ROU') == 30 and untied('tobaccoPct', 'ROU') and mx(tb) == 2002 and L('tbIncidence', 'ROU') < tb[2002] / 3 and 0.10 < L('maternalMortality', 'ROU') / P('maternalMortality', 'ROU', 1990) < 0.11)
C('romania/health', 'doctors, nurses and spending per head at series highs; doctors and nurses same year', all(mx(S(k, 'ROU')) == LY(k, 'ROU') and list(S(k, 'ROU').values()).count(L(k, 'ROU')) == 1 for k in ('doctorsPer1000', 'nursesPer1000', 'healthSpendPerCapita')) and LY('doctorsPer1000', 'ROU') == LY('nursesPer1000', 'ROU'))

# Netherlands
nat = B('NLD') - D('NLD')
C('netherlands', 'exports 6th, share 15th > 80; net migration > 15x natural increase', top('exports', 'NLD') == 6 and top('exportsPctGdp', 'NLD') == 15 and L('exportsPctGdp', 'NLD') > 80 and nat > 0 and NM('NLD') > 15 * nat and T(('exports', 'NLD'), ('exportsPctGdp', 'NLD')))
C('netherlands', 'wind and solar 4th of 95 (2025); hydro < 0.5', etop('wsShare', 'NLD') == 4 and max(EN['wsShare']['NLD']) == 2025 and en_rank('wsShare', 'NLD')[1] == 95 and EL('hydroShare', 'NLD') < 0.5)
C('netherlands', 'accounts 6th > 99; GDP per head 18th; remittances sent 7th; women MPs 20th', top('accountPct', 'NLD') == 6 and L('accountPct', 'NLD') > 99 and top('gdpPerCapita', 'NLD') == 18 and top('remittancesPaid', 'NLD') == 7 and top('womenParliamentPct', 'NLD') == 20 and T(('accountPct', 'NLD'), ('gdpPerCapita', 'NLD'), ('remittancesPaid', 'NLD'), ('womenParliamentPct', 'NLD')))
hp = S('healthSpendPerCapita', 'NLD'); bd = S('hospitalBedsPer1000', 'NLD'); ms = S('measlesVaccPct', 'NLD'); neo = S('neonatalMortality', 'NLD')
C('netherlands/health', 'spending per head 11th, record (2024); nurses > 10 (2022)', top('healthSpendPerCapita', 'NLD') == 11 and mx(hp) == LY('healthSpendPerCapita', 'NLD') == 2024 and L('nursesPer1000', 'NLD') > 10 and LY('nursesPer1000', 'NLD') == 2022 and T(('healthSpendPerCapita', 'NLD'),))
C('netherlands/health', 'beds lowest since 1990, < half of 1990 (2022); measles low in 2022–2024, series from 1980', min(bd) == 1990 and mn(bd) == LY('hospitalBedsPer1000', 'NLD') == 2022 and L('hospitalBedsPer1000', 'NLD') < bd[1990] / 2 and min(ms) == 1980 and years_eq('measlesVaccPct', 'NLD', min(ms.values())) == [2022, 2023, 2024])
C('netherlands/health', 'newborn unchanged since 2016, higher in 2015; tobacco < 0.6 of 2000', all(v == neo[2024] for y, v in neo.items() if y >= 2016) and neo[2015] > neo[2024] and L('tobaccoPct', 'NLD') < 0.6 * P('tobaccoPct', 'NLD', 2000))

print(', '.join(f'{v} {k}' for k, v in counts.items()))
report()
