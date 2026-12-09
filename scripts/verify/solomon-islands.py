# Run after `npm run build`: python3 scripts/verify/solomon-islands.py
# Independent check of every figure on /country/solomon-islands/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'SLB'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/solomon-islands.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"
assert U[1950] < 1.05 and 31.5 < U[y] < 33 and U[2050] < 50 and 7.8 < P(I, y) / P(I, 1950) < 8
assert all(NM(yr) > 0 for yr in range(2010, 2019)) and NM(2009) < 0 and NM(2019) < 0 and max(R, key=NM) == 2018
assert all(NM(yr) > 0 for yr in range(2020, 2037)) and NM(2037) < 0
assert max(R, key=B) == 2063 and P(I, 2100) / P(I, y) > 2 and all(B(yr) > D(yr) for yr in R)
assert F(1950, 'LEx') < 42 and F(1952, 'TFR') > 7 and all(P(I, yr) > P(I, yr - 1) for yr in range(1951, 2101)) and K(I, y, 'PopChange') / P(I, y) > 0.02
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'a': f"close to eight times the {c(P(I, 1950))} of 1950", 'le': f"Life expectancy rose from {F(1950, 'LEx'):.1f} years in 1950",
 'tfr': f"fertility, which peaked at {F(1952, 'TFR'):.2f} in 1952", 'u': f"In 1950 it was {p1(U[1950])}", 'u50': f"the share reaches {p1(U[2050])}",
 'fut': f"{m(P(I, 2100))} by 2100", 'b': f"yearly births climb from {c(B(y))} now to a 2063 high of {c(B(2063))}",
 'ld': f"largest in 2018, {c(NM(2018))}",
}
sys.exit(run('solomon-islands', I, exp, ['population (millions)', 'ld'], yrs) > 0)
