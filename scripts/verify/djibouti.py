# Run after `npm run build`: python3 scripts/verify/djibouti.py
# Independent check of every figure on /country/djibouti/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'DJI'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/djibouti.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); v1 = countries(y, 1e6); af1m = countries(y, 1e6, AFRICA)
B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
assert min(v1, key=lambda k: P(k, y)) == I
mult = lambda k: P(k, y) / P(k, 1950)
assert sorted(v1, key=lambda k: -mult(k))[:6] == ['ARE', 'QAT', 'KWT', 'JOR', 'SAU', I] and max(af1m, key=mult) == I and 19 < mult(I) < 19.5
assert [yr for yr in range(1951, 2101) if P(I, yr) < P(I, yr - 1)] == [1992, 1993]
assert min(R, key=NM) == 1992 and max(R, key=NM) == 1990 and P(I, 1994) < P(I, 1991) < P(I, 1995)
assert all(B(yr) > D(yr) for yr in R)
assert min(yr for yr in R if U.get(yr, 0) > 50) == 1960 and 72 < U[y] < 75
assert sorted(af1m, key=lambda k: -urban(k)[y])[:4] == ['GAB', 'LBY', 'DZA', I]
assert max(R, key=B) == 2003 and max(R, key=lambda yr: F(yr, 'TFR')) == 1971 and min(yr for yr in R if F(yr, 'TFR') < 2.1) == 2047
exp = exp_base(I, y, U) | {
 'a': f"some nineteen times the {c(P(I, 1950))} of 1950",
 'mig': f"Its biggest net gain from migration came in 1990, {c(NM(1990))}, and its largest net outflow in 1992, {c(-NM(1992))}; the total, {c(P(I, 1991))} in 1991",
 'tfr': f"Births per woman peaked at {F(1971, 'TFR'):.2f} in 1971", 'b': f"highest in 2003 ({c(B(2003))})",
 'fut': f"A medium-variant total of {m(P(I, 2100))}",
 'ld': f"the record net gain, {c(NM(1990))}, had come just two years earlier",
}
sys.exit(run('djibouti', I, exp, ['population (millions)', 'ld'], yrs) > 0)
