# Independent check of the task 176 pages: hub (/country/<slug>/) and health page (/country/<slug>/health/) for
# Nepal, Niger, Venezuela, Australia, North Korea, Syria, Mali, Burkina Faso and Sri Lanka, and the hub only for
# Taiwan (no World Bank data, so no health page).
# Reads the ORIGINAL UN WPP / WUP, World Bank, Ember and Global Carbon Project files (never src/data/wpp, src/data/wdi,
# src/data/energy or the profiles) and the built pages in dist/. Checks:
#   1. every World Bank, UN and energy statistic row on every page (value, year, world rank) against the original files;
#   2. every cell of the yearly health tables against the original World Bank files;
#   3. every number in the JSON-LD (headline, descriptions, FAQ) appears on the page;
#   4. the claims each page makes in its text, recomputed from the original files, including the data gaps it names;
#   5. no world rank quoted in the text is shared with another country (ties would make the place arbitrary).
# Country facts are compared with their originals by check-facts and the hand checks by check-country-pages.
#   python3 scripts/verify/batch-176.py   (after npm run build)
import sys, re, html, json, csv
sys.path.insert(0, 'scripts/verify')
from _wdi import wdi, ECON, claim, report, ordn, page_text
import _wdi
import _un as U

COUNTRIES = [('nepal', 'NPL'), ('niger', 'NER'), ('venezuela', 'VEN'), ('australia', 'AUS'), ('north-korea', 'PRK'),
             ('syria', 'SYR'), ('mali', 'MLI'), ('burkina-faso', 'BFA'), ('sri-lanka', 'LKA'), ('taiwan', 'TWN')]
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
    kinds = (('hub', f'dist/country/{slug}/index.html'),) + ((('health', f'dist/country/{slug}/health/index.html'),) if iso != 'TWN' else ())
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

# Nepal
C('nepal', 'remittances: 3rd by share, 16th in dollars; untied', top('remittancesPctGdp', 'NPL') == 3 and top('remittances', 'NPL') == 16 and T(('remittancesPctGdp', 'NPL'), ('remittances', 'NPL')))
C('nepal', 'hydro 4th; fossil 0.0; hydro + wind/solar = 100', etop('hydroShare', 'NPL') == 4 and EL('fossilShare', 'NPL') < 0.05 and abs(EL('hydroShare', 'NPL') + EL('wsShare', 'NPL') - 100) < 0.05)
C('nepal', 'PM2.5 12th worst; savings 8th; current account surplus', top('pm25', 'NPL') == 12 and top('savingsPctGdp', 'NPL') == 8 and L('currentAccountPctGdp', 'NPL') > 0 and T(('pm25', 'NPL'), ('savingsPctGdp', 'NPL')))
nat = B('NPL') - D('NPL')
C('nepal', 'net emigration cancels most but not all natural increase', NM('NPL') < 0 and nat / 2 < -NM('NPL') < nat)
C('nepal', 'primary enrolment 7th', top('primaryEnrolPct', 'NPL') == 7 and untied('primaryEnrolPct', 'NPL'))
m = S('maternalMortality', 'NPL'); tb = S('tbIncidence', 'NPL'); stn = S('stuntingPct', 'NPL'); ml = S('malariaIncidence', 'NPL'); ms = S('measlesVaccPct', 'NPL')
C('nepal/health', 'maternal < 1/6 of 1990; TB 0.5–0.55 of 2000, 26th; oop 18th > 50', L('maternalMortality', 'NPL') < m[1990] / 6 and 0.5 < L('tbIncidence', 'NPL') / tb[2000] < 0.55 and top('tbIncidence', 'NPL') == 26 and top('outOfPocketPct', 'NPL') == 18 and L('outOfPocketPct', 'NPL') > 50 and T(('tbIncidence', 'NPL'), ('outOfPocketPct', 'NPL')))
C('nepal/health', 'stunting 0.34–0.37 of 1995; malaria 0 for 2021–24, >0 in 2020, peak 2002; tobacco < half; measles best in series', 0.34 < L('stuntingPct', 'NPL') / stn[1995] < 0.37 and all(ml[y] == 0 for y in range(2021, 2025)) and ml[2020] > 0 and mx(ml) == 2002 and L('tobaccoPct', 'NPL') < S('tobaccoPct', 'NPL')[2000] / 2 and mx(ms) == LY('measlesVaccPct', 'NPL') and list(ms.values()).count(max(ms.values())) == 1)

