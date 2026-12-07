# Run after `npm run build`: python3 scripts/verify/estonia.py
# Independent check of every figure on /country/estonia/population/ against the original UN files.
import sys, json; sys.path.insert(0, "scripts/verify")
from _un import *
exp_base = lambda I, y, U: {"population (full)": c(P(I, y)), "population (millions)": m(P(I, y)), "rank": ordn(rank(I, y)), "share": p1(P(I, y) / P("WORLD", y) * 100), "growth": p1(f(I, y, "PopGrowthRate")), "change (full)": c(K(I, y, "PopChange")), "density": c(f(I, y, "PopDensity")), "land": c(land(I)) + " km²", "urban": p1(U[y]), "median": f"{f(I, y, 'MedianAgePop'):.1f}", "tfr": f"{f(I, y, 'TFR'):.2f}", "LE": f"{f(I, y, 'LEx'):.1f}"}
R = range(1950, 2101)
I = 'EST'; y = 2026; U = urban(I); F = lambda yr, col: f(I, yr, col); yrs = json.load(open('src/data/countries/estonia.json'))['tableYears']
NM = lambda yr: K(I, yr, 'NetMigrations'); NAT = lambda yr: K(I, yr, 'NatChange')
low = lambda yr: P(I, yr) < P(I, yr - 1)
pk = max(R, key=lambda yr: P(I, yr)); assert pk == 1990
assert all(low(yr) for yr in range(1991, 2015)) and not any(low(yr) for yr in range(2015, 2024)) and all(low(yr) for yr in range(2024, 2101))
assert max(yr for yr in range(1950, 2023) if P(I, yr) > P(I, 2023)) == 2003
eu1m = countries(y, 1e6, EUROPE)
share = lambda k: K(k, 2022, 'NetMigrations') / P(k, 2021)
assert sorted(eu1m, key=share, reverse=True)[:2] == ['CZE', I]
assert max(R, key=NM) == 2022 and min(R, key=NM) == 1992
assert all(NAT(yr) < 0 for yr in range(1991, 2101) if yr != 2010) and NAT(2010) > 0 and NAT(1990) > 0
assert min(countries(1950, 0, EUROPE), key=lambda k: mf(k, 1950)) == I and mf(I, 2100) > mf(I, y) > mf(I, 1950)
exp = exp_base(I, y, U) | {
 'pk': f"In 1990, with {m(P(I, 1990))}",
 'out92': f"in 1992, when {c(-NM(1992))} more people left than arrived",
 'p23': f"to {m(P(I, 2023))} in 2023, the biggest total since 2003",
 'in22': f"On balance {c(NM(2022))}, the largest net inflow",
 'share': f"Measured against the mid-2021 population of {m(P(I, 2021))} that is {p1(share(I) * 100)}",
 'n10': f"in 2010 births outran deaths by {c(NAT(2010))}",
 'bd': f"the shortfall is {c(-NAT(y))}, from {c(K(I, y, 'Births'))} newborns set against {c(K(I, y, 'Deaths'))} deaths",
 'fut': f"{m(P(I, 2050))} in 2050 and {round(P(I, 2100) / 1e3)} thousand by 2100",
 'sr': f"The 1950 ratio stood at {mf(I, 1950):.1f} to 100, the most lopsided in Europe that year; by 2026 it is {mf(I, y):.1f}, and the projection carries it to {mf(I, 2100):.1f} by 2100",
 'faqpk': f"{m(P(I, 1990))}, reached at mid-1990",
 'faq22': f"Net arrivals came to {c(NM(2022))}, or {p1(share(I) * 100)} of the 2021 population",
 'peak-gap': f"This year's total is {c(P(I, 1990) - P(I, y))} people below that",
}
sys.exit(run('estonia', I, exp, ['population (millions)', 'faqpk', 'faq22'], yrs) > 0)
