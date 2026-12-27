# Run after `npm run build`: python3 scripts/verify/new-caledonia.py
# Independent check of every figure on /country/new-caledonia/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
AFR = {"910", "911", "912", "913", "914"}; LAC = {"915", "916", "931"}; OCE = {"927", "928", "954", "957"}
I = 'NCL'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/new-caledonia.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
mel = countries(y, 0, {'928'}); sr = f"{mf(I):.1f}"
assert len(mel) == 5 and sorted(mel, key=lambda k: -f(k, y, 'MedianAgePop'))[0] == I and sorted(mel, key=lambda k: -f(k, y, 'LEx'))[0] == I
assert sorted(mel, key=lambda k: -urban(k)[y])[0] == I and sorted(mel, key=lambda k: f(k, y, 'TFR'))[0] == I and sorted(mel, key=mf)[0] == I
assert all(F(yr, 'TFR') < 2.1 for yr in S(2015, 2100)) and F(2014, 'TFR') >= 2.1
pk = max(R, key=lambda yr: P(I, yr))
assert pk == 2067 and [yr for yr in S(1951, pk) if P(I, yr) < P(I, yr - 1)] == [2018] and all(P(I, yr) < P(I, yr - 1) for yr in S(pk + 1, 2100))
assert min(R, key=NM) == 2018 and all(NM(yr) < 0 for yr in S(2015, 2021)) and NM(2014) > 0 and all(NM(yr) > 0 for yr in S(2022, 2100))
assert all(D(yr) > B(yr) for yr in S(2060, 2100)) and all(B(yr) >= D(yr) for yr in S(1950, 2059)) and max(R, key=B) == 2000
exp = exp_base(I, y, U) | {'ld': th(P(I, y)), 'ans': f"UN projection is near {th(P(I, y))}", 'ans1': f"and a {F(y, 'MedianAgePop'):.1f} -year median age leads Melanesia's five",
 's1': f"oldest median ({F(y, 'MedianAgePop'):.1f}), longest life expectancy ({F(y, 'LEx'):.1f} years), largest urban share ({p1(U[y])}), lowest fertility ({F(y, 'TFR'):.2f}) and fewest males per 100 females ({sr})",
 's2': f"deepest in 2018, at {c(-NM(2018))}", 's2b': f"positive again ({c(NM(y))} in 2026)", 's3': f"2067 is the medium-variant summit, at {c(P(I, 2067))}",
 's3b': f"their 2000 high of {c(B(2000))}", 's3c': f"so 2100 ends near {th(P(I, 2100))}", 'q2': f"2067 is the medium-variant top ({c(P(I, 2067))})",
 'q4': f"The record for births is 2000 ({c(B(2000))}); the 2026 projection is {c(B(y))}", 'q4b': f"is {F(y, 'TFR'):.2f} today", 'q5': f"most in 2018 ({c(-NM(2018))} net)"}
page = _h.unescape(open('dist/country/new-caledonia/population/index.html').read())
assert f"stands at {th(P(I, y))} in UN projections for 2026; among Melanesia's five UN entries it has the oldest median age ({F(y, 'MedianAgePop'):.1f})" in page, 'meta description'
sys.exit(run('new-caledonia', I, exp, ['ld'], yrs) > 0)