# Niger
C('niger', 'agriculture 1st share of GDP; farm jobs 3rd, 70–75%', top('agriPctGdp', 'NER') == 1 and top('empAgriPct', 'NER') == 3 and 70 < L('empAgriPct', 'NER') < 75 and T(('agriPctGdp', 'NER'), ('empAgriPct', 'NER')))
C('niger', 'electricity 6th lowest < 25; completion 3rd lowest < 50; literacy 2nd lowest', bottom('electricityAccessPct', 'NER') == 6 and L('electricityAccessPct', 'NER') < 25 and bottom('primaryCompletionPct', 'NER') == 3 and L('primaryCompletionPct', 'NER') < 50 and bottom('literacyPct', 'NER') == 2 and T(('electricityAccessPct', 'NER'), ('primaryCompletionPct', 'NER'), ('literacyPct', 'NER')))
r = B('NER') / D('NER')
C('niger', 'births 4.7–4.8 per death; migration < 2% of natural increase', 4.7 < r < 4.8 and abs(NM('NER')) < 0.02 * (B('NER') - D('NER')))
C('niger', 'inflation negative, 3rd lowest; GDP per head 7th lowest; women 13th; land 20th', L('inflationPct', 'NER') < 0 and bottom('inflationPct', 'NER') == 3 and bottom('gdpPerCapita', 'NER') == 7 and top('lfpFemale', 'NER') == 13 and top('landArea', 'NER') == 20 and T(('inflationPct', 'NER'), ('gdpPerCapita', 'NER'), ('lfpFemale', 'NER'), ('landArea', 'NER')))
u = S('under5Mortality', 'NER'); mat = S('maternalMortality', 'NER'); ml = S('malariaIncidence', 'NER'); ms = S('measlesVaccPct', 'NER')
C('niger/health', 'u5 2nd, < 1/3 of 1990, about one in nine; doctors lowest', top('under5Mortality', 'NER') == 2 and L('under5Mortality', 'NER') < u[1990] / 3 and 8.9 < 1000 / L('under5Mortality', 'NER') < 9.1 and bottom('doctorsPer1000', 'NER') == 1 and T(('under5Mortality', 'NER'), ('doctorsPer1000', 'NER')))
C('niger/health', 'malaria 7th, peak 2012; stunting 3rd > 45; spending per head 6th lowest; maternal 0.33–0.37 of 1990; measles below 2015 peak', top('malariaIncidence', 'NER') == 7 and mx(ml) == 2012 and top('stuntingPct', 'NER') == 3 and L('stuntingPct', 'NER') > 45 and bottom('healthSpendPerCapita', 'NER') == 6 and 0.33 < L('maternalMortality', 'NER') / mat[1990] < 0.37 and mx(ms) == 2015 and L('measlesVaccPct', 'NER') < ms[2015] and T(('malariaIncidence', 'NER'), ('stuntingPct', 'NER'), ('healthSpendPerCapita', 'NER')))

