# Run after `npm run build`: python3 scripts/verify/bahamas.py
# Independent check of every figure on /country/bahamas/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'BHS'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/bahamas.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); S = lambda a, b: range(a, b + 1); sr = f"{mf(I):.1f}"
assert len(allc) == 237 and sorted(allc, key=lambda k: f(k, y, 'TFR')).index(I) == 35
assert all(F(yr, 'TFR') < 2.1 for yr in S(2000, 2100)) and F(1999, 'TFR') >= 2.1
assert all(NM(yr) < 0 for yr in S(1950, 1952)) and NM(1953) == 0 and NM(2020) == 0 and all(NM(yr) > 0 for yr in S(1954, 2100) if yr != 2020)
assert max(R, key=NM) == 1968 and [yr for yr in R if D(yr) > B(yr)] == [2021] + list(S(2035, 2100))
assert max(R, key=B) == 1992 and all(B(yr) > B(y) for yr in S(1960, y - 1)) and B(1959) <= B(y)
assert max(R, key=lambda yr: P(I, yr)) == 2050 and all(P(I, yr) > P(I, yr - 1) for yr in S(y, 2050)) and 5 < P(I, 2050) / P(I, 1950) < 5.15
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'kf ratio': f"Men per 100 women {sr}", 'ans': f"Women average {F(y, 'TFR'):.2f} children",
 'tfr0': f"(it was {F(1950, 'TFR'):.2f} in 1950)", 'b': f"Annual births crested in 1992 ({c(B(1992))}); the 2026 total, {c(B(y))}, is the smallest since 1959",
 'nm': f"The largest surplus, {c(NM(1968))}, dates from 1968, and for 2026 it is {c(NM(y))}", 'd21': f"in 2021, with {c(D(2021))} deaths to {c(B(2021))} births",
 'd26': f"{c(B(y))} against {c(D(y))} deaths", 'pk': f"Up slowly to {th(P(I, 2050))} in 2050, about five times the {c(P(I, 1950))} of 1950, then down to {th(P(I, 2100))} by 2100",
 'sr': f"({sr} males per 100 females)", 'u': f"classes {p1(U[y])} as urban", 'q2': f"Peak surplus: {c(NM(1968))}, in 1968; 2026: {c(NM(y))}",
 'q3': f"deaths ({c(D(2021))}) outran births ({c(B(2021))})", 'q4': f"give {sr} males per hundred females", 'q5': f"To {c(P(I, 2050))} in 2050, the projected maximum, before a slide to {c(P(I, 2100))} in 2100",
 'q1': f"Well below: {F(y, 'TFR'):.2f} in 2026", 'ld': th(P(I, y))}
sys.exit(run('bahamas', I, exp, ['population (millions)', 'ld'], yrs) > 0)
