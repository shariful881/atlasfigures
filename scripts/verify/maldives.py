# Run after `npm run build`: python3 scripts/verify/maldives.py
# Independent check of every figure on /country/maldives/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'MDV'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/maldives.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0)
assert sorted(allc, key=lambda k: -mf(k))[:5] == ['QAT', 'ARE', 'OMN', 'BHR', I]
assert sorted(allc, key=lambda k: -f(k, y, 'PopDensity')).index(I) == 6 and round(P(I, y) / P(I, 1950)) == 7
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1973 and max(R, key=B) == 1989 and max(R, key=NM) == 2019
assert all(NM(yr) < 0 for yr in range(2022, y + 1)) and NM(2021) >= 0
assert min(yr for yr in R if U.get(yr) and U[yr] > 50) == 2037 and max(R, key=lambda yr: P(I, yr)) == 2057
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'sr': f"{mf(I):.1f} to 100", 'nm': f"2019 ({c(NM(2019))})",
 'tfr': f"from {F(1973, 'TFR'):.2f} children in 1973 to {F(y, 'TFR'):.2f}", 'b': f"crested in 1989 at {c(B(1989))} and is about {c(B(y))} now",
 'd': f"roughly {c(f(I, y, 'PopDensity'))} per km², seventh of 237", 'p0': f"1950's {c(P(I, 1950))}", 'pk': f"top out at {th(P(I, 2057))} in 2057",
 'u': f"Just {p1(U[y])} of the islands' residents", 'ld': th(P(I, y))}
sys.exit(run('maldives', I, exp, ['population (millions)', 'ld'], yrs) > 0)