# Venezuela
C('venezuela', 'protected land > 50, 3rd; forest > 50%, area 15th', L('protectedLandPct', 'VEN') > 50 and top('protectedLandPct', 'VEN') == 3 and L('forestPct', 'VEN') > 50 and top('forestArea', 'VEN') == 15 and T(('protectedLandPct', 'VEN'), ('forestArea', 'VEN')))
C('venezuela', 'hydro 8th; wind/solar 0; hydro + fossil = 100', etop('hydroShare', 'VEN') == 8 and EL('wsShare', 'VEN') < 0.05 and abs(EL('hydroShare', 'VEN') + EL('fossilShare', 'VEN') - 100) < 0.05)
g = S('gdp', 'VEN')
C('venezuela', 'GDP 2025 below 2024; real growth positive', LY('gdp', 'VEN') == 2025 and g[2024] > g[2025] and L('gdpGrowthPct', 'VEN') > 0)
C('venezuela', 'inflation runs to 2025, highest, untied; PPP ends 2011; no budget, revenue or tax data', LY('inflationPct', 'VEN') == 2025 and top('inflationPct', 'VEN') == 1 and untied('inflationPct', 'VEN') and LY('gdpPerCapitaPpp', 'VEN') == 2011 and not S('budgetBalancePctGdp', 'VEN') and not S('govRevenuePctGdp', 'VEN') and not S('taxRevenuePctGdp', 'VEN'))
zero = ['NV.AGR.TOTL.ZS', 'NV.IND.TOTL.ZS', 'NV.IND.MANF.ZS', 'NV.SRV.TOTL.ZS', 'NE.CON.PRVT.ZS']
C('venezuela', 'sector shares and household consumption 0 for 1991–2011, ending 2011', all(max(wdi(c)['VEN']) == 2011 and all(wdi(c)['VEN'].get(y) == 0 for y in range(1991, 2012)) for c in zero))
sa = sorted((k for k in UNLIST if U.raw[k][Y]['ParentID'] == '931'), key=lambda k: -urb(k))
C('venezuela', 'fourth most urban in South America after URY, ARG, CHL; net emigration', sa[:4] == ['URY', 'ARG', 'CHL', 'VEN'] and NM('VEN') < 0 < B('VEN') - D('VEN'))
mat = S('maternalMortality', 'VEN'); und = S('undernourishedPct', 'VEN'); dpt = S('dptVaccPct', 'VEN'); u = S('under5Mortality', 'VEN'); ml = S('malariaIncidence', 'VEN'); ms = S('measlesVaccPct', 'VEN')
C('venezuela/health', 'maternal > 2.5x 1990, peak 2021; undernourishment 2.5 in 2009–13 (the minimum), peak 2019, falling since', L('maternalMortality', 'VEN') > 2.5 * mat[1990] and mx(mat) == 2021 and all(und[y] == 2.5 for y in range(2009, 2014)) and min(und.values()) == 2.5 and mx(und) == 2019 and falling(s_from('undernourishedPct', 'VEN', 2019)))
C('venezuela/health', 'DPT 12th lowest; 2015 equals series high; 2022 low since 2015; road 3rd, series high', bottom('dptVaccPct', 'VEN') == 12 and untied('dptVaccPct', 'VEN') and dpt[2015] == max(dpt.values()) and min(v for y, v in dpt.items() if y >= 2015) == dpt[2022] and top('roadDeathsPer100k', 'VEN') == 3 and untied('roadDeathsPer100k', 'VEN') and mx(S('roadDeathsPer100k', 'VEN')) == LY('roadDeathsPer100k', 'VEN'))
C('venezuela/health', 'u5 unchanged 2016–2024; spending from 2018; no tobacco; stunting 2009; doctors 2017; malaria peak 2019, < 1/4; measles between 2022 and 2019', all(u[y] == u[2024] for y in range(2016, 2025)) and u[2015] != u[2024] and min(S('healthSpendPctGdp', 'VEN')) == 2018 and not S('tobaccoPct', 'VEN') and LY('stuntingPct', 'VEN') == 2009 and LY('doctorsPer1000', 'VEN') == 2017 and mx(ml) == 2019 and L('malariaIncidence', 'VEN') < ml[2019] / 4 and ms[2022] < L('measlesVaccPct', 'VEN') < ms[2019])

# Australia
C('australia', 'migrants 9th, 29–33.4%; net arrivals', top('migrantStock', 'AUS') == 9 and untied('migrantStock', 'AUS') and 29 < L('migrantPct', 'AUS') < 33.4 and NM('AUS') > 0)
C('australia', 'density 5th lowest; land 6th; arable per person 2nd', dens_rank('AUS', True) == 5 and top('landArea', 'AUS') == 6 and top('arableHaPerPerson', 'AUS') == 2 and T(('landArea', 'AUS'), ('arableHaPerPerson', 'AUS')))
C('australia', 'CO2 per person 13th, total 16th; wind and solar 14th', etop('co2pc', 'AUS') == 13 and etop('co2', 'AUS') == 16 and etop('wsShare', 'AUS') == 14)
C('australia', 'women MPs 10th; GDP 15th; non-resident patents 7th', top('womenParliamentPct', 'AUS') == 10 and top('gdp', 'AUS') == 15 and top('patentsNonresident', 'AUS') == 7 and T(('womenParliamentPct', 'AUS'), ('gdp', 'AUS'), ('patentsNonresident', 'AUS')))
rd = S('roadDeathsPer100k', 'AUS'); tob = S('tobaccoPct', 'AUS'); ms = S('measlesVaccPct', 'AUS')
C('australia/health', 'nurses 7th; doctors 29th, > 1.8x 1990; road < half 2000; tobacco < half 2000; measles below 2022 peak', top('nursesPer1000', 'AUS') == 7 and top('doctorsPer1000', 'AUS') == 29 and L('doctorsPer1000', 'AUS') / V('doctorsPer1000', 'AUS', 1990) > 1.8 and L('roadDeathsPer100k', 'AUS') < rd[2000] / 2 and L('tobaccoPct', 'AUS') < tob[2000] / 2 and mx(ms) == 2022 and L('measlesVaccPct', 'AUS') < ms[2022] and T(('nursesPer1000', 'AUS'), ('doctorsPer1000', 'AUS')))
C('australia/health', 'spending per person 9th, share 25th; u5 < 0.4 of 1990', top('healthSpendPerCapita', 'AUS') == 9 and top('healthSpendPctGdp', 'AUS') == 25 and L('under5Mortality', 'AUS') / V('under5Mortality', 'AUS', 1990) < 0.4 and T(('healthSpendPerCapita', 'AUS'), ('healthSpendPctGdp', 'AUS')))

