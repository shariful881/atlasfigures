# Run after `npm run build`: python3 scripts/verify/french-guiana.py
# Independent check of every figure on /country/french-guiana/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
AFR = {"910", "911", "912", "913", "914"}; LAC = {"915", "916", "931"}; OCE = {"927", "928", "954", "957"}
I = 'GUF'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/french-guiana.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
lac = countries(y, 0, LAC); sa = countries(y, 0, {'931'})
assert sorted(lac, key=lambda k: -f(k, y, 'TFR'))[0] == I and sorted(sa, key=lambda k: -f(k, y, 'PopGrowthRate'))[0] == I and sorted(sa, key=lambda k: f(k, y, 'MedianAgePop'))[0] == I
assert 13.5 < P(I, y) / P(I, 1950) < 14 and sorted(lac, key=lambda k: f(k, y, 'PopDensity'))[:2] == ['FLK', I]
assert all(P(I, yr) > P(I, yr - 1) for yr in S(1951, 2100)) and all(P(I, yr) < 1e6 for yr in R) and 2.4 < P(I, 2100) / P(I, y) < 2.5
assert all(NM(yr) > 0 for yr in S(1953, 2008)) and NM(2009) < 0 and all(NM(yr) < 0 for yr in S(2015, 2029)) and all(NM(yr) > 0 for yr in S(2030, 2100)) and max(R, key=NM) == 2004
assert max(S(1950, y), key=B) == 2021 and all(B(yr) > D(yr) for yr in R)
exp = exp_base(I, y, U) | {'ld': th(P(I, y)), 'ans': f"French Guiana near {th(P(I, y))}", 'ans1': ", some fourteenfold the 1950 level", 'ans2': f"regional-best fertility rate of {F(y, 'TFR'):.2f}",
 's1': f"{F(y, 'TFR'):.2f} children" if False else f"an average of {F(y, 'TFR'):.2f} babies per woman", 's1b': f"The median resident is {F(y, 'MedianAgePop'):.1f}, South America's youngest", 's1c': f"births in 2021 ({c(B(2021))})",
 's2': f"{p1(F(y, 'PopGrowthRate'))} a year in the 2026 projection", 's2b': f"from {c(P(I, 1950))} in 1950 to {c(P(I, y))}", 's2c': f"all the way to {th(P(I, 2100))} in 2100",
 's3': f"{c(land(I))} km² of land and roughly {c(f(I, y, 'PopDensity'))} inhabitants per km²", 's3b': f"make up {p1(U[y])}", 's4': f"largest net gain in 2004 ({c(NM(2004))})",
 'q3': f"Roughly {c(f(I, y, 'PopDensity'))} residents share each km²", 'q4': f"most of all in 2004 ({c(NM(2004))})", 'q5': f"About {th(P(I, 2100))}"}
page = _h.unescape(open('dist/country/french-guiana/population/index.html').read())
assert f"reaches {th(P(I, y))} in the 2026 UN projection, about 14 times 1950; women average {F(y, 'TFR'):.2f} births" in page, 'meta description'
sys.exit(run('french-guiana', I, exp, ['ld'], yrs) > 0)
