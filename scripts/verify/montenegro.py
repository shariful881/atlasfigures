# Run after `npm run build`: python3 scripts/verify/montenegro.py
# Independent check of every figure on /country/montenegro/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'MNE'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/montenegro.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"
assert max(R, key=lambda yr: P(I, yr)) == 2024 and all(P(I, yr) < P(I, yr - 1) for yr in range(2025, 2101))
assert [yr for yr in range(1953, y + 1) if NM(yr) >= 0] == [2011, 2022, 2023] and NM(2011) == 0 and NM(2022) > 0 and NM(2023) > 0 and max(R, key=NM) == 2022 and NM(2024) < 0
assert all(D(yr) > B(yr) for yr in range(2020, 2101)) and B(2019) >= D(2019)
assert max(R, key=B) == 1954 and min(range(1950, y + 1), key=B) == y and B(y) < B(1954) / 2
assert all(F(yr, 'TFR') < 2.1 for yr in range(1986, 2101)) and F(1985, 'TFR') >= 2.1
assert min(yr for yr in R if U.get(yr) and U[yr] > 50) == 1993 and all(U[yr] > 50 for yr in range(1993, 2051))
assert min(range(2015, y + 1), key=lambda yr: F(yr, 'LEx')) == 2021 and F(y, 'LEx') > F(2019, 'LEx')
assert P(I, 2100) / P(I, y) < 0.55
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'peak': c(P(I, 2024)), 'in22': c(NM(2022)),
 'b': f"from {c(B(1954))} in 1954 to {c(B(y))}", 'tfr': f"sitting at {F(y, 'TFR'):.2f} for 2026",
 'u': f"make up {p1(U[y])} of residents, versus {p1(U[1950])} in 1950", 'le': f"fell to {F(2021, 'LEx'):.1f} years in 2021 and have since climbed to {F(y, 'LEx'):.1f}",
 'p50': f"projection is {th(P(I, 2050))}; by 2100, {th(P(I, 2100))}", 'ld': th(P(I, y))}
sys.exit(run('montenegro', I, exp, ['population (millions)', 'ld'], yrs) > 0)