# North Korea
NOECON = ['NY.GDP.MKTP.CD', 'NY.GDP.PCAP.CD', 'FP.CPI.TOTL.ZG', 'NE.EXP.GNFS.CD', 'NE.IMP.GNFS.CD']
C('north-korea', 'no GDP, income, inflation, export or import data; FDI and ILO jobs present', all(not wdi(c).get('PRK') for c in NOECON) and S('fdiInflows', 'PRK') and S('lfpFemale', 'PRK'))
C('north-korea', "women's participation 6th; farm jobs 20th; forest 24th, 62–66.7%; hydro 26th", top('lfpFemale', 'PRK') == 6 and top('empAgriPct', 'PRK') == 20 and top('forestPct', 'PRK') == 24 and 62 < L('forestPct', 'PRK') < 200 / 3 and etop('hydroShare', 'PRK') == 26 and T(('lfpFemale', 'PRK'), ('empAgriPct', 'PRK'), ('forestPct', 'PRK')))
net = S('internetPct', 'PRK')
C('north-korea', 'mobile 2nd lowest; internet series ends 2004, all zeros; resident patents 13th; births > deaths', bottom('mobilePer100', 'PRK') == 2 and untied('mobilePer100', 'PRK') and max(net) == 2004 and all(v == 0 for v in net.values()) and top('patentsResident', 'PRK') == 13 and untied('patentsResident', 'PRK') and B('PRK') > D('PRK'))
u = S('under5Mortality', 'PRK'); und = S('undernourishedPct', 'PRK'); mat = S('maternalMortality', 'PRK')
C('north-korea/health', 'u5 1994 < 45, 1995 > 100, > 95 to 2002, 2003 < 35; record low now', u[1994] < 45 and u[1995] > 100 and all(u[y] > 95 for y in range(1995, 2003)) and u[2003] < 35 and mn(u) == 2024 and list(u.values()).count(u[2024]) == 1)
C('north-korea/health', 'undernourishment ends 2018, 3rd, low 2003; beds 3rd (2018); doctors 2017', max(und) == 2018 and top('undernourishedPct', 'PRK') == 3 and untied('undernourishedPct', 'PRK') and mn(und) == 2003 and top('hospitalBedsPer1000', 'PRK') == 3 and untied('hospitalBedsPer1000', 'PRK') and LY('hospitalBedsPer1000', 'PRK') == 2018 and LY('doctorsPer1000', 'PRK') == 2017)
C('north-korea/health', 'no spending or TB series; maternal peak 2002, now between 1990 and peak; tobacco < 1/1.9 of 2000', not S('healthSpendPctGdp', 'PRK') and not S('healthSpendPerCapita', 'PRK') and not S('outOfPocketPct', 'PRK') and not S('tbIncidence', 'PRK') and mx(mat) == 2002 and mat[1990] < L('maternalMortality', 'PRK') < mat[2002] and L('tobaccoPct', 'PRK') < S('tobaccoPct', 'PRK')[2000] / 1.9)

