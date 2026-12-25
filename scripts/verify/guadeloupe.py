# Run after `npm run build`: python3 scripts/verify/guadeloupe.py
# Independent check of every figure on /country/guadeloupe/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'GLP'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/guadeloupe.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); S = lambda a, b: range(a, b + 1); sr = f"{mf(I):.1f}"
car = countries(y, 0, {'915'})
assert max(R, key=lambda yr: P(I, yr)) == 1999 and all(P(I, yr) < P(I, yr - 1) for yr in S(2019, 2100)) and P(I, 2018) >= P(I, 2017)
assert len(allc) == 237 and sorted(allc, key=mf)[:2] == ['HKG', I] and sorted(car, key=mf)[0] == I
assert sorted(allc, key=lambda k: -f(k, y, 'MedianAgePop')).index(I) == 9 and sorted(car, key=lambda k: -f(k, y, 'MedianAgePop'))[:2] == ['MTQ', I]
assert sorted(car, key=lambda k: -f(k, y, 'LEx')).index(I) == 2
assert max(R, key=B) == 1962 and all(B(yr) > B(y) for yr in S(1950, y - 1))
assert all(D(yr) > B(yr) for yr in S(2027, 2100)) and all(B(yr) >= D(yr) for yr in S(1950, y))
assert all(NM(yr) < 0 for yr in S(2018, 2100)) and NM(2017) > 0 and min(R, key=NM) == 2022 and max(R, key=NM) == 2017
lost = P(I, 1999) - P(I, y)
assert [yr for yr in S(2000, 2018) if P(I, yr) > P(I, yr - 1)] == [2007, 2008, 2009, 2011, 2012, 2016, 2017, 2018]
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'kf ratio': f"Men per 100 women {sr}", 'ans': f"some {th(lost)} under its 1999 high, and half of them are older than {f(I, y, 'MedianAgePop'):.1f}",
 'pk': f"{c(P(I, 1999))} in 1999 versus {c(P(I, y))} this year", 'p2100': f"decline on to {th(P(I, 2100))} by 2100", 'med': f"midpoint age of {f(I, y, 'MedianAgePop'):.1f}, against {f(I, 1950, 'MedianAgePop'):.1f} in 1950",
 'b': f"from {c(B(1962))} in 1962, the busiest year, to {c(B(y))} in 2026", 'sr': f"give {sr} as the count of males per 100 females", 'le': f"Life expectancy, {f(I, y, 'LEx'):.1f} years, ranks third in the Caribbean",
 'nm': f"most of all in 2022 ({c(-NM(2022))}) and 2021 ({c(-NM(2021))})", 'in': f"in 2017: {c(NM(2017))}", 'q1': f"that July's total at {c(P(I, 1999))}. The 2026 level is {c(lost)} short",
 'q3': f"{sr} males to 100 females", 'q4': f"older than {f(I, y, 'MedianAgePop'):.1f}. That is the world's tenth-highest median", 'q4b': f"(1950: {f(I, 1950, 'MedianAgePop'):.1f})",
 'q5': f"In 2022, at {c(-NM(2022))} by UN reckoning", 'ld': th(P(I, y))}
import html as _h
assert f"{th(lost)} below the 1999 high; median age {f(I, y, 'MedianAgePop'):.1f}" in _h.unescape(open('dist/country/guadeloupe/population/index.html').read()), 'meta description'
sys.exit(run('guadeloupe', I, exp, ['population (millions)', 'ld'], yrs) > 0)
