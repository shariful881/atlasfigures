# Run after `npm run build`: python3 scripts/verify/belize.py
# Independent check of every figure on /country/belize/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'BLZ'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/belize.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); S = lambda a, b: range(a, b + 1); sr = f"{mf(I):.1f}"
ca = countries(y, 0, {'916'})
by = lambda key: sorted(ca, key=lambda k: -key(k))
assert len(ca) == 8 and by(lambda k: f(k, y, 'PopDensity'))[-1] == I and by(lambda k: f(k, y, 'PopDensity'))[0] == 'SLV'
assert by(lambda k: urban(k)[y])[-1] == I and by(lambda k: f(k, y, 'PopGrowthRate'))[:3] == ['HND', 'GTM', I] and by(mf)[0] == I
assert U[1950] > 50 and all(U[yr] < 50 for yr in S(1984, 2050)) and U[1983] >= 50
assert all(NM(yr) < 0 for yr in list(S(1950, 1964)) + list(S(1969, 1994))) and all(NM(yr) > 0 for yr in list(S(1965, 1968)) + list(S(1995, 2018)))
import itertools
runs = []; yr0 = 1950
for k, g in itertools.groupby(R, key=lambda yr: (NM(yr) > 0) - (NM(yr) < 0)):
    g = list(g); runs.append((k, g[0], g[-1]))
assert runs == [(-1,1950,1964),(1,1965,1968),(-1,1969,1994),(1,1995,2018),(-1,2019,2019),(1,2020,2020),(-1,2021,2021),(1,2022,2037),(-1,2038,2047),(1,2048,2048),(-1,2049,2100)], runs
assert f(I, y, 'PopGrowthRate') > f('NIC', y, 'PopGrowthRate') and p1(f(I, y, 'PopGrowthRate')) == p1(f('NIC', y, 'PopGrowthRate'))
assert min(R, key=NM) == 1974 and max(R, key=NM) == 2022 and max(R, key=B) == 2018
assert all(F(yr, 'TFR') < 2.1 for yr in S(2020, 2100)) and F(2019, 'TFR') >= 2.1
assert max(R, key=lambda yr: P(I, yr)) == 2063 and all(D(yr) > B(yr) for yr in S(2064, 2100)) and all(B(yr) >= D(yr) for yr in S(1950, 2063))
assert 6 < P(I, y) / P(I, 1950) < 6.5
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'slv': f"El Salvador, the densest, has {c(f('SLV', y, 'PopDensity'))}",
 'ans': f"at just {c(f(I, y, 'PopDensity'))} per km², the lowest density in Central America, with a minority, {p1(U[y])}",
 'u': f"shows {p1(U[1950])} urban for 1950 against {p1(U[y])} now", 'out': f"largest {c(-NM(1974))} in 1974", 'in': f"{c(NM(2019))} in 2019, +{c(NM(2020))} in 2020, {c(NM(2021))} in 2021, then the record gain of {c(NM(2022))} in 2022",
 'g': f"Third in Central America at {p1(f(I, y, 'PopGrowthRate'))} a year, after Honduras and Guatemala and just ahead of Nicaragua, which also rounds to {p1(f(I, y, 'PopGrowthRate'))}", 'p50': f"more than sixfold from {c(P(I, 1950))} in 1950",
 'b': f"2018, with {c(B(2018))} births; fertility, {F(1950, 'TFR'):.2f} in 1950", 'tfr': f"the 2026 value is {F(y, 'TFR'):.2f}", 'pk': f"crest at {th(P(I, 2063))} in 2063",
 'q4': f"2022, at {c(NM(2022))} net arrivals; for 2026 the UN shows {c(NM(y))}", 'q3': f"the steepest in 1974 ({c(-NM(1974))} net)",
 'q5': f"tops out in 2063 at {c(P(I, 2063))}", 'q5b': f"2100 is put at {c(P(I, 2100))}", 'ld': th(P(I, y))}
sys.exit(run('belize', I, exp, ['population (millions)', 'ld'], yrs) > 0)