# Syria
C('syria', 'GDP ends 2022, inflation 2019, remittances 2010; no budget/revenue/tax', LY('gdp', 'SYR') == 2022 and LY('inflationPct', 'SYR') == 2019 and LY('remittances', 'SYR') == 2010 and not S('budgetBalancePctGdp', 'SYR') and not S('govRevenuePctGdp', 'SYR') and not S('taxRevenuePctGdp', 'SYR'))
C('syria', 'agriculture 2nd; farmland 15th; withdrawals 13th > 190', top('agriPctGdp', 'SYR') == 2 and top('agriLandPct', 'SYR') == 15 and top('freshwaterWithdrawPct', 'SYR') == 13 and L('freshwaterWithdrawPct', 'SYR') > 190 and T(('agriPctGdp', 'SYR'), ('agriLandPct', 'SYR'), ('freshwaterWithdrawPct', 'SYR')))
C('syria', "women's participation 4th lowest; women MPs 12th lowest; youth unemployment 17th", bottom('lfpFemale', 'SYR') == 4 and bottom('womenParliamentPct', 'SYR') == 12 and top('youthUnemploymentPct', 'SYR') == 17 and T(('lfpFemale', 'SYR'), ('womenParliamentPct', 'SYR'), ('youthUnemploymentPct', 'SYR')))
r = B('SYR') / D('SYR')
C('syria', 'net arrivals; 4.9–5 births per death', NM('SYR') > 0 and 4.9 < r < 5)
und = S('undernourishedPct', 'SYR'); u = S('under5Mortality', 'SYR'); oop = S('outOfPocketPct', 'SYR'); dpt = S('dptVaccPct', 'SYR'); rd = S('roadDeathsPer100k', 'SYR'); dia = S('diabetesPct', 'SYR')
C('syria/health', 'undernourishment 5th; low 2009; 15 rises in a row to 2024', top('undernourishedPct', 'SYR') == 5 and untied('undernourishedPct', 'SYR') and mn(und) == 2009 and rising(s_from('undernourishedPct', 'SYR', 2009)) and len(s_from('undernourishedPct', 'SYR', 2009)) == 16)
C('syria/health', 'u5 2015/2010 1.9–2; record low now', 1.9 < u[2015] / u[2010] < 2 and mn(u) == 2024 and list(u.values()).count(u[2024]) == 1)
C('syria/health', 'oop 5th and series high; spending share 10th lowest', top('outOfPocketPct', 'SYR') == 5 and mx(oop) == LY('outOfPocketPct', 'SYR') and bottom('healthSpendPctGdp', 'SYR') == 10 and T(('outOfPocketPct', 'SYR'), ('healthSpendPctGdp', 'SYR')))
C('syria/health', 'DPT low since 2000 in 2013 and 2015; now between that low and 1990', [y for y, v in sorted(dpt.items()) if y >= 2000 and v == min(x for yy, x in dpt.items() if yy >= 2000)] == [2013, 2015] and dpt[1990] > L('dptVaccPct', 'SYR') > dpt[2013])
C('syria/health', 'no tobacco; stunting last 2010; diabetes > 1.9x 2011; road peak 2016', not S('tobaccoPct', 'SYR') and LY('stuntingPct', 'SYR') == 2010 and L('diabetesPct', 'SYR') / dia[2011] > 1.9 and mx(rd) == 2016 and L('roadDeathsPer100k', 'SYR') < rd[2016])

