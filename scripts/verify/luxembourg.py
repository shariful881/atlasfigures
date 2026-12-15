# Run after `npm run build`: python3 scripts/verify/luxembourg.py
# Independent check of every figure on /country/luxembourg/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'LUX'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/luxembourg.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; eu = countries(y, 0, EUROPE); we = countries(y, 0, {'926'})
assert sorted(k for k in eu if all(K(k, yr, 'NetMigrations') > 0 for yr in R)) == ['BEL', 'LIE', I]
assert max(R, key=NM) == 2022 and len(we) == 9 and max(we, key=lambda k: f(k, y, 'PopGrowthRate')) == I and min(we, key=lambda k: f(k, y, 'MedianAgePop')) == I
assert min(yr for yr in R if P(I, yr) >= 2 * P(I, 1950)) == 2017 and all(P(I, yr) > P(I, yr - 1) for yr in range(1951, y + 1))
assert [yr for yr in range(1950, 2042) if B(yr) < D(yr)] == list(range(1971, 1979)) and all(D(yr) > B(yr) for yr in range(2042, 2101))
assert max(R, key=lambda yr: P(I, yr)) == 2061 and [yr for yr in R if P(I, yr) >= 8e5] == list(range(2058, 2065))
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'in': f"The largest single-year gain was {c(NM(2022))} in 2022; 2026 adds a net {c(NM(y))}", 'g': f"{p1(f(I, y, 'PopGrowthRate'))}, about {c(K(I, y, 'PopChange'))} people",
 'dbl': f"in 2017 the count first stood at double the 1950 level ({th(P(I, 1950))})", 'bd': f"Births, for now: {c(B(y))} this year, compared with {c(D(y))} deaths",
 'pk': f"The UN projects {th(P(I, 2061))} in 2061", 'end': f"and {th(P(I, 2100))} by 2100", 'u': f"against {p1(U[1950])} in 1950",
 'ld': f"Its projected summit is {th(P(I, 2061))}, in 2061",
}
sys.exit(run('luxembourg', I, exp, ['population (millions)', 'ld'], yrs) > 0)
