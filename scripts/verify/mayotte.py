# Run after `npm run build`: python3 scripts/verify/mayotte.py
# Independent check of every figure on /country/mayotte/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
AFR = {"910", "911", "912", "913", "914"}; LAC = {"915", "916", "931"}; OCE = {"927", "928", "954", "957"}
I = 'MYT'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/mayotte.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); afr = countries(y, 0, AFR); ea = countries(y, 0, {'910'})
assert len(allc) == 237
dens = sorted(allc, key=lambda k: -f(k, y, 'PopDensity'))
assert dens.index(I) == 14 and sorted(afr, key=lambda k: -f(k, y, 'PopDensity'))[0] == I
assert 16.5 < P(I, y) / P(I, 1950) < 17.5
assert sorted(allc, key=lambda k: -f(k, y, 'PopGrowthRate')).index(I) < 10 and sorted(allc, key=lambda k: f(k, y, 'MedianAgePop')).index(I) == 10
assert 12 < B(y) / D(y) < 13 and all(B(yr) > D(yr) for yr in R)
assert all(P(I, yr) / P(I, yr - 1) > 1.06 for yr in S(1986, 1996)) and P(I, 1985) / P(I, 1984) <= 1.06 and P(I, 1997) / P(I, 1996) <= 1.06
assert all(P(I, yr) > P(I, yr - 1) for yr in S(1951, 2100))
assert min(yr for yr in R if P(I, yr) >= 1e6) == 2074 and 3.9 < P(I, 2100) / P(I, y) < 4
assert min(yr for yr in U if U[yr] and U[yr] > 50) == 1994 and all(U[yr] > 50 for yr in S(1994, 2050))
uafr = [k for k in afr if urban(k).get(y) is not None]
assert sorted(uafr, key=lambda k: -urban(k)[y])[:2] == ['REU', I] and sorted(ea, key=lambda k: -f(k, y, 'LEx'))[:2] == ['REU', I]
assert min(R, key=NM) == 2018 and all(NM(yr) > 0 for yr in S(1979, 2001)) and NM(1978) == 0 and all(NM(yr) < 0 for yr in S(1950, 1977))
exp = exp_base(I, y, U) | {'ld': th(P(I, y)), 'ans': f"close to {th(P(I, y))} residents, some seventeen times the 1950 figure, packed at {c(f(I, y, 'PopDensity'))} per km²",
 's1': f"From {c(P(I, 1950))} in 1950 the headcount has climbed", 's1b': f"The 2026 rate, {p1(f(I, y, 'PopGrowthRate'))}, is among the ten highest of 237",
 'd': f"{c(P(I, y))} inhabitants squeezed onto {c(land(I))} km² of land, or {c(f(I, y, 'PopDensity'))} per km²", 'd2': 'worldwide Mayotte ranks 15th of 237',
 'b': f"the 2026 projection has {c(B(y))} births set beside {c(D(y))} deaths", 'b2': f"half the Mahoran population is below age {F(y, 'MedianAgePop'):.1f}, the 11th-youngest",
 'u': f"from {p1(U[1950])} in 1950 to {p1(U[y])}, second in Africa after Réunion", 'le': f"life expectancy ({F(y, 'LEx'):.1f} years) is likewise second in Eastern Africa",
 'mil': "crosses 1 million in 2074", 'p2100': f"nears {P(I, 2100) / 1e6:.1f} million, almost four times today", 'out': f"steepest net exit in 2018 ({c(-NM(2018))})",
 'q1': f"From {c(P(I, 1950))} in 1950 to {c(P(I, y))} in the 2026 UN projection", 'q2': f"{c(f(I, y, 'PopDensity'))} inhabitants on each km²", 'q5': f"outnumbered newcomers by {c(-NM(2018))}"}
page = _h.unescape(open('dist/country/mayotte/population/index.html').read())
assert f"at {th(P(I, y))}, about 17 times its 1950 headcount, with {round(f(I, y, 'PopDensity'))} per km²" in page, 'meta description'
sys.exit(run('mayotte', I, exp, ['ld'], yrs) > 0)