# Mali
r = B('MLI') / D('MLI')
C('mali', 'over a million births; 4.5–4.75 per death', B('MLI') > 1e6 and 4.5 < r < 4.75)
C('mali', 'electricity < 50, 15th lowest; out of school 9th; completion 8th lowest < 50', L('electricityAccessPct', 'MLI') < 50 and bottom('electricityAccessPct', 'MLI') == 15 and top('outOfSchoolPrimary', 'MLI') == 9 and bottom('primaryCompletionPct', 'MLI') == 8 and L('primaryCompletionPct', 'MLI') < 50 and T(('electricityAccessPct', 'MLI'), ('outOfSchoolPrimary', 'MLI'), ('primaryCompletionPct', 'MLI')))
C('mali', 'farm jobs 12th; agriculture share 11th; GDP per head 21st lowest; extreme poverty 25th, > 1/3; land 23rd', top('empAgriPct', 'MLI') == 12 and top('agriPctGdp', 'MLI') == 11 and bottom('gdpPerCapita', 'MLI') == 21 and top('povertyExtremePct', 'MLI') == 25 and L('povertyExtremePct', 'MLI') > 100 / 3 and top('landArea', 'MLI') == 23 and T(('empAgriPct', 'MLI'), ('agriPctGdp', 'MLI'), ('gdpPerCapita', 'MLI'), ('povertyExtremePct', 'MLI'), ('landArea', 'MLI')))
ml = S('malariaIncidence', 'MLI'); mat = S('maternalMortality', 'MLI'); u = S('under5Mortality', 'MLI'); nur = S('nursesPer1000', 'MLI'); und = S('undernourishedPct', 'MLI'); oop = S('outOfPocketPct', 'MLI')
C('mali/health', 'malaria 3rd, peak 2013; maternal 0.33–0.35 of 1990, 16th; u5 13th, < 1/3 of 1990, 13.5–14.5', top('malariaIncidence', 'MLI') == 3 and mx(ml) == 2013 and 0.33 < L('maternalMortality', 'MLI') / mat[1990] < 0.35 and top('maternalMortality', 'MLI') == 16 and top('under5Mortality', 'MLI') == 13 and L('under5Mortality', 'MLI') < u[1990] / 3 and 13.5 < 1000 / L('under5Mortality', 'MLI') < 14.5 and T(('malariaIncidence', 'MLI'), ('maternalMortality', 'MLI'), ('under5Mortality', 'MLI')))
C('mali/health', 'nurses 4th lowest (2023), 2022 > 1.5x; undernourishment min in 2019 and 2020 only, now > 2.5x; oop low 2019, +15 points', bottom('nursesPer1000', 'MLI') == 4 and untied('nursesPer1000', 'MLI') and LY('nursesPer1000', 'MLI') == 2023 and nur[2022] > 1.5 * L('nursesPer1000', 'MLI') and [y for y, v in und.items() if v == min(und.values())] == [2019, 2020] and L('undernourishedPct', 'MLI') > 2.5 * und[2019] and mn(oop) == 2019 and L('outOfPocketPct', 'MLI') > oop[2019] + 15 and oop[2022] > L('outOfPocketPct', 'MLI') and LY('outOfPocketPct', 'MLI') == 2023)

# Burkina Faso
C('burkina-faso', 'basic water ~50, 4th lowest; sanitation 18th lowest; electricity 33–34.5, 8th lowest; wind and solar 45th', bottom('basicWaterPct', 'BFA') == 4 and abs(L('basicWaterPct', 'BFA') - 50) < 0.5 and bottom('basicSanitationPct', 'BFA') == 18 and bottom('electricityAccessPct', 'BFA') == 8 and 33 < L('electricityAccessPct', 'BFA') < 34.5 and etop('wsShare', 'BFA') == 45 and T(('basicWaterPct', 'BFA'), ('basicSanitationPct', 'BFA'), ('electricityAccessPct', 'BFA')))
C('burkina-faso', 'out of school 11th; completion 2nd lowest, 35–40; extreme poverty 15th; GDP per head 19th lowest; women 25th; inflation < 0, 6th lowest', top('outOfSchoolPrimary', 'BFA') == 11 and bottom('primaryCompletionPct', 'BFA') == 2 and 35 < L('primaryCompletionPct', 'BFA') < 40 and top('povertyExtremePct', 'BFA') == 15 and bottom('gdpPerCapita', 'BFA') == 19 and top('lfpFemale', 'BFA') == 25 and L('inflationPct', 'BFA') < 0 and bottom('inflationPct', 'BFA') == 6 and T(('outOfSchoolPrimary', 'BFA'), ('primaryCompletionPct', 'BFA'), ('povertyExtremePct', 'BFA'), ('gdpPerCapita', 'BFA'), ('lfpFemale', 'BFA'), ('inflationPct', 'BFA')))
ml = S('malariaIncidence', 'BFA'); h = S('healthSpendPctGdp', 'BFA'); u = S('under5Mortality', 'BFA'); tob = S('tobaccoPct', 'BFA'); doc = S('doctorsPer1000', 'BFA'); mat = S('maternalMortality', 'BFA')
C('burkina-faso/health', 'malaria 2nd, < 0.6 of 2000; spending share series high, up every year 2019–2023; u5 11th, < 0.4 of 1990', top('malariaIncidence', 'BFA') == 2 and L('malariaIncidence', 'BFA') < 0.6 * ml[2000] and mx(h) == LY('healthSpendPctGdp', 'BFA') and rising(s_from('healthSpendPctGdp', 'BFA', 2019)) and len(s_from('healthSpendPctGdp', 'BFA', 2019)) == 5 and top('under5Mortality', 'BFA') == 11 and L('under5Mortality', 'BFA') < 0.4 * u[1990] and T(('malariaIncidence', 'BFA'), ('under5Mortality', 'BFA')))
C('burkina-faso/health', 'tobacco < 0.4 of 2000; doctors > 3x 2010 (2022); maternal 0.3–1/3 of 1990; road 21st', L('tobaccoPct', 'BFA') < 0.4 * tob[2000] and L('doctorsPer1000', 'BFA') / doc[2010] > 3 and LY('doctorsPer1000', 'BFA') == 2022 and 0.3 < L('maternalMortality', 'BFA') / mat[1990] < 1 / 3 and top('roadDeathsPer100k', 'BFA') == 21 and untied('roadDeathsPer100k', 'BFA'))

