# Run after `npm run build`: python3 scripts/verify/malta.py
# Independent check of every figure on /country/malta/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'MLT'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/malta.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; eu = countries(y, 0, EUROPE); allc = countries(y, 0)
assert sorted(eu, key=lambda k: -f(k, y, 'PopDensity'))[:3] == ['MCO', 'GIB', I]
assert sorted(allc, key=lambda k: f(k, y, 'TFR')).index(I) == 14 and sorted(allc, key=lambda k: -f(k, y, 'LEx')).index(I) == 16
assert all(NM(yr) < 0 for yr in range(1951, 1986)) and all(NM(yr) > 0 for yr in range(1986, 2101)) and max(R, key=NM) == 2019
assert all(D(yr) > B(yr) for yr in range(y, 2101)) and B(y - 1) >= D(y - 1)
assert max(R, key=lambda yr: P(I, yr)) == 2033 and max(R, key=B) == 1956
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'nm': f"the largest {c(NM(2019))} in 2019",
 'nd': f"{c(D(y))} deaths versus {c(B(y))} births", 'tfr0': f"(it was {F(1950, 'TFR'):.2f} in 1950)",
 'le': f"17th of 237 for life expectancy, at {F(y, 'LEx'):.1f} years", 'd': f"third among Europe's countries and areas at about {c(f(I, y, 'PopDensity'))} people per km²",
 'pk': f"projected high of {th(P(I, 2033))} in 2033 before a decline to {th(P(I, 2100))} in 2100", 'ld': th(P(I, y))}
sys.exit(run('malta', I, exp, ['population (millions)', 'ld'], yrs) > 0)
