# Run after `npm run build`: python3 scripts/verify/econ-batch1.py
# Independent check of the economy pages for Saudi Arabia, the UAE, Singapore, Malaysia and Thailand (task 128):
# reads the ORIGINAL World Bank zips (data/raw/wdi/), never the site's generated data, and
# confirms every figure in the text, Key facts, tables and CSVs, plus the claims behind each sentence.
import csv, io, zipfile, gzip, re, html, sys, json

def wdi(code):
    with zipfile.ZipFile(f'data/raw/wdi/{code}.zip') as z:
        n = z.namelist()
        lines = z.read([x for x in n if x.startswith('API_')][0]).decode('utf-8-sig').splitlines()
        meta = list(csv.DictReader(io.StringIO(z.read([x for x in n if x.startswith('Metadata_Country')][0]).decode('utf-8-sig'))))
    i = next(k for k, l in enumerate(lines) if l.startswith('"Country Name"'))
    return ({r['Country Code']: {int(k): float(v) for k, v in r.items() if k and k.isdigit() and v not in ('', None)} for r in csv.DictReader(io.StringIO('\n'.join(lines[i:])))},
            {m['Country Code']: m for m in meta if m['Region']})

G, econ = wdi('NY.GDP.MKTP.CD'); PC, _ = wdi('NY.GDP.PCAP.CD'); PPP, _ = wdi('NY.GDP.PCAP.PP.CD'); GR, _ = wdi('NY.GDP.MKTP.KD.ZG')
INF, _ = wdi('FP.CPI.TOTL.ZG'); UN, _ = wdi('SL.UEM.TOTL.ZS'); REM, _ = wdi('BX.TRF.PWKR.CD.DT'); REMP, _ = wdi('BX.TRF.PWKR.DT.GD.ZS'); NET, _ = wdi('IT.NET.USER.ZS')
pop = {}
with gzip.open('data/raw/un-wpp-2024/WPP2024_Demographic_Indicators_Medium.csv.gz', 'rt', encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        if r['Variant'] == 'Medium' and r['Time'] == '2025' and (r['ISO3_code'] in ('USA',) or r['Location'] == 'World'):
            pop[r['ISO3_code'] or 'WORLD'] = float(r['TPopulation1July'])

usd = lambda v: f"${v/1e12:.2f} trillion" if v >= 1e12 else f"${v/1e9:.1f} billion" if v >= 1e9 else f"${v/1e6:.1f} million"
whole = lambda v: f"${round(v):,}"
intd = lambda v: f"Int${round(v):,}"
p1 = lambda v: f"{v:.1f}%"
sp = lambda v: ('+' if round(v, 1) > 0 else '') + f"{v:.1f}%"
ordn = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1:'st',2:'nd',3:'rd'}.get(n % 10, 'th')}"
L = 2025
rank = lambda src, c, y=L: [k for k, _ in sorted([(k, s[y]) for k, s in src.items() if k in econ and y in s], key=lambda x: -x[1])].index(c) + 1
last = lambda src, c: (max(src[c]), src[c][max(src[c])])
ok = 0; bad = []

def page(slug):
    p = open(f'dist/country/{slug}/economy/index.html').read()
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', p, flags=re.S))))
    return p, t
def expect(t, slug, d):
    global ok
    for k, v in d.items():
        if v in t: ok += 1
        else: bad.append(f'{slug}: {k} {v} not on the page')
def claim(slug, k, c):
    global ok
    if c: ok += 1
    else: bad.append(f'{slug}: claim false: {k}')
def common(slug, c, years):
    """Figures every page shows (Key facts, cards, table, CSV)."""
    global ok
    p, t = page(slug)
    iy, iv = last(INF, c)
    d = {'GDP': usd(G[c][L]), 'GDP per person': whole(PC[c][L]), 'growth': sp(GR[c][L]), 'inflation': p1(iv), 'share of world': p1(G[c][L] / G['WLD'][L] * 100),
         'GDP rank': ordn(rank(G, c)), 'PPP': intd(PPP[c][L]), 'unemployment': p1(UN[c][L]), 'internet': p1(last(NET, c)[1]), **({'remittances': usd(last(REM, c)[1])} if REM.get(c) else {})}
    expect(t, slug, d)
    for tr in re.findall(r'<tr[^>]*data-year="(\d{4})"[^>]*>(.*?)</tr>', p, re.S):
        y = int(tr[0]); cells = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr[1], re.S)]
        want = [f"{G[c][y]/1e9:.1f}" if y in G[c] else '–', whole(PC[c][y]) if y in PC[c] else '–', sp(GR[c][y]) if y in GR[c] else '–', p1(INF[c][y]) if y in INF[c] else '–', p1(REMP[c][y]) if y in REMP[c] else '–']
        if cells == want: ok += 1
        else: bad.append(f'{slug} table {y}: {cells} ≠ {want}')
    rows = [l for l in open(f'dist/data/{slug}-economy.csv').read().splitlines() if l and not l.startswith('#')][1:]
    for l in rows:
        f = l.split(','); y = int(f[0])
        for i, src in enumerate([G, PC, PPP, GR, INF, UN, REM, REMP, NET]):
            w = src[c].get(y)
            if (w is None and f[i + 1] == '') or (w is not None and float(f[i + 1]) == w): ok += 1
            else: bad.append(f'{slug} CSV {y} col {i+1}')
    return t

