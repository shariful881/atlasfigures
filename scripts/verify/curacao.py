# Run after `npm run build`: python3 scripts/verify/curacao.py
# Independent check of every figure on /country/curacao/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
I = 'CUW'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/curacao.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
SR = lambda yr: mf(I, yr)
allc = countries(y); car = countries(y, 0, {'915'})
assert len(allc) == 237 and len(car) == 28 and raw[I][y]['ParentID'] == '915'
# 2018 rise and 2019 high
assert sorted(countries(2018), key=lambda k: -f(k, 2018, 'PopGrowthRate'))[0] == I
rise = P(I, 2018) - P(I, 2017)
assert all(P(I, yr) - P(I, yr - 1) < rise for yr in S(1951, 2100) if yr != 2018)
assert max(R, key=NM) == 2018 and min(R, key=NM) == 2019 and max(R, key=lambda yr: P(I, yr)) == 2019
# declines
assert all(P(I, yr) < P(I, yr - 1) for yr in S(1983, 2001)) and P(I, 1982) > P(I, 1981) and P(I, 2002) > P(I, 2001)
assert all(P(I, yr) < P(I, yr - 1) for yr in S(2026, 2100))
assert all(P(I, yr) > P(I, 2100) for yr in S(1957, 2099)) and P(I, 1956) < P(I, 2100)
assert 1.75 < P(I, y) / P(I, 1950) < 1.85 and K(I, y, 'PopChange') < 0 and round(365 / abs(K(I, y, 'PopChange'))) == 6
# fertility and births
assert sorted(allc, key=lambda k: f(k, y, 'TFR')).index(I) == 11 and sorted(car, key=lambda k: f(k, y, 'TFR'))[:4] == ['BLM', 'PRI', 'VGB', I]
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1958 and max(R, key=B) == 1960
# births, deaths, migration
assert all(D(yr) > B(yr) for yr in S(2019, 2100)) and all(B(yr) > D(yr) for yr in S(1950, 2018))
assert all(NM(yr) < 0 for yr in S(1960, 2001)) and all(NM(yr) == 0 for yr in S(1950, 1959)) and all((NM(yr) < 0) if yr == 2019 else (NM(yr) > 0) for yr in S(2002, 2100))
assert 0 < NM(y) < D(y) - B(y)
# sex, age, density
assert all(SR(yr) < 100 for yr in S(1950, 2047)) and all(SR(yr) > 100 for yr in S(2048, 2100))
assert min(yr for yr in R if F(yr, 'MedianAgePop') >= 40) == 2030
assert sorted(car, key=lambda k: -f(k, y, 'PopDensity')).index(I) == 5
cut = p1((1 - P(I, 2100) / P(I, y)) * 100)
exp = exp_base(I, y, U) | {'ld': th(P(I, y)),
 'ans': f"Curaçao stands near {th(P(I, y))} in the 2026 medium-variant UN outlook: {c(P(I, 2019) - P(I, y))} fewer than the 2019 high of {c(P(I, 2019))}, and the death toll has outrun births annually after 2018",
 'r1': f"The 1 July 2018 total of {c(P(I, 2018))} stood {c(rise)} above 2017, and the UN growth rate for that year, {p1(F(2018, 'PopGrowthRate'))}, topped all 237",
 'r2': f"Net migration in 2018, a gain of {c(NM(2018))}, beats every other year", 'r3': f"the island reached {c(P(I, 2019))}, its highest total, yet 2019 also holds the biggest net loss ({c(-NM(2019))})",
 'p1': f"{c(P(I, y))} for 2026, down from {c(P(I, 2025))} in 2025", 'p2': f"By 2100 the line reaches {c(P(I, 2100))}, about {cut} below 2026",
 'p3': f"from {c(P(I, 1982))} in 1982 to {c(P(I, 2001))} in 2001", 'p4': f"With {c(F(y, 'PopDensity'))} residents on each km², Curaçao ranks sixth for density of the 28 Caribbean entries, and {ordn(rank(I, y))} of 237",
 'f1': f"averages {F(y, 'TFR'):.2f} children per woman, which makes it the 12th-smallest", 'f2': f"The figure was {F(1958, 'TFR'):.2f} in 1958",
 'f3': f"peaked in 1960 ({c(B(1960))}); the 2026 projection has {c(B(y))}",
 'b1': f"pairs {c(D(y))} deaths with {c(B(y))} births, a shortfall of {c(D(y) - B(y))}", 'b2': f"the projected net gain is {c(NM(y))}",
 's1': f"the UN sex ratio stands at {SR(y):.1f}", 's2': f"older than {F(y, 'MedianAgePop'):.1f} years; the median age first tops 40 in 2030 and reaches {F(2100, 'MedianAgePop'):.1f} by 2100",
 's3': f"Lifespan at birth averages {F(y, 'LEx'):.1f} years",
 'q1': f"The UN puts mid-1950 at {c(P(I, 1950))}. Its 2026 projection of {c(P(I, y))} is about 1.8 times", 'q2': f"2019, at {c(P(I, 2019))} on 1 July",
 'q3': f"Nearly all: {p1(U[y])} of residents in 2026", 'q4': f"again in 2019 (a net loss of {c(-NM(2019))})", 'q5': f"A UN projection of {c(P(I, 2100))}, about {cut} below 2026 and the lowest total since 1956"}
page = _h.unescape(open('dist/country/curacao/population/index.html').read())
assert f"Curaçao is put at {th(P(I, y))} for 2026 by the UN, under the 2019 top of {c(P(I, 2019))}; fertility sits at {F(y, 'TFR'):.2f} and deaths exceed births." in page, 'meta description'
assert f"Curaçao Population 2026 ({round(P(I, y) / 1e3)}K): Leap in 2018, Top in 2019" in page, 'title'
sys.exit(run('curacao', I, exp, ['ld'], yrs) > 0)
