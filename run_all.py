"""Reproduce every new table and figure of version 2.0. Run: python run_all.py"""
import time
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
import bed_analysis as A
import figures as G, supplementary as S
T, F = A.ROOT / "outputs" / "tables", A.ROOT / "outputs" / "figures"
T.mkdir(parents=True, exist_ok=True); F.mkdir(parents=True, exist_ok=True)
t0 = time.time(); say = lambda s: print(f"[{time.time() - t0:5.0f} s] {s}", flush=True)
def save(d, n): d.to_csv(T / f"{n}.csv", index=False); return d

R = A.Raster(); light = R.by_class(); m = A.build_panel(light)
save(light, "light_by_class")
names = {"kabupaten_kota_standar": "regency_city", "provinsi": "province", "year": "year", "industrial": "industrial", "nickel": "nickel_host", "other": "other_industrial",
         "pdrb_adhb_miliar": "grdp_current_bn_idr", "pdrb_adhk_miliar": "grdp_constant2010_bn_idr", "lBC": "ln_grdp_bc", "lNBC": "ln_grdp_other", "ntl_sum_masked": "sol",
         "kepadatan_penduduk_per_km2": "population_density_km2", "crop": "cropland_fraction", "precip_annual_mm": "precipitation_mm", "tmin": "tmin_c", "tmax": "tmax_c"}
panel = m.rename(columns=names)[["key"] + list(names.values()) + [c for c in m if c.startswith("sol_")]]
save(panel, "analysis_panel"); say("light by class and panel")
co, el = A.table_3(m); save(co, "table_3_coefficients"); save(el, "table_3_elasticities"); say("Table 3")
t4 = save(A.table_4(m), "table_4_and_S18"); cn = save(A.conley(m), "table_4_conley"); say("Table 4")
sh, t5 = A.table_5(m); save(sh.reset_index(), "table_5_shares"); save(t5, "table_5_coefficients"); s16 = save(A.table_s16(m, R), "table_S16"); say("Tables 5 and S16")
t6, te, er = A.table_6(m); save(t6, "table_6"); save(te, "table_6_tests"); er["lY"].reset_index().to_csv(T / "table_6_errors_by_regency.csv", index=False); say("Table 6")
s17 = save(A.table_s17(), "table_S17"); rn = save(A.regency_no2(m), "regency_no2"); say("Table S17")
s19, fw, dr = A.table_s19(m); save(s19, "table_S19"); save(fw, "table_S19_familywise"); say("Table S19")
s20 = save(A.table_s20(m), "table_S20"); say("Table S20")
s21, ag, ls = A.table_s21(); save(s21, "table_S21"); save(ag, "table_S21_agreement"); say("Table S21")
g, st = S.boundaries(), S.structure(); dz, sh20 = S.light_by_distance(m, g); lo = S.leave_one_out(m); sc = S.specification_curve(m)
for d, n in ((dz, "figure_5a"), (sh20, "figure_5b"), (lo, "figure_S2"), (sc, "figure_S3"), (st, "figure_S7_structure")): save(d, n)
ev = {(y, c): S.event_study(m, st, y, c, last) for y, c, last in (("lY", "nevertreated", 2025), ("lY", "notyettreated", 2025), ("lNTL", "nevertreated", 2025), ("lNTL", "notyettreated", 2025), ("hhi", "nevertreated", 2024), ("share_bc", "nevertreated", 2024))}
save(pd.concat(ev.values()), "figures_S5_S6_event_study"); say("supplementary analysis")
e = lambda y, c="nevertreated": ev[y, c]
G.figure_1(m, g, F / "Figure_1.png"); G.figure_2(F / "Figure_2.png"); G.figure_3(el, F / "Figure_3.png"); G.figure_4(R, F / "Figure_4.png"); G.figure_5(dz, sh20, F / "Figure_5.png"); G.figure_6(s17, F / "Figure_6.png")
G.figure_s1(m, F / "Figure_S1.png"); G.figure_s2(lo, F / "Figure_S2.png"); G.figure_s3(sc, F / "Figure_S3.png"); G.figure_s4(st, m, g, F / "Figure_S4.png")
G.event_plot([(e("hhi"), None, "(a) Herfindahl Index × 100"), (e("share_bc"), None, "(b) Share Of Mining And Manufacturing (%)")], F / "Figure_S5.png")
G.event_plot([(e("lY"), e("lY", "notyettreated"), "(a) Log GRDP, Current Prices"), (e("lNTL"), e("lNTL", "notyettreated"), "(b) Log Sum Of Lights")], F / "Figure_S6.png")
G.figure_s7(m, st, F / "Figure_S7.png"); G.figure_s8(s19, dr, s20, F / "Figure_S8.png"); say("figures")

