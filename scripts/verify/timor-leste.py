# Run after `npm run build`: python3 scripts/verify/timor-leste.py
# Independent check of every figure on /country/timor-leste/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'TLS'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/timor-leste.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations')
SEA = {'920'}   # UN South-Eastern Asia
sea = countries(y, 0, SEA)
assert len(sea) == 11 and min(sea, key=lambda k: f(k, y, 'MedianAgePop')) == I and max(sea, key=lambda k: f(k, y, 'TFR')) == I
assert f"{f(I, y, 'TFR'):.2f}" != f"{f('KHM', y, 'TFR'):.2f}"
assert 0.2 < 1 - P(I, 2000) / P(I, 1998) < 0.22
assert [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == [1999, 2000]
assert min(yr for yr in range(1999, 2101) if P(I, yr) > P(I, 1998)) == 2005
assert NM(1999) < 0 and all(NM(yr) > 0 for yr in (2000, 2001, 2002))
assert sorted(countries(1978), key=lambda k: f(k, 1978, 'LEx'))[:2] == ['KHM', I]
assert min(range(1950, 1991), key=lambda yr: F(yr, 'LEx')) == 1978 and F(1999, 'LEx') < F(1998, 'LEx') and F(1999, 'LEx') < F(2000, 'LEx')
pk = max(R, key=lambda yr: P(I, yr)); assert pk == 2076
assert min(yr for yr in R if F(yr, 'TFR') < 2.1) == 2038 and all(F(yr, 'TFR') < 2.1 for yr in range(2038, 2101))
assert K(I, y, 'Births') > 3 * K(I, y, 'Deaths')
assert all(2.6 <= F(yr, 'PopGrowthRate') < 2.85 for yr in range(1991, 1995))
ret = NM(2000) + NM(2001) + NM(2002)
exp = exp_base(I, y, U) | {
 'notch': f"slipped from {c(P(I, 1998))} in 1998 to {c(P(I, 2000))} in 2000",
 'out99': f"Net migration for 1999 stands at minus {c(-NM(1999))}",
 'ret': f"net inflows adding up to {c(ret)}",
 'le': f"from {F(1973, 'LEx'):.1f} years in 1973 down to {F(1978, 'LEx'):.1f} in 1978",
 'le80': f"back to {F(1980, 'LEx'):.1f} by 1980",
 'bd': f"about {c(K(I, y, 'Births'))} births this year against some {c(K(I, y, 'Deaths'))} deaths",
 'pk': f"up to {m(P(I, pk))} by its 2076 crest; 2100 then shows {m(P(I, 2100))}",
 'gr': f"adds about {p1(F(y, 'PopGrowthRate'))} a year in 2026, roughly {c(K(I, y, 'PopChange'))} people",
 'faq-dip': f"the mid-year total went from {c(P(I, 1998))} to {c(P(I, 2000))}",
}
sys.exit(run('timor-leste', I, exp, ['population (millions)', 'median'], yrs) > 0)
