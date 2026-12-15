# Run after `npm run build`: python3 scripts/verify/suriname.py
# Independent check of every figure on /country/suriname/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'SUR'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/suriname.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"
assert min(yr for yr in range(1950, 2051) if U[yr] > 50) == 1956 and all(U[yr] > 50 for yr in range(1956, 2051))
assert all(65 < U[yr] < 67 for yr in range(1965, 2031)) and 65 < U[y] < 67
assert [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == list(range(1973, 1981)) and min(yr for yr in range(1973, 2101) if P(I, yr) > P(I, 1972)) == 1988
assert all(NM(yr) < 0 for yr in range(1972, 1995)) and NM(1971) > 0 and NM(1995) > 0 and min(R, key=NM) == 1977
assert all(NM(yr) < 0 for yr in range(2020, 2101)) and NM(2019) > 0
assert F(2021, 'LEx') < F(2020, 'LEx') - 3 and F(2022, 'LEx') > F(2020, 'LEx')
assert all(F(yr, 'TFR') < 2.1 for yr in range(2031, 2101)) and all(F(yr, 'TFR') >= 2.1 for yr in range(1950, 2031))
assert max(R, key=lambda yr: P(I, yr)) == 2071 and all(P(I, yr) < P(I, yr - 1) for yr in range(2072, 2101)) and all(P(I, yr) > P(I, yr - 1) for yr in range(2027, 2072))
assert all(B(yr) > D(yr) for yr in range(1950, 2072)) and max(R, key=B) == 1965
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'u': f"a projected climb to {p1(U[2050])} by 2050. In 1950 it was {p1(U[1950])}", 'out': f"heaviest in 1977 ({c(-NM(1977))})",
 '72': f"its 1972 figure of {th(P(I, 1972))}", 'nm': f"each year shows a net loss, {c(-NM(y))} in 2026", 'bd': f"Births ({c(B(y))}) still far outnumber deaths ({c(D(y))})",
 'pk': f"peaks at {th(P(I, 2071))}", 'le': f"sank to {F(2021, 'LEx'):.1f} in 2021", 'tfr': f"in 1950 the rate was {F(1950, 'TFR'):.2f}, and births were highest in 1965 at {c(B(1965))}",
 'end': f"2100 closes on {th(P(I, 2100))}",
 'ld': f"{th(P(I, 2071))}, reached in 2071 (UN projection)",
}
sys.exit(run('suriname', I, exp, ['population (millions)', 'ld'], yrs) > 0)
