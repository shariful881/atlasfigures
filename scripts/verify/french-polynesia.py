# Run after `npm run build`: python3 scripts/verify/french-polynesia.py
# Independent check of every figure on /country/french-polynesia/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
OCE = {"927", "928", "954", "957"}
I = 'PYF'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/french-polynesia.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); oce = countries(y, 0, OCE); pol = countries(y, 0, {'957'})
assert len(allc) == 237 and len(oce) == 23 and len(pol) == 9
# largest in Polynesia; more than fourfold since 1950
assert sorted(pol, key=lambda k: -P(k, y))[0] == I and 4.3 < P(I, y) / P(I, 1950) < 4.5
# dips only 2018 and 2019 up to 2026; peak 2040 (projection), lower every year after; 2100 below 1990
assert [yr for yr in S(1951, y) if P(I, yr) <= P(I, yr - 1)] == [2018, 2019]
assert max(R, key=lambda yr: P(I, yr)) == 2040 and all(P(I, yr) < P(I, yr - 1) for yr in S(2041, 2100)) and P(I, 2100) < P(I, 1990)
# life expectancy: first of 23 in Oceania, 8th of 237, above Australia after rounding
le = sorted(allc, key=lambda k: -f(k, y, 'LEx'))
assert sorted(oce, key=lambda k: -f(k, y, 'LEx'))[0] == I and le.index(I) == 7 and f"{f('AUS', y, 'LEx'):.1f}" < f"{F(y, 'LEx'):.1f}"
# births record 1988, 2026 under half; fertility < 2.1 from 2011 (2010 not); second-lowest in Oceania after WLF
assert max(R, key=B) == 1988 and 0.45 < B(y) / B(1988) < 0.5
assert all(F(yr, 'TFR') < 2.1 for yr in S(2011, 2100)) and F(2010, 'TFR') >= 2.1
assert sorted(oce, key=lambda k: f(k, y, 'TFR'))[:2] == ['WLF', I]
# deaths above births every year from 2046, never before
assert all(D(yr) > B(yr) for yr in S(2046, 2100)) and all(B(yr) > D(yr) for yr in S(1950, 2045))
# median lowest in 1970, more than doubled
assert min(R, key=lambda yr: F(yr, 'MedianAgePop')) == 1970 and 2 < F(y, 'MedianAgePop') / F(1970, 'MedianAgePop') < 2.5
# net migration negative every year 2004–2100, positive 2003; largest net loss 2018
assert all(NM(yr) < 0 for yr in S(2004, 2100)) and NM(2003) > 0 and min(R, key=NM) == 2018
LE = lambda k: f"{f(k, y, 'LEx'):.1f}"
exp = exp_base(I, y, U) | {'ld': th(P(I, y)),
 'ans': f"With roughly {th(P(I, y))} residents in this year's UN medium-variant figure, French Polynesia outnumbers the other eight Polynesian entries, while a lifespan at birth of {LE(I)} years is the longest in Oceania",
 's1': f"French Polynesia, whose {th(P(I, y))} outweighs each of the eight other Polynesian entries", 's1b': f"Back in 1950 the count was {th(P(I, 1950))}, so it has grown more than fourfold",
 's1c': f"Worldwide it ranks {ordn(rank(I, y))} of 237, and its {c(land(I))} km² of land hold {c(f(I, y, 'PopDensity'))} people per km²",
 'p': f"Not yet: 2040 is the projected crest, at {th(P(I, 2040))} residents (UN projection)", 'p2': "just two dips, in 2018 and in 2019",
 'p3': f"2100 arrives with {th(P(I, 2100))}, a smaller total than 1990 had",
 'le': f"French Polynesia at {LE(I)} years for 2026, against {LE('AUS')} in Australia", 'le2': "No other of Oceania's 23 entries does better, and the global placing is 8th out of 237",
 'le3': f"Back in 1950 the same measure stood at {f(I, 1950, 'LEx'):.1f} years",
 'b': f"To under half of their 1988 record: {c(B(1988))} babies then, {c(B(y))} projected for 2026", 'b2': f"Fertility of {F(y, 'TFR'):.2f} per woman has remained under 2.1 since 2011 and is Oceania's second-lowest, after Wallis and Futuna",
 'b3': f"The median age has climbed to {F(y, 'MedianAgePop'):.1f}, over double its 1970 low of {F(1970, 'MedianAgePop'):.1f}", 'b4': "From 2046 the UN projection has deaths outnumbering births",
 'm': f"The widest gap was 2018's net outflow of {c(-NM(2018))}; this year's UN figure is a net loss of {c(-NM(y))}",
 'q1': f"Its {th(P(I, y))} for 2026 (UN projection)", 'q2': f"newborns can expect {LE(I)} years there, Australians {LE('AUS')}",
 'q3': f"crests in 2040 at {th(P(I, 2040))}", 'q3b': f"ending near {th(P(I, 2100))} in 2100", 'q5': f"deepest single-year net loss: {c(-NM(2018))}"}
page = _h.unescape(open('dist/country/french-polynesia/population/index.html').read())
assert f"French Polynesia, {th(P(I, y))} strong in the 2026 UN projection, outnumbers Polynesia's eight other UN entries; its {LE(I)}-year life expectancy leads Oceania." in page, 'meta description'
sys.exit(run('french-polynesia', I, exp, ['ld'], yrs) > 0)
