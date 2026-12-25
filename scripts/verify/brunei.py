# Run after `npm run build`: python3 scripts/verify/brunei.py
# Independent check of every figure on /country/brunei/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'BRN'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/brunei.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); S = lambda a, b: range(a, b + 1); sr = f"{mf(I):.1f}"
sea = countries(y, 0, {'920'})
assert len(sea) == 11 and sorted(sea, key=lambda k: -mf(k))[0] == I and sorted(allc, key=lambda k: -mf(k)).index(I) == 11
assert 9.5 < P(I, y) / P(I, 1950) < 10
assert all(NM(yr) > 0 for yr in list(S(1950, 1969)) + list(S(1972, 2020)) + list(S(2026, 2100))) and all(NM(yr) < 0 for yr in S(1970, 1971)) and all(NM(yr) == 0 for yr in S(2021, 2025))
assert max(R, key=NM) == 2009 and max(R, key=B) == 1991
assert all(F(yr, 'TFR') < 2.1 for yr in S(2005, 2100)) and F(2004, 'TFR') >= 2.1
assert max(R, key=lambda yr: P(I, yr)) == 2055 and all(D(yr) > B(yr) for yr in S(2053, 2100)) and all(B(yr) >= D(yr) for yr in S(1950, 2052))
assert all(U[yr] > 50 for yr in S(1964, 2050)) and U[1963] <= 50 and sorted(sea, key=lambda k: -urban(k)[y])[:3] == ['SGP', 'MYS', I] and 74.5 < U[y] < 75.5
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'ratio': f"males lead females {sr} to 100", 'kf ratio': f"Men per 100 women {sr}",
 'grew': f"From {c(P(I, 1950))} in 1950 the total reached {th(P(I, y))} in 2026", 'b': f"Annual births hit {c(B(1991))} in 1991",
 'tfr0': f"fertility slid from {F(1950, 'TFR'):.2f} to {F(y, 'TFR'):.2f}", 'sr2': f"With {sr} males to each 100 females", 'u': f"{p1(U[y])}, count as urban",
 'nm': f"topping out at {c(NM(2009))} in 2009", 'pk': f"when it reaches {th(P(I, 2055))}", 'p2100': f"projection is {th(P(I, 2100))}",
 'q1': f"{c(P(I, 1950))} at mid-year", 'q3': f"turns slightly positive in 2026 ({c(NM(2026))})", 'q4': f"1991, with {c(B(1991))} births. For 2026 the UN puts births at {c(B(y))}",
 'q4b': f"with {F(y, 'TFR'):.2f} children per woman (1950: {F(1950, 'TFR'):.2f})", 'q5': f"In 2055, at {c(P(I, 2055))}", 'ld': th(P(I, y))}
sys.exit(run('brunei', I, exp, ['population (millions)', 'ld'], yrs) > 0)
