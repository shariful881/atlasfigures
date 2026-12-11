# Run after `npm run build`: python3 scripts/verify/reunion.py
# Independent check of every figure on /country/reunion/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'REU'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/reunion.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; af = countries(y, 0, AFRICA); allc = countries(y, 0)
SR = lambda k, yr: f(k, yr, 'TPopulationMale1July') / f(k, yr, 'TPopulationFemale1July') * 100
assert max(af, key=lambda k: f(k, y, 'LEx')) == I and sorted(allc, key=lambda k: -f(k, y, 'LEx')).index(I) == 14 and len(allc) == 237
assert min(af, key=lambda k: SR(k, y)) == I and max(af, key=lambda k: urban(k)[y]) == I and U[1950] < 22
assert min(yr for yr in R if U.get(yr, 0) > 50) == 1979
assert sorted(af, key=lambda k: -f(k, y, 'MedianAgePop'))[:2] == ['SHN', I]
assert max(R, key=B) == 1966 and min(range(1950, y + 1), key=B) == y
assert max(R, key=lambda yr: P(I, yr)) == 2049 and all(D(yr) > B(yr) for yr in range(2054, 2101)) and all(B(yr) >= D(yr) for yr in range(1950, 2054))
assert all(F(yr, 'TFR') < 2.1 for yr in range(2027, 2101)) and F(y, 'TFR') >= 2.1
assert min(R, key=NM) == 2017 and all(NM(yr) < 0 for yr in range(2021, 2101))
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'sr': f"fewer males per 100 females than its {SR(I, y):.1f}", 'pk': f"the projected maximum ({th(P(I, 2049))})",
 'b': f"The 1966 birth total of {c(B(1966))} compares with {c(B(y))} expected for 2026", 'tfr': f"from {F(1950, 'TFR'):.2f} in 1950",
 'out': f"2017 had the largest outflow, {c(-NM(2017))}", 'u': f"The 1950 share was {p1(U[1950])}",
 'ld': f"1966 had {c(B(1966))}",
}
sys.exit(run('reunion', I, exp, ['population (millions)', 'ld'], yrs) > 0)
