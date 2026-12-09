# Run after `npm run build`: python3 scripts/verify/fiji.py
# Independent check of every figure on /country/fiji/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'FJI'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/fiji.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"
assert all(NM(yr) < 0 for yr in R) and min(R, key=NM) == 1995
mil = [yr for yr in R if P(I, yr) >= 1e6]; assert mil == list(range(2050, 2059)) and max(R, key=lambda yr: P(I, yr)) == 2054
assert [yr for yr in range(2010, 2030) if P(I, yr) < P(I, yr - 1)] == [2017, 2018, 2019]
assert min(yr for yr in R if U.get(yr, 0) > 50) == 2006 and U[1950] < 10 and 59.5 < U[y] < 60.5
assert max(R, key=B) == 1984 and all(B(yr) > B(y) for yr in range(1957, y)) and B(1956) <= B(y)
assert F(2021, 'LEx') < F(2020, 'LEx') - 1.5 and F(2022, 'LEx') > F(2020, 'LEx')
assert all(D(yr) > B(yr) for yr in range(2069, 2101)) and all(B(yr) >= D(yr) for yr in range(1950, 2069))
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'out': f"with 1995 the heaviest ({c(-NM(1995))})", 'end': f"the century ends at {th(P(I, 2100))}",
 'b': f"Births already peaked in 1984 ({c(B(1984))}); 2026 brings an estimated {c(B(y))}, the lowest since 1956",
 'u': f"Back in 1950 it stood at {p1(U[1950])}", 'le': f"dropped to {F(2021, 'LEx'):.1f} for 2021",
 'ld': f"1995 was the worst, {c(-NM(1995))}",
}
sys.exit(run('fiji', I, exp, ['population (millions)', 'ld'], yrs) > 0)
