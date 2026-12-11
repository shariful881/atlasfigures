# Run after `npm run build`: python3 scripts/verify/bhutan.py
# Independent check of every figure on /country/bhutan/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'BTN'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/bhutan.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); B = lambda yr: K(I, yr, 'Births'); D = lambda yr: K(I, yr, 'Deaths')
th = lambda v: f"{c(round(v / 1e3))} thousand"; sas = countries(y, 0, {'5501'})
assert len(sas) == 9 and min(sas, key=lambda k: f(k, y, 'TFR')) == I
assert all(F(yr, 'TFR') < 2.1 for yr in range(2012, 2101)) and F(2011, 'TFR') >= 2.1 and max(R, key=lambda yr: F(yr, 'TFR')) == 1950
assert sorted(sas, key=lambda k: -mf(k))[:2] == ['MDV', I]
assert min(R, key=NM) == 1992 and [yr for yr in range(1951, y + 1) if P(I, yr) < P(I, yr - 1)] == [1992, 1993, 1994, 1995]
assert min(yr for yr in range(1992, 2101) if P(I, yr) > P(I, 1991)) == 2001 and F(y, 'LEx') > 2 * F(1950, 'LEx')
assert min(yr for yr in range(1950, 2051) if U[yr] > 50) == 2040 and all(U[yr] > 50 for yr in range(2040, 2051))
assert max(R, key=lambda yr: P(I, yr)) == 2052 and all(D(yr) > B(yr) for yr in range(2052, 2101)) and all(B(yr) > D(yr) for yr in range(1950, 2052))
assert max(R, key=B) == 1991 and 2 * B(y) < B(1991)
exp = exp_base(I, y, U) | {'population (millions)': th(P(I, y)),
 'tfr': f"a slide from {F(1950, 'TFR'):.2f} in 1950 to {F(y, 'TFR'):.2f} in 2026", 'b': f"Annual births reached their maximum of {c(B(1991))} in 1991; the 2026 estimate of {c(B(y))}",
 'sr': f"Bhutan counts {mf(I):.1f} men per 100 women", 'sr50': f"It was {mf(I, 1950):.1f} back in 1950",
 'out': f"net loss through migration of {c(-NM(1992))}", 'p91': f"The 1991 count, {th(P(I, 1991))}, was not exceeded until 2001",
 'le': f"{F(y, 'LEx'):.1f} years at birth, more than twice the {F(1950, 'LEx'):.1f} estimated for 1950",
 'med': f"older than {f(I, y, 'MedianAgePop'):.1f}, against {f(I, 1950, 'MedianAgePop'):.1f} then", 'u': f"from {p1(U[1950])} in 1950 to {p1(U[y])} now",
 'pk': f"its high point, {th(P(I, 2052))}", 'end': f"2100 is projected at {th(P(I, 2100))}",
 'ld': f"{mf(I):.1f} males per 100 females",
}
sys.exit(run('bhutan', I, exp, ['population (millions)', 'ld'], yrs) > 0)
