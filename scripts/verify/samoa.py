# Run after `npm run build`: python3 scripts/verify/samoa.py
# Independent check of every figure on /country/samoa/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
import html as _h
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101); S = lambda a, b: range(a, b + 1); y = 2026
th = lambda v: f"{c(round(v / 1e3))} thousand"
OCE = {"927", "928", "954", "957"}
I = 'WSM'; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/samoa.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
allc = countries(y); oce = countries(y, 0, OCE); pol = countries(y, 0, {'957'})
assert len(allc) == 237 and len(oce) == 23
assert sorted(pol, key=lambda k: -P(k, y))[:2] == ['PYF', I], 'second in Polynesia'
assert 2.45 < P(I, y) / P(I, 1950) < 2.5, 'almost 2.5-fold'
assert all(P(I, yr) > P(I, yr - 1) for yr in S(1951, 2100)), 'larger every year'
assert min(yr for yr in R if P(I, yr) >= 2e5) == 2014
assert all(NM(yr) < 0 for yr in R) and min(R, key=NM) == 1984, 'net loss every year; largest 1984'
lost = -sum(NM(yr) for yr in S(1950, 2023)); assert 0.9 < lost / P(I, y) < 1
assert 0.5 < -NM(y) / B(y) < 0.55, 'just over half of births'
assert sorted(allc, key=lambda k: f(k, y, 'NetMigrations') / f(k, y, 'TPopulation1July')).index(I) == 7, 'eighth-largest loss per head'
flat = P(I, 1991) - P(I, 1982); assert 0 < flat < 3000
nat84 = B(1984) - D(1984); assert 0.99 < -NM(1984) / nat84 < 1
uy = [yr for yr in U if U[yr] is not None]
assert max(uy, key=lambda yr: U[yr]) == 2001 and all(U[yr] < U[yr - 1] for yr in S(2002, 2021))
assert sum(1 for k in allc if urban(k).get(y) is not None and urban(k)[y] < U[y]) == 5, 'five lower urban shares'
assert sorted(oce, key=lambda k: f(k, y, 'MedianAgePop'))[0] == I, 'youngest median in Oceania'
top = lambda yr: max(countries(yr, 0, OCE), key=lambda k: f(k, yr, 'TFR')) == I
assert all(top(yr) for yr in S(2008, 2026)) and not top(2007), 'top fertility in Oceania 2008–2026'
assert max(R, key=lambda yr: F(yr, 'TFR')) == 1959
assert 3.85 < B(y) / D(y) < 4
assert min(yr for yr in R if P(I, yr) >= 3e5) == 2062 and max(R, key=B) == 2041
exp = exp_base(I, y, U) | {'ld': th(P(I, y)),
 'ans': f"Samoa has close to {th(P(I, y))} inhabitants in the UN's 2026 projection, up from {c(P(I, 1950))} in 1950, although outflows outnumber inflows in all 151 years",
 's1': f"Roughly {th(P(I, y))}, by the UN's 2026 projection, putting Samoa {ordn(rank(I, y))} worldwide and runner-up in Polynesia to French Polynesia",
 's1b': "the 200 thousand mark was passed in 2014",
 'm1': f"About {th(lost)} on balance", 'm2': f"The largest one-year loss came in 1984 ({c(-NM(1984))})",
 'm3': f"projected net loss of {c(-NM(y))} equals just over half of the year's {c(B(y))} births", 'm4': 'eighth-largest of 237 UN entries',
 'f1': f"From 1982 to 1991 Samoa went from {c(P(I, 1982))} to {c(P(I, 1991))}, a gain of only {c(flat)} in nine years",
 'f2': f"In 1984 the net outflow of {c(-NM(1984))} came within a whisker of the {c(nat84)}",
 'u1': f"topped out at {p1(U[2001])} in 2001", 'u2': f"stands at {p1(U[y])} for 2026; only five of 237", 'u3': f"projects {p1(U[2050])} for 2050",
 'a1': f"at {F(y, 'MedianAgePop'):.1f} years it is the lowest of Oceania's 23", 'a2': f"Fertility stands at {F(y, 'TFR'):.2f}, topping Oceania annually over 2008–2026, after reaching {F(1959, 'TFR'):.2f} in 1959",
 'a3': f"2026 births ({c(B(y))}) run close to four times deaths ({c(D(y))})", 'a4': f"births peaking in 2041, the total passing 300 thousand in 2062, then ending the century at {th(P(I, 2100))}",
 'q1': f"with {th(P('ASM', y))} people projected for 2026", 'q3': f"leavers exceeded newcomers by {c(-NM(1984))}",
 'q4': f"{F(y, 'TFR'):.2f} for 2026, as projected by the UN, down from a high of {F(1959, 'TFR'):.2f} in 1959", 'q5': f"gets there in 2062; its final year, 2100, shows {th(P(I, 2100))}"}
page = _h.unescape(open('dist/country/samoa/population/index.html').read())
assert f"Samoa, per the UN for 2026: {th(P(I, y))} people, the youngest median age in Oceania and more departures than arrivals in every UN year 1950–2100." in page, 'meta description'
sys.exit(run('samoa', I, exp, ['ld'], yrs) > 0)
