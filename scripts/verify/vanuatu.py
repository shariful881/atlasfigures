# Run after `npm run build`: python3 scripts/verify/vanuatu.py
# Independent check of every figure on /country/vanuatu/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
AFR = {"910", "911", "912", "913", "914"}; LAC = {"915", "916", "931"}; OCE = {"927", "928", "954", "957"}
I = 'VUT'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/vanuatu.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
mel = countries(y, 0, {'928'}); oce = countries(y, 0, OCE)
assert all(P(I, yr) > P(I, yr - 1) for yr in S(1951, 2100)) and 6.5 < P(I, y) / P(I, 1950) < 6.8
assert sorted(mel, key=lambda k: -f(k, y, 'TFR'))[0] == I and sorted(oce, key=lambda k: -f(k, y, 'TFR'))[:2] == ['WSM', I]
assert sorted(mel, key=lambda k: f(k, y, 'MedianAgePop'))[0] == I
assert U[y] < 25 and all(v is None or v < 50 for v in U.values())
assert all(NM(yr) < 0 for yr in S(1977, 2021)) and NM(1976) > 0 and NM(2022) == 0 and NM(2023) == 0 and all(NM(yr) < 0 for yr in S(2024, 2100)) and min(R, key=NM) == 2010
assert all(NM(yr) == 0 for yr in S(1957, 1967)) and NM(1956) != 0 and NM(1968) != 0
assert max(R, key=B) == 2073 and all(B(yr) > D(yr) for yr in R) and 2.5 < P(I, 2100) / P(I, y) < 2.6
exp = exp_base(I, y, U) | {'ld': th(P(I, y)), 'ans': f"{th(P(I, y))} residents for Vanuatu in 2026", 'ans2': f"women average {F(y, 'TFR'):.2f} births, a Melanesian high",
 's1': f"Each year from 1950 ({c(P(I, 1950))}) to 2026 ({c(P(I, y))}) tops the one before", 's1b': f"continues upward to {th(P(I, 2100))} by 2100",
 'f': f"{F(y, 'TFR'):.2f} as the 2026 fertility rate, lower than {F(1950, 'TFR'):.2f} in 1950", 'm': f"The median age, {F(y, 'MedianAgePop'):.1f}, is Melanesia's lowest",
 'u': f"Just {p1(U[y])} of Ni-Vanuatu are classed urban", 'u2': f"up from {p1(U[1950])} in 1950", 'nm': f"peaking at {c(-NM(2010))} in 2010",
 'bd': f"({c(B(y))} against {c(D(y))} in 2026)", 'q3': f"{p1(U[y])} are urban under the national definition", 'q4': f"biggest gap in 2010 ({c(-NM(2010))})"}
page = _h.unescape(open('dist/country/vanuatu/population/index.html').read())
assert f"near {th(P(I, y))}, 6.6 times the 1950 figure; women average {F(y, 'TFR'):.2f} children, the most in Melanesia" in page, 'meta description'
sys.exit(run('vanuatu', I, exp, ['ld'], yrs) > 0)
