# Run after `npm run build`: python3 scripts/verify/eswatini.py
# Independent check of every figure on /country/eswatini/population/ against the original UN files.
# (Capitals and the 2018 name change come from Encyclopaedia Britannica, checked by hand; not in the UN files.)
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'SWZ'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/eswatini.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); LE = lambda yr: F(yr, 'LEx')
top = max(range(1950, 2000), key=LE); assert top == 1988
assert all(LE(yr) < LE(yr - 1) for yr in range(1989, 2005)) and len(range(1989, 2005)) == 16
assert all(LE(yr) > LE(yr - 1) for yr in range(2005, 2101) if yr != 2021) and LE(2021) < LE(2020)
assert min(countries(y, 1e6), key=lambda k: f(k, 2004, 'LEx')) == I
assert min(yr for yr in range(1989, 2101) if LE(yr) > LE(1988)) == 2022 and all(LE(yr) > LE(1988) for yr in range(2022, 2101))
assert [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == [1994, 1995] and P(I, 1996) > P(I, 1993)
assert min(R, key=NM) == 1994 and all(NM(yr) < 0 for yr in range(1993, 2101)) and all(NM(yr) > 0 for yr in range(1985, 1993))
assert min(R, key=lambda yr: F(yr, 'MedianAgePop')) == 1985
pk = max(R, key=lambda yr: P(I, yr)); assert pk == 2063
exp = exp_base(I, y, U) | {
 'le04': f"To {LE(2004):.1f} years in 2004. It had reached {LE(1988):.1f} in 1988",
 'mid90': f"moved from {c(P(I, 1993))} in 1993 to {c(P(I, 1994))} in 1994 and {c(P(I, 1995))} in 1995",
 'out94': f"For 1994 the UN logs {c(-NM(1994))} more departures than arrivals",
 'med85': f"the median Swazi was just {F(1985, 'MedianAgePop'):.1f} years old",
 'urb50': f"a mere {p1(U[1950])} in 1950",
 'tfr65': f"down from {F(1965, 'TFR'):.2f} in 1965",
 'pk': f"until 2063, peaking at {m(P(I, pk))}",
 'faq-mig': f"This year the shortfall comes to {c(-NM(y))} people",
 'faq-pk': f"topping out at {m(P(I, pk))}; the century then closes with {m(P(I, 2100))}",
 'faq-le': f"From {LE(1988):.1f} years in 1988 to {LE(2004):.1f} in 2004",
}
sys.exit(run('eswatini', I, exp, ['population (millions)', 'faq-le', 'faq-pk'], yrs) > 0)