# Sri Lanka
C('sri-lanka', 'inflation < 0, 2nd lowest; growth > 0; education 13th lowest; tax 22nd lowest; budget 10th lowest', L('inflationPct', 'LKA') < 0 and bottom('inflationPct', 'LKA') == 2 and L('gdpGrowthPct', 'LKA') > 0 and bottom('eduSpendPctGdp', 'LKA') == 13 and bottom('taxRevenuePctGdp', 'LKA') == 22 and bottom('budgetBalancePctGdp', 'LKA') == 10 and T(('inflationPct', 'LKA'), ('eduSpendPctGdp', 'LKA'), ('taxRevenuePctGdp', 'LKA'), ('budgetBalancePctGdp', 'LKA')))
C('sri-lanka', 'urban < 25; density 37th; renewables > 50; hydro 20th; renewables + fossil ~ 100; women MPs 21st lowest', urb('LKA') < 25 and dens_rank('LKA') == 37 and EL('renShare', 'LKA') > 50 and etop('hydroShare', 'LKA') == 20 and abs(EL('renShare', 'LKA') + EL('fossilShare', 'LKA') - 100) < 0.2 and bottom('womenParliamentPct', 'LKA') == 21 and untied('womenParliamentPct', 'LKA'))
ml = S('malariaIncidence', 'LKA'); u = S('under5Mortality', 'LKA'); oop = S('outOfPocketPct', 'LKA'); stn = S('stuntingPct', 'LKA')
C('sri-lanka/health', 'malaria 0 every year 2012–2024, > 0 in 2011; u5 record low, 0.24–0.27 of 1990', all(ml[y] == 0 for y in range(2012, 2025)) and ml[2011] > 0 and mn(u) == 2024 and 0.24 < L('under5Mortality', 'LKA') / u[1990] < 0.27)
C('sri-lanka/health', 'oop series high, 24th, low 2020; stunting low 2021, higher each survey since, last 2024; beds 42nd; TB < half 2000; maternal < 1/3 of 1990', mx(oop) == LY('outOfPocketPct', 'LKA') and top('outOfPocketPct', 'LKA') == 24 and mn(oop) == 2020 and mn(stn) == 2021 and rising(s_from('stuntingPct', 'LKA', 2021)) and LY('stuntingPct', 'LKA') == 2024 and top('hospitalBedsPer1000', 'LKA') == 42 and L('tbIncidence', 'LKA') < V('tbIncidence', 'LKA', 2000) / 2 and L('maternalMortality', 'LKA') < V('maternalMortality', 'LKA', 1990) / 3 and T(('outOfPocketPct', 'LKA'), ('hospitalBedsPer1000', 'LKA')))

# Taiwan
r = D('TWN') / B('TWN')
C('taiwan', 'not in the World Bank files; shrinking; 1.65–1.75 deaths per birth', 'TWN' not in W('gdp') and 'TWN' not in ECON and GR('TWN') < 0 and 1.65 < r < 1.75)
C('taiwan', 'fossil share 12th; generation 18th; CO2 per person 23rd, total 26th; density 18th', etop('fossilShare', 'TWN') == 12 and etop('gen', 'TWN') == 18 and etop('co2pc', 'TWN') == 23 and etop('co2', 'TWN') == 26 and dens_rank('TWN') == 18)
C('taiwan', 'Seat of government label, no World Bank source named (page, CSV)', 'Seat of government' in pages[('taiwan', 'hub')] and 'World Bank' not in open('dist/data/taiwan-profile.csv', encoding='utf-8').read() and 'UN / World Bank' not in pages[('taiwan', 'hub')] and 'World Development Indicators</a>' not in open('dist/country/taiwan/index.html', encoding='utf-8').read() and 'does not endorse' not in pages[('taiwan', 'hub')])

print(', '.join(f'{v} {k}' for k, v in counts.items()))
report()
