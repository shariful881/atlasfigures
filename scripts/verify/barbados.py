# Run after `npm run build`: python3 scripts/verify/barbados.py
# Independent check of every figure on /country/barbados/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
I = 'BRB'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/barbados.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); car = countries(y, 0, {'915'})
assert len(allc) == 237 and len(car) == 28
# size
assert all(P(I, yr) < P(I, y) for yr in S(1950, 2025))
top = max(R, key=lambda yr: P(I, yr)); assert top == 2028 and all(P(I, yr) < P(I, yr - 1) for yr in S(2029, 2100))
assert min(yr for yr in S(2027, 2100) if P(I, yr) < P(I, 1950)) == 2090 and all(P(I, yr) < P(I, 1950) for yr in S(2090, 2100))
assert 1.33 < P(I, y) / P(I, 1950) < 1.36
assert [yr for yr in S(1951, y) if P(I, yr) < P(I, yr - 1)] == [1970, 1971, 1978, 1979, 2000]
assert K(I, y, 'PopChange') == 73 and 365 / 73 == 5
# density
dens = sorted(allc, key=lambda k: -f(k, y, 'PopDensity'))
assert dens.index(I) == 16 and f(dens[15], y, 'PopDensity') > F(y, 'PopDensity') > f(dens[17], y, 'PopDensity')
assert sorted(car, key=lambda k: -f(k, y, 'PopDensity'))[:2] == ['SXM', I]
# births and deaths
bt = max(R, key=B); assert bt == 1960 and 0.38 < B(y) / B(bt) < 0.4
assert all(B(yr) > D(yr) for yr in S(1950, 2028)) and all(D(yr) > B(yr) for yr in S(2029, 2100))
assert min(yr for yr in R if F(yr, 'TFR') < 2.1) == 1978 and all(F(yr, 'TFR') < 2.1 for yr in S(1978, 2100))
# migration
assert min(R, key=NM) == 1970 and [yr for yr in R if NM(yr) > 0] == list(S(2001, 2009)) and [yr for yr in R if NM(yr) == 0] == [2020]
# age, urban
assert all(F(yr, 'MedianAgePop') > F(yr - 1, 'MedianAgePop') for yr in S(1965, 2100)) and F(1964, 'MedianAgePop') <= F(1963, 'MedianAgePop')
assert 59 < U[y] < 60
exp = exp_base(I, y, U) | {'ld': th(P(I, y)),
 'ans': f"Barbados counts roughly {th(P(I, y))} people in the 2026 UN projection, the most it has ever had, at {c(F(y, 'PopDensity'))} per km² of land",
 'live': "about one extra person every 5 days",
 's1': f"The 2026 figure of {c(P(I, y))} tops every earlier year", 's1b': f"about a third more residents than the {c(P(I, 1950))} of 1950",
 's1c': "slipped below the previous year in 1970, 1971, 1978, 1979 and 2000", 's1d': f"the climb ends at {c(P(I, top))} in 2028",
 'd': f"{c(F(y, 'PopDensity'))} people share each km², {c(P(I, y))} residents on {c(land(I))} km² of land", 'd2': 'Sint Maarten (Dutch part) alone packs in more per km²', 'd3': 'places 17th out of 237',
 'u': f"{p1(U[y])} of Barbadian residents fall in areas",
 'b': f"pairs {c(B(y))} newborns with {c(D(y))} deaths", 'b2': "deaths take the lead in 2029 under the UN projection", 'b3': f"annual high in 1960, at {c(B(1960))}", 'b4': "under two-fifths of that peak",
 'b5': f"From 1978 onward fertility has stayed under 2.1 per woman; the current rate is {F(y, 'TFR'):.2f}",
 'm': "apart from 2001–2009", 'm2': f"The largest net outflow, {c(-NM(1970))} people, was recorded in 1970", 'm3': f"the projection has {c(-NM(y))} more leaving than arriving",
 'a': f"In 1950 the median Barbadian was {F(1950, 'MedianAgePop'):.1f} years old; by 2026 that midpoint is {F(y, 'MedianAgePop'):.1f}", 'a1': 'having edged up in each year from 1965 on', 'a2': f"carries the median to {F(2100, 'MedianAgePop'):.1f} in 2100", 'a3': f"stands at {F(y, 'LEx'):.1f} years",
 'q1': f"adds only {c(P(I, top) - P(I, y))} more before its 2028 high of {c(P(I, top))}", 'q2': f"{c(F(y, 'PopDensity'))}, on {c(land(I))} km² of land",
 'q3': f"2029, in the UN projection: {c(D(2029))} deaths against {c(B(2029))} births", 'q4': f"1970, with {c(-NM(1970))} more people leaving",
 'q5': f"under the 1950 level of {c(P(I, 1950))} in 2090 and reaches {c(P(I, 2100))} in 2100"}
page = _h.unescape(open('dist/country/barbados/population/index.html').read())
assert f"puts Barbados at {th(P(I, y))}, or {round(F(y, 'PopDensity'))} per km², second only to Sint Maarten in the Caribbean, with a high point due in 2028" in page, 'meta description'
sys.exit(run('barbados', I, exp, ['ld'], yrs) > 0)