# ---- compare the main results with the values in the paper
g = lambda d, **k: d.loc[np.logical_and.reduce([d[a] == b for a, b in k.items()])].iloc[0]
C = [("Table 3: slope, nickel x light, GRDP", g(co, outcome="lY", term="L_nickel").coef, .326), ("Table 3: slope, nickel x light, B+C", g(co, outcome="lBC", term="L_nickel").coef, .760),
     ("Table 3: elasticity, nickel hosts", g(el, outcome="lY", quantity="nickel").elasticity, .404), ("Table 3: elasticity, other industrial", g(el, outcome="lY", quantity="other").elasticity, .075),
     ("Table 3: elasticity, non-industrial", g(el, outcome="lY", quantity="non").elasticity, .040), ("Table 4: regency trends", g(t4, check="Linear trend for each regency", term="L_nickel").coef, -.137),
     ("Table 4: nickel x year effects, WCR p", g(t4, check="Separate year effects for nickel hosts", term="L_nickel").p_wcr, .018), ("Table 5: estate share 2025, %", sh.loc[2025, "sol_estate"], 13.9),
     ("Table 5: estate light, B+C", g(t5, outcome="lBC", term="l_estate").coef, .129), ("Table 5: estate light, WCR p", g(t5, outcome="lBC", term="l_estate").p_wcr, .072),
     ("Table 6: RMSE, separate slopes", g(t6, outcome="lY", model="Nickel dummy x total light").rmse, .257), ("Table 6: RMSE, dummy + light", g(t6, outcome="lY", model="Nickel dummy + total light").rmse, .338),
     ("Table 6: p, separate slopes vs dummy", g(te, outcome="lY", reference="Nickel dummy").wilcoxon_p, .187), ("Table S16: estate without residential pixels", g(s16, check="Estate without mainly residential pixels", term="l_estate").coef, .148),
     ("Table S17: NO2 excess, IMIP 2025", g(s17, fid="NE1", year=2025)["mean"], 80.2), ("Table S19: p, nickel, GRDP", g(s19, outcome="lY", type="Nickel").p_difference, .010),
     ("Table S20: nickel, 10 years, GRDP", g(s20, outcome="lY", years=10, model="with group growth", term="d_nickel").coef, .537), ("Table S20: nickel, 1 year, GRDP", g(s20, outcome="lY", years=1, model="with group growth", term="d_nickel").coef, .072),
     ("Table S21: overall accuracy, AI labels", s21.overall.iloc[0], .865), ("Table S21: kappa, first labels", ag.kappa.iloc[0], .66), ("Regency NO2, B+C", g(rn, outcome="lBC").coef, .121),
     ("Figure 5: rest of host, year +3", g(dz, zone="rest", event_time=3)["mean"], .76), ("Figure 5: core light, year +3", g(dz, zone="core", event_time=3)["mean"], 1.78), ("Figure S2: smallest estimate", lo.coef[lo.kind == "regency"].min(), .0743), ("Figure S3: significant models of 128", (sc.p < .05).sum(), 64),
     ("Figure S5: B+C share, year +3", g(e("share_bc"), event_time=3).att, 15.6369), ("Figure S6: log GRDP, year +3", g(e("lY"), event_time=3).att, .2811)]
c = pd.DataFrame(C, columns=["result", "computed", "paper"]); c["match"] = [abs(a - b) <= max(.006 if " p" in r else .0006, abs(b) * .001 + (.006 if b in (.66, 1.78) else 0) + (.06 if abs(b) > 5 else 0)) for r, a, b in C]
save(c.round(4), "check_against_paper"); print(c.round(4).to_string(index=False)); say(f"{c.match.sum()} of {len(c)} results match")
