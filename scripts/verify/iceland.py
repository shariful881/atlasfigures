# Run after `npm run build`: python3 scripts/verify/iceland.py
# Independent check of every figure on /country/iceland/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'ISL'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/iceland.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); S = lambda a, b: range(a, b + 1); sr = f"{mf(I):.1f}"
eu = countries(y, 0, EUROPE); ne = countries(y, 0, {'924'})
assert sorted(eu, key=lambda k: f(k, y, 'PopDensity'))[0] == I and len(allc) == 237 and sorted(allc, key=lambda k: f(k, y, 'PopDensity')).index(I) == 7
assert len(ne) == 14 and sorted(ne, key=lambda k: -f(k, y, 'PopGrowthRate'))[0] == I and sorted(ne, key=lambda k: -urban(k)[y])[0] == I
assert sorted(ne, key=lambda k: -f(k, y, 'PopGrowthRate'))[:3] == [I, 'IRL', 'FRO'] and len({p1(f(k, y, 'PopGrowthRate')) for k in [I, 'IRL', 'FRO']}) == 1 and 2.95 < P(I, 2049) / P(I, 1950) < 3.1
assert sorted(allc, key=lambda k: -f(k, y, 'LEx')).index(I) == 24
assert min(R, key=NM) == 2009 and max(R, key=NM) == 2017 and all(NM(yr) > 0 for yr in S(2013, 2100)) and all(NM(yr) < 0 for yr in S(2009, 2012))
assert any(NM(yr) > 0 for yr in S(1950, 2012)) and any(NM(yr) < 0 for yr in S(1950, 2012))
assert max(R, key=B) == 2009 and all(F(yr, 'TFR') < 2.1 for yr in S(2011, 2100)) and F(2010, 'TFR') >= 2.1
assert max(R, key=lambda yr: P(I, yr)) == 2049 and all(P(I, yr) < P(I, yr - 1) for yr in S(2050, 2100))
assert all(D(yr) > B(yr) for yr in S(2045, 2100)) and all(B(yr) >= D(yr) for yr in S(1950, 2044)) and 2.75 < P(I, y) / P(I, 1950) < 2.85
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)), 'ans': f"averages only about {c(f(I, y, 'PopDensity'))} per km²", 'ans2': "its yearly growth narrowly leads Northern Europe",
 'd': f"roughly {c(f(I, y, 'PopDensity'))} inhabitants per km² across {c(land(I))} km²", 'u': f"{p1(U[y])} count as urban",
 'out': f"in 2009, {c(-NM(2009))}, and further losses up to 2012", 'in': f"peaking at {c(NM(2017))} in 2017", 'g': f"a whisker above Ireland and the Faroe Islands; all three show {p1(f(I, y, 'PopGrowthRate'))} a year once rounded",
 'p50': f"when {c(P(I, 1950))} lived here", 'b': f"maximum in 2009 at {c(B(2009))}", 'tfr': f"fertility, {F(y, 'TFR'):.2f} now", 'le': f"expect {F(y, 'LEx'):.1f} years, 25th-longest of 237",
 'pk': f"projected total hits {th(P(I, 2049))}", 'p2100': f"projection drops to {th(P(I, 2100))}", 'q2': f"and {c(-NM(2009))} more leaving than arriving in 2009",
 'q3': f"{c(NM(2017))} net, in 2017. Every year from 2013 shows a gain, including {c(NM(y))} for 2026", 'q4': f"Very: {p1(U[y])} urban",
 'q5': f"rise to {c(P(I, 2049))} in 2049", 'q5b': f"its 2100 value is {c(P(I, 2100))}" , 'ld': th(P(I, y))}
sys.exit(run('iceland', I, exp, ['population (millions)', 'ld'], yrs) > 0)
