# Run after `npm run build`: python3 scripts/verify/comoros.py
# Independent check of every figure on /country/comoros/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'COM'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/comoros.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; af = countries(y, 0, AFRICA)
assert sorted(af, key=lambda k: -f(k, y, 'PopDensity'))[:5] == ['MYT', 'MUS', 'RWA', 'BDI', I]
assert 33 < U[y] < 35 and U[2050] < 50
assert all(NM(yr) < 0 for yr in range(1980, 2101)) and NM(1979) >= 0
assert max(R, key=B) == 2056 and P(I, 2100) / P(I, y) > 2 and all(B(yr) > D(yr) for yr in R)
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1973 and min(yr for yr in R if F(yr, 'TFR') < 2.1) == 2087
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'u50': f"rising to {p1(U[2050])} by 2050", 'nm': f"This year about {c(-NM(y))} more people leave than come",
 'tfr': f"down from {F(1973, 'TFR'):.2f} in 1973", 'b': f"about {c(B(y))} today, peak in 2056 ({c(B(2056))})",
 'fut': f"projected at {m(P(I, 2100))}", 'ld': f"at {c(B(2056))} a year",
}
sys.exit(run('comoros', I, exp, ['population (millions)', 'ld'], yrs) > 0)
