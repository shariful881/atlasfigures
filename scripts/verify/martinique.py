# Run after `npm run build`: python3 scripts/verify/martinique.py
# Independent check of every figure on /country/martinique/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
AFR = {"910", "911", "912", "913", "914"}; LAC = {"915", "916", "931"}; OCE = {"927", "928", "954", "957"}
I = 'MTQ'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/martinique.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); lac = countries(y, 0, LAC); sr = f"{mf(I):.1f}"
assert max(R, key=lambda yr: P(I, yr)) == 1999 and [yr for yr in S(2000, 2100) if P(I, yr) > P(I, yr - 1)] == [2007]
assert len(lac) == 50 and sorted(lac, key=lambda k: -f(k, y, 'MedianAgePop'))[0] == I and sorted(allc, key=mf)[:3] == ['HKG', 'GLP', I]
nat = lambda yr: B(yr) - D(yr)
assert all(nat(yr) < 0 for yr in S(2020, 2022)) and nat(2023) >= 0 and all(nat(yr) < 0 for yr in S(2024, 2100)) and all(nat(yr) >= 0 for yr in S(1950, 2019))
assert all(NM(yr) > 0 for yr in S(1983, 1998)) and all(NM(yr) < 0 for yr in S(1955, 1982)) and all(NM(yr) < 0 for yr in S(1999, 2100))
assert min(yr for yr in S(2027, 2100) if P(I, yr) < P(I, 1950)) == 2074 and all(P(I, yr) >= P(I, 1950) for yr in S(1951, 2073))
assert sorted(lac, key=lambda k: -f(k, y, 'LEx'))[:2] == ['BLM', I] and max(R, key=B) == 1962 and all(B(yr) > B(y) for yr in S(1950, y - 1))
lost = P(I, 1999) - P(I, y)
exp = exp_base(I, y, U) | {'ld': th(P(I, y)), 'kf': f"Men per 100 women {sr}", 'ans': f"{th(P(I, y))} people live in Martinique by the UN's 2026 projection, {th(lost)} below its 1999 high",
 's1': f"the median Martinican is {F(y, 'MedianAgePop'):.1f}, up from {F(1950, 'MedianAgePop'):.1f} in 1950", 's1b': f"Lifespans average {F(y, 'LEx'):.1f} years, second regionally to Saint Barthélemy",
 's1c': f"from a 1962 high of {c(B(1962))} to {c(B(y))}", 's3': f"sinks under the {c(P(I, 1950))} recorded for 1950 and reaches about {th(P(I, 2100))} by 2100",
 's3b': f"after the 1999 peak of {c(P(I, 1999))}", 's4': f"give {sr} as the number of males per hundred females", 'q1': f"1999, with {c(P(I, 1999))} on the UN's books",
 'q2': f"The median is {F(y, 'MedianAgePop'):.1f}", 'q2b': f"in 1950 it was {F(1950, 'MedianAgePop'):.1f}", 'q3': f"(2026: {c(D(y))} deaths against {c(B(y))} births)", 'q5': f"{sr}. Only Hong Kong and Guadeloupe are lower"}
page = _h.unescape(open('dist/country/martinique/population/index.html').read())
assert f"down to {th(P(I, y))} people (UN, 2026), {th(lost)} short of 1999, and with a {F(y, 'MedianAgePop'):.1f}-year median" in page, 'meta description'
sys.exit(run('martinique', I, exp, ['ld'], yrs) > 0)