g7 = ['USA', 'GBR', 'DEU', 'JPN', 'FRA', 'ITA', 'CAN']
neg = lambda c: [y for y in sorted(GR[c]) if GR[c][y] < 0]
highest_since = lambda src, c, y: max(k for k in src[c] if k < y and src[c][k] > src[c][y])

below_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] < S[c][y])
above_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] > S[c][y])
order = lambda S, y, keep=lambda k: True: [k for k, _ in sorted([(k, v[y]) for k, v in S.items() if k in econ and y in v and keep(k)], key=lambda x: -x[1])]

below_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] < S[c][y])
above_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] > S[c][y])
order = lambda S, y, keep=lambda k: True: [k for k, _ in sorted([(k, v[y]) for k, v in S.items() if k in econ and y in v and keep(k)], key=lambda x: -x[1])]

below_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] < S[c][y])
above_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] > S[c][y])
order = lambda S, y, keep=lambda k: True: [k for k, _ in sorted([(k, v[y]) for k, v in S.items() if k in econ and y in v and keep(k)], key=lambda x: -x[1])]

below_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] < S[c][y])
above_since = lambda S, c, y: max(k for k in S[c] if k < y and S[c][k] > S[c][y])
order = lambda S, y, keep=lambda k: True: [k for k, _ in sorted([(k, v[y]) for k, v in S.items() if k in econ and y in v and keep(k)], key=lambda x: -x[1])]

SEA = ['BRN', 'IDN', 'KHM', 'LAO', 'MMR', 'MYS', 'PHL', 'SGP', 'THA', 'TLS', 'VNM']  # UN M49 South-eastern Asia

# ---------- Saudi Arabia ----------
s, c = 'saudi-arabia', 'SAU'; t = common(s, c, None)
mena = order(G, L, lambda k: econ[k]['Region'] == 'Middle East & North Africa')
pp = max(PC[c], key=PC[c].get)
expect(t, s, {'ISR': usd(G['ISR'][L]), 'ARE': usd(G['ARE'][L]), 'g2024': p1(GR[c][2024]), 'g2023': p1(GR[c][2023]), 'g2022': p1(GR[c][2022]), 'g1982': p1(abs(GR[c][1982])), 'unemp 2020': p1(UN[c][2020]),
              'pc peak': whole(PC[c][pp]), 'pc rank': ordn(rank(PC, c))})
claim(s, '19th, largest in MENA; ISR, ARE next at under half', rank(G, c) == 19 and mena[:3] == [c, 'ISR', 'ARE'] and G['ISR'][L] < G[c][L] / 2)
claim(s, 'record GDP; per person peak 2022', max(G[c], key=G[c].get) == L and pp == 2022)
claim(s, '2022 best since 1976; latest best since 2022', above_since(GR, c, 2022) == 1976 and above_since(GR, c, L) == 2022)
claim(s, 'unemployment record low since 1991, down 5 years', min(UN[c], key=UN[c].get) == L and min(UN[c]) == 1991 and all(UN[c][y] < UN[c][y - 1] for y in range(2021, L + 1)))
claim(s, '1982-85 declines, 1982 worst', all(GR[c][y] < 0 for y in (1982, 1983, 1984, 1985)) and min(GR[c], key=GR[c].get) == 1982)

# ---------- UAE ----------
s, c = 'united-arab-emirates', 'ARE'
t = common(s, c, None)
r25 = order(G, L); p25 = order(PC, L); pp = max((y for y in PC[c] if y < L), key=PC[c].get)
expect(t, s, {'rank': f"ranking {ordn(r25.index(c) + 1)} in the world", 'pc peak': whole(PC[c][pp]), 'g2020': p1(abs(GR[c][2020])), 'g2021': p1(GR[c][2021]), 'g2022': p1(GR[c][2022]), 'g2023': p1(GR[c][2023]),
              'g2024': p1(GR[c][2024]), 'g1986': sp(GR[c][1986]), 'unemp': p1(UN[c][L])})
