# Run after `npm run build`: python3 scripts/verify/sao-tome-and-principe.py
# Independent check of every figure on /country/sao-tome-and-principe/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
I = 'STP'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/sao-tome-and-principe.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); afr = countries(y, 0, AFRICA); ma = countries(y, 0, {'911'})
assert len(allc) == 237 and len(afr) == 58 and len(ma) == 9 and I in ma
bysize = sorted(afr, key=lambda k: -P(k, y))
assert sorted(ma, key=lambda k: -P(k, y))[-1] == I and bysize[55:] == [I, 'SYC', 'SHN'] and rank(I, y) == 188
assert 3.95 < P(I, y) / P(I, 1950) < 4.1 and all(P(I, yr) > P(I, yr - 1) for yr in S(1951, 2100))
assert sorted(ma, key=lambda k: -f(k, y, 'PopDensity'))[0] == I
assert sorted(afr, key=lambda k: -f(k, y, 'PopDensity')).index(I) == 10
assert min(yr for yr in U if U[yr] and U[yr] > 50) == 1997 and all(U[yr] > 50 for yr in S(1997, 2050))
assert 124.5 < mf(I, 1950) < 125.5 and mf(I, 1985) >= 100 and all(mf(I, yr) < 100 for yr in S(1986, 2100))
assert sum(NM(yr) < 0 for yr in R) == 150 and float(raw[I][2020]['NetMigrations']) == 0 and min(R, key=NM) == 2000
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1975 and min(yr for yr in R if F(yr, 'TFR') < 3) == 2037 and all(F(yr, 'TFR') < 3 for yr in S(2037, 2100))
assert sorted(ma, key=lambda k: f(k, y, 'TFR'))[0] == I and sorted(ma, key=lambda k: -f(k, y, 'LEx'))[0] == I and sorted(ma, key=lambda k: f(k, y, 'PopGrowthRate'))[0] == I
assert 5 < B(y) / D(y) < 5.2
assert min(yr for yr in R if P(I, yr) >= 5e5) == 2084 and 2.1 < P(I, 2100) / P(I, y) < 2.25
exp = exp_base(I, y, U) | {'ld': th(P(I, y)),
 'ans': f"São Tomé and Príncipe numbers close to {th(P(I, y))} people in the UN's 2026 projection, the lowest headcount of Middle Africa's nine countries and areas, yet at {c(F(y, 'PopDensity'))} per km² the highest density",
 's1': f"Around {th(P(I, y))}, by the UN projection for mid-year", 's1b': f"the total ranks {ordn(rank(I, y))} of 237 worldwide", 's1c': f"Starting from {th(P(I, 1950))} in 1950",
 'd': f"With {c(F(y, 'PopDensity'))} inhabitants on each km²", 'd2': "11th among Africa's 58 UN entries", 'd3': f"The UN land figure is {c(land(I))} km²",
 'u': f"with the share at {p1(U[y])} in 2026 against {p1(U[1950])} in 1950",
 'sx': f"at roughly {round(mf(I, 1950))} men per 100 women", 'sx2': f"the projection has {c(K(I, y, 'TPopulationFemale1July'))} women and girls beside {c(K(I, y, 'TPopulationMale1July'))} men and boys",
 'mig': f"The deepest annual loss was in 2000, at {c(-NM(2000))} people", 'b': f"sets {c(B(y))} births against {c(D(y))} deaths, about five to one",
 'tfr': f"Women now average {F(y, 'TFR'):.2f} children, down from the 1975 high of {F(1975, 'TFR'):.2f}",
 'le': f"life expectancy, {F(y, 'LEx'):.1f} years, at the top, and yearly growth, {p1(F(y, 'PopGrowthRate'))}, at the bottom", 'med': f"younger than {F(y, 'MedianAgePop'):.1f}",
 'p2100': f"About {th(P(I, 2100))}, according to the UN projection", 'half': "passes 500 thousand in 2084", 'b3': "under three children per woman from 2037",
 'q2': f"The UN estimates {c(P(I, 1950))} people in 1950 and projects {c(P(I, y))} for 2026", 'q1': f"The islands rank {ordn(rank(I, y))} of 237 worldwide with a projected {c(P(I, y))} residents in 2026",
 'q3': f"the ratio stood near {round(mf(I, 1950))} men per 100 women", 'q4': f"In 2000 the islands came out {c(-NM(2000))} people down on migration", 'q5': f"stands near {th(P(I, 2100))} in 2100"}
page = _h.unescape(open('dist/country/sao-tome-and-principe/population/index.html', encoding='utf-8').read())
assert f"count of {th(P(I, y))} people and {round(f(I, y, 'PopDensity'))} per km², both the smallest and the densest population in Middle Africa" in page, 'meta description'
sys.exit(run('sao-tome-and-principe', I, exp, ['ld'], yrs) > 0)
