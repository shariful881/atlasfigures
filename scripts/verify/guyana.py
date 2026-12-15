# Run after `npm run build`: python3 scripts/verify/guyana.py
# Independent check of every figure on /country/guyana/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'GUY'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/guyana.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; sa = countries(y, 0, {'931'})
assert len(sa) == 14 and min(sa, key=lambda k: urban(k)[y]) == I
assert U[y] < U[1950] and max(range(1950, 2051), key=lambda yr: U[yr]) == 1970 and 24 < U[y] < 27
assert all(NM(yr) < 0 for yr in range(1960, 2018)) and NM(1959) > 0 and [yr for yr in range(1960, 2101) if NM(yr) > 0] == [2018]
assert min(R, key=NM) == 1990 and all(B(yr) > D(yr) for yr in range(1950, 2018))
assert [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == list(range(1983, 1992)) + list(range(2001, 2012)) + [2020]
assert max(range(1950, 2018), key=lambda yr: P(I, yr)) == 1982 and P(I, 2018) > P(I, 1982)
pk = max(R, key=lambda yr: P(I, yr)); assert pk == 2067 and P(I, pk) < 1e6 and all(P(I, yr) < P(I, yr - 1) for yr in range(2068, 2101))
assert F(2021, 'LEx') < F(2019, 'LEx') - 4 and F(2022, 'LEx') > F(2019, 'LEx') and max(R, key=B) == 1971
assert min(sa, key=lambda k: K(k, y, 'NetMigrations') / P(k, y)) == I and raw[I][2023]['Variant'] == 'Medium' and all(NM(yr) < 0 for yr in range(2019, 2101))
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'u': f"The proportion reached its maximum, {p1(U[1970])}, in 1970, and stood at {p1(U[1950])} in 1950",
 'fall': f"so the 1982 figure of {th(P(I, 1982))} stayed the high-water mark until 2018", 'out': f"largest in 1990 ({c(-NM(1990))})",
 'in': f"a net gain of {c(NM(2018))}, which lifted the total to {th(P(I, 2018))}", 'o19': f"A net loss of {c(-NM(2019))} followed in 2019",
 'o26': f"South America's largest net outflow for 2026: {c(-NM(y))} people, about {p1(-NM(y) / P(I, y) * 100)} of the population", 'o19b': f"negative again in 2019 (-{c(-NM(2019))})", 'pk': f"the high point is {th(P(I, 2067))} in 2067", 'end': f"to {th(P(I, 2100))} in 2100",
 'b': f"Births, which peaked at {c(B(1971))} in 1971, number {c(B(y))} in 2026", 'le': f"It did: {F(2021, 'LEx'):.1f} years, down from {F(2019, 'LEx'):.1f} in 2019, recovering to {F(2022, 'LEx'):.1f}",
 'ld': f"1990, at {c(-NM(1990))}",
}
sys.exit(run('guyana', I, exp, ['population (millions)', 'ld'], yrs) > 0)
