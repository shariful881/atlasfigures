# Run after `npm run build`: python3 scripts/verify/cabo-verde.py
# Independent check of every figure on /country/cabo-verde/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'CPV'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/cabo-verde.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"
assert [yr for yr in R if NM(yr) >= 0] == list(range(1961, 1971)) + [2021] and NM(2021) == 0 and all(NM(yr) > 0 for yr in range(1961, 1971)) and min(R, key=NM) == 2011
assert min(yr for yr in R if U.get(yr) and U[yr] > 50) == 1996 and all(U[yr] > 50 for yr in range(1996, 2051))
assert max(R, key=B) == 1992 and min(range(1950, y + 1), key=B) == y and B(y) < B(1992) / 2
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1965 and F(y, 'TFR') < 2.1 and max(R, key=lambda yr: P(I, yr)) == 2051
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'out': f"the peak outflow, {c(-NM(2011))}, came in 2011",
 'u': f"Just {p1(U[1950])} of islanders were urban in 1950; {p1(U[y])} of the population counts as urban now, with {p1(U[2050])} foreseen for 2050",
 'tfr': f"averaged {F(1965, 'TFR'):.2f} births at the 1965 high and {F(y, 'TFR'):.2f} now", 'b': f"2026's {c(B(y))} births undercut every earlier UN year back to 1950 (1992: {c(B(1992))})",
 'pk': f"upward to {th(P(I, 2051))} in 2051", 'f': f"by 2100 it is down to {th(P(I, 2100))}", 'ld': th(P(I, y))}
sys.exit(run('cabo-verde', I, exp, ['population (millions)', 'ld'], yrs) > 0)
