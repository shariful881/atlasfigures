# Run after `npm run build`: python3 scripts/verify/western-sahara.py
# Independent check of every figure on /country/western-sahara/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'ESH'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/western-sahara.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0)
mult = sorted(allc, key=lambda k: -P(k, y) / P(k, 1950)); assert mult[:3] == ['ARE', 'QAT', I] and len(allc) == 237
assert round(P(I, y) / P(I, 1950)) == 47
assert [yr for yr in R if NM(yr) < 0] == [1971, 1972, 1973, 1974, 1975] and min(R, key=NM) == 1975
assert all(P(I, yr) < P(I, yr - 1) for yr in range(1972, 1977)) and P(I, 1977) > P(I, 1976)
assert P(I, 1977) < P(I, 1971) < P(I, 1978)
assert max(R, key=B) == 2046 and max(R, key=lambda yr: P(I, yr)) == 2089 and mf(I) > 100
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'p50': c(P(I, 1950)), 'out': f"the deepest {c(-NM(1975))} in 1975",
 'low': f"to {c(P(I, 1976))}, and by 1978",
 'sr': f"{mf(I):.1f} to 100 in 2026", 'u': f"Urban areas hold {p1(U[y])}; back in 1950 the World Urbanization Prospects 2025 share was {p1(U[1950])}",
 'pk': f"2089 ({th(P(I, 2089))})", 'ld': th(P(I, y))}
sys.exit(run('western-sahara', I, exp, ['population (millions)', 'ld'], yrs) > 0)