claim(s, 'latest GDP is for 2025', max(G[c]) == L)
claim(s, '27th by GDP and per person in 2025', r25.index(c) + 1 == 27 and p25.index(c) + 1 == 27)
claim(s, 'record GDP; per person just past the 2013 peak; 1986 worst', max(G[c], key=G[c].get) == L and pp == 2013 and PC[c][2013] < PC[c][L] < 1.01 * PC[c][2013] and min(GR[c], key=GR[c].get) == 1986)
claim(s, 'inflation 2025 lowest since 2021; no remittances', max(INF[c]) == L and below_since(INF, c, L) == 2021 and not REM.get(c))

# ---------- Singapore ----------
s, c = 'singapore', 'SGP'; t = common(s, c, None)
seaR = [k for k, _ in sorted([(k, G[k][L]) for k in SEA if L in G.get(k, {})], key=lambda x: -x[1])]
expect(t, s, {'g2024': p1(GR[c][2024]), 'g2023': p1(GR[c][2023]), 'g2020': sp(GR[c][2020]), 'gdp 2000': usd(G[c][2000]), 'times': f"about {int(G[c][L] / G[c][2000])} times", 'infl 2022': p1(INF[c][2022]), 'pc rank': f"{ordn(rank(PC, c))} in the world in dollars"})
claim(s, 'first at PPP, 7th in dollars after MCO LUX BMU IRL CHE CYM', order(PPP, L)[0] == c and order(PC, L)[:7] == ['MCO', 'LUX', 'BMU', 'IRL', 'CHE', 'CYM', c])
claim(s, '28th, second in SE Asia', rank(G, c) == 28 and seaR[:2] == ['IDN', c])
claim(s, 'five declines since 1961', neg(c) == [1964, 1985, 1998, 2001, 2020] and min(GR[c]) == 1961)
claim(s, 'inflation lowest since 2020', below_since(INF, c, L) == 2020)

# ---------- Malaysia ----------
s, c = 'malaysia', 'MYS'; t = common(s, c, None)
ny = max(NET[c]); netr = order(NET, ny).index(c) + 1
expect(t, s, {'g2024': p1(GR[c][2024]), 'g2023': p1(GR[c][2023]), 'g2022': p1(GR[c][2022]), 'g1998': sp(GR[c][1998]), 'infl 2022': p1(INF[c][2022]), 'net rank': f"{ordn(netr)} highest among the {len(order(NET, ny))} economies",
              'rem rank': ordn(rank(REM, c)), 'rem %': p1(REMP[c][L]), 'pc rank': ordn(rank(PC, c))})
claim(s, '34th, record GDP, ~5x 2000', rank(G, c) == 34 and max(G[c], key=G[c].get) == L and 5 < G[c][L] / G[c][2000] < 5.1)
claim(s, 'growth >5% in 2024 and 2025, last before that 2022; inflation lowest since 2020', GR[c][L] > 5 and GR[c][L - 1] > 5 and max(y for y in GR[c] if y < L - 1 and GR[c][y] > 5) == 2022 and below_since(INF, c, L) == 2020)
claim(s, 'declines 1985, 1998, 2009, 2020; 1998 worst', neg(c) == [1985, 1998, 2009, 2020] and min(GR[c], key=GR[c].get) == 1998)

# ---------- Thailand ----------
s, c = 'thailand', 'THA'; t = common(s, c, None)
uasc = [k for k, _ in sorted([(k, v[L]) for k, v in UN.items() if k in econ and L in v], key=lambda x: x[1])]
seaR = [k for k, _ in sorted([(k, G[k][L]) for k in SEA if L in G.get(k, {})], key=lambda x: -x[1])]
yrs = range(2021, L + 1)
expect(t, s, {'infl 2022': p1(INF[c][2022]), 'g1997': p1(abs(GR[c][1997])), 'g1998': p1(abs(GR[c][1998])), 'gmin': p1(min(GR[c][y] for y in yrs)), 'gmax': p1(max(GR[c][y] for y in yrs)),
              'u rank': ordn(uasc.index(c) + 1), 'rem rank': ordn(rank(REM, c))})
claim(s, 'deflation in 2025; earlier 2009, 2015, 2020', [y for y in INF[c] if INF[c][y] < 0][-4:] == [2009, 2015, 2020, L])
claim(s, '4th lowest unemployment', uasc.index(c) == 3)
claim(s, 'growth 0-3% since 2021; slower than five neighbours', all(0 < GR[c][y] < 3 for y in yrs) and all(GR[k][L] > GR[c][L] for k in ('IDN', 'MYS', 'PHL', 'SGP', 'VNM')))
claim(s, '30th, third in SE Asia; 1998 worst', rank(G, c) == 30 and seaR[:3] == ['IDN', 'SGP', c] and min(GR[c], key=GR[c].get) == 1998)
claim(s, 'remittances almost 2x 2015 (1.95-2x)', 1.95 * REM[c][2015] < REM[c][L] < 2 * REM[c][2015])

print(f'{ok} checks matched the original World Bank files.')
if bad:
    print('PROBLEMS:'); [print('  ✗', b) for b in bad]; sys.exit(1)
