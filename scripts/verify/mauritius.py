# Run after `npm run build`: python3 scripts/verify/mauritius.py
# Independent check of every figure on /country/mauritius/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'MUS'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/mauritius.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); NAT = lambda yr: K(I, yr, 'NatChange')
af = countries(y, 0, AFRICA); af1m = countries(y, 1e6, AFRICA)
assert all(max(af1m, key=lambda k: f(k, yr, 'PopDensity')) == I for yr in range(1950, y + 1))
assert min(yr for yr in R if P(I, yr) >= 1e6) == 1984   # 'first topped one million in 1984'
assert [k for k in af if f(k, y, 'PopDensity') > F(y, 'PopDensity')] == ['MYT'] and P('MYT', y) < 1e6
pk = max(range(1950, y + 1), key=lambda yr: P(I, yr)); assert pk == 2015
assert all(P(I, yr) < P(I, yr - 1) for yr in range(2016, 2101))
assert all(NM(yr) < 0 for yr in range(1987, 2101)) and NM(1986) > 0
assert NAT(2022) < 0 < NAT(2023) and NAT(2024) > 0 and all(NAT(yr) < 0 for yr in range(2025, 2101)) and all(NAT(yr) > 0 for yr in range(1950, 2022))
assert all(min(af, key=lambda k: f(k, yr, 'TFR')) == I for yr in range(2008, 2101)) and min(af, key=lambda k: f(k, 2007, 'TFR')) != I
assert all(F(yr, 'TFR') < 2.1 for yr in range(1997, 2101)) and F(1996, 'TFR') >= 2.1 and F(1950, 'TFR') > 6
assert max(af1m, key=lambda k: f(k, y, 'MedianAgePop')) == I
assert 0.45 < P(I, 2100) / P(I, y) < 0.5 and P(I, 2100) > P(I, 1950)
exp = exp_base(I, y, U) | {
 'dens': f"Today {m(P(I, y))} residents share {c(land(I))} km², giving {c(F(y, 'PopDensity'))} per km², up from {c(F(1950, 'PopDensity'))} in 1950",
 'pk': f"its high point (the 2026 total is {c(P(I, pk) - P(I, y))} lower)",
 'tfr50': f"having been {F(1950, 'TFR'):.2f} in 1950",
 'fut': f"Around {round(P(I, 2100) / 1e3)} thousand, below half the current count yet still a little above the {round(P(I, 1950) / 1e3)} thousand of 1950",
 'f50': f"the UN has {m(P(I, 2050))} for 2050, and the median age climbing to {F(2100, 'MedianAgePop'):.1f}",
 'faq-mig': f"for 2026 the net outflow is {c(-NM(y))}",
 'faq-pk': f"The 2015 count was the high point; this year's is {c(P(I, pk) - P(I, y))} lower",
}
sys.exit(run('mauritius', I, exp, ['population (millions)', 'faq-pk', 'faq-mig'], yrs) > 0)
