# Run after `npm run build`: python3 scripts/verify/cyprus.py
# Independent check of every figure on /country/cyprus/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'CYP'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/cyprus.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); NAT = lambda yr: K(I, yr, 'NatChange')
WA = {'922'}   # UN Western Asia
assert raw[I][y]['ParentID'] == '922'
assert all(NM(yr) > 0 for yr in range(1983, 2101)) and NM(1982) <= 0 and all(NM(yr) < 0 for yr in range(1961, 1983))
assert [yr for yr in R if NM(yr) <= 0] == [1950, 1951] + list(range(1961, 1983))   # chart subtitle
assert NM(y) > NAT(y) > 0 and 2.75 < P(I, y) / P(I, 1950) < 2.85
assert [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == [1974, 1975]
assert [yr for yr in range(1950, y + 1) if K(I, yr, 'PopChange') < 0] == [1974]
assert min(R, key=NM) == 1974 and min(yr for yr in range(1974, 2101) if P(I, yr) > P(I, 1973)) == 1977
pk = max(R, key=lambda yr: P(I, yr)); assert pk == 2052
assert all(F(yr, 'TFR') < 2.1 for yr in range(1995, 2101)) and F(1994, 'TFR') >= 2.1
assert min(yr for yr in R if NAT(yr) < 0) == 2037 and all(NAT(yr) < 0 for yr in range(2037, 2101))
assert sorted(countries(y, 0, WA), key=lambda k: -f(k, y, 'LEx')).index(I) == 3
exp = exp_base(I, y, U) | {
 'times': f"nearly {P(I, y) / P(I, 1950):.1f}-fold the 1950 count",
 'mig': f"This year's migration balance, about {c(NM(y))}, outweighs the natural surplus of {c(NAT(y))}, the gap between {c(K(I, y, 'Births'))} births and {c(K(I, y, 'Deaths'))} deaths",
 'dip': f"The 1 July count of {c(P(I, 1973))} in 1973 slipped to {c(P(I, 1975))} by 1975",
 'out74': f"a 1974 net outflow of {c(-NM(1974))}",
 'le74': f"{F(1974, 'LEx'):.1f}, down from {F(1973, 'LEx'):.1f} in 1973",
 'tfr50': f"Fertility was {F(1950, 'TFR'):.2f} children per woman back in 1950",
 'pk': f"crest in 2052 at {m(P(I, pk))}, followed by a drift down to {m(P(I, 2100))} by 2100",
 'faq-mig': f"the UN puts the 2026 surplus at {c(NM(y))}, larger than the {c(NAT(y))}",
}
sys.exit(run('cyprus', I, exp, ['population (millions)'], yrs) > 0)
