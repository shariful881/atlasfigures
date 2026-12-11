# Run after `npm run build`: python3 scripts/verify/macao.py
# Independent check of every figure on /country/macao/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'MAC'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/macao.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; allc = countries(y, 0); asia = countries(y, 0, {'5500', '906', '920', '5501', '922'})
assert len(allc) == 237 and min(allc, key=lambda k: f(k, y, 'TFR')) == I
assert sorted(allc, key=lambda k: -f(k, y, 'PopDensity'))[:2] == ['MCO', I]
assert f(I, y, 'PopDensity') > 2 * f('SGP', y, 'PopDensity') and f(I, y, 'PopDensity') > 2 * f('HKG', y, 'PopDensity')
assert sorted(asia, key=lambda k: -f(k, y, 'LEx')).index(I) == 4
assert max(R, key=lambda yr: P(I, yr)) == 2031 and all(P(I, yr) < P(I, yr - 1) for yr in range(2032, 2101)) and all(P(I, yr) > P(I, yr - 1) for yr in range(2027, 2032))
assert 2 * P(I, 2100) < P(I, y) and all(D(yr) > B(yr) for yr in range(2030, 2101)) and B(2029) > D(2029)
assert max(R, key=B) == 1950 and 2 * B(y) < B(1950)
assert [yr for yr in range(1951, 1963) if P(I, yr) < P(I, yr - 1)] == list(range(1953, 1961)) and P(I, 1960) < P(I, 1950)
assert all(F(yr, 'TFR') < 1 for yr in range(2018, 2066)) and F(2017, 'TFR') >= 1 and all(F(yr, 'TFR') >= 1 for yr in range(2066, 2101))
assert max(R, key=NM) == 1964 and min(R, key=NM) == 1973 and F(y, 'TFR') < 1 and F(1950, 'TFR') > 5
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'tfr': f"the 2026 rate is {F(y, 'TFR'):.2f} children per woman", 't50': f"In 1950 the figure was {F(1950, 'TFR'):.2f}",
 'b': f"the most births in the whole series, {c(B(1950))}; 2026 brings {c(B(y))}", 'd': f"with {c(f(I, y, 'PopDensity'))} inhabitants packed into every km²",
 'l': f"territory of just {c(land(I))} km²", 'le': f"Its {F(y, 'LEx'):.1f}-year life expectancy ranks fifth in Asia", 'sr': f"{mf(I):.1f} males per hundred females",
 'pk': f"the medium-variant total reaches {th(P(I, 2031))}", 'end': f"the 2100 total of {th(P(I, 2100))}", 'med': f"older than {f(I, 2050, 'MedianAgePop'):.1f}, compared with {f(I, y, 'MedianAgePop'):.1f} now",
 '60': f"leaving {th(P(I, 1960))} where 1950 had {th(P(I, 1950))}", 'in': f"1964 saw {c(NM(1964))} more arrivals", 'out': f"{c(-NM(1973))} more leaving",
 'ld': f"yes: {F(y, 'TFR'):.2f} births per woman, under every other entry among the 237",
}
sys.exit(run('macao', I, exp, ['population (millions)', 'ld'], yrs) > 0)
