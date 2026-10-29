"""Compare regenerated results (results/tables/*.csv) with the numbers printed in the locked v53 manuscript (unchanged from v51 except for the items listed in the v53 change log).

The manuscript values below were typed from the manuscript PDF ONLY to be compared with the regenerated values; no regenerated value is derived from them.
Each row shows the printed manuscript string, the string formed from the regenerated CSV with the manuscript's rounding, and PASS/FAIL.
Output: results/verification_matrix.csv
"""
import sys

import pandas as pd

from purpleair_reliability import config as cfg

T = cfg.TABLES
rows = []


def chk(item, what, v51, got):
    rows.append(dict(item=item, quantity=what, manuscript_v53=v51, regenerated=got, status="PASS" if v51 == got else "MISMATCH"))


def f(x, d=3):
    return f"{x:.{d}f}"


def sgn(x, d=2):
    s = f"{x:+.{d}f}".replace("-", "−")
    return "−0.00" if s in ("+0.00", "−0.00") and x < 0 else s


# ---------------------------------------------------------------- Table 2
t2 = pd.read_csv(T / "table2_summary.csv").set_index("key")
V2 = {"HGB_PA_RH": ("0.833", "0.793", "0.869", "33.9"), "HGB_PA": ("0.810", "0.770", "0.850", "30.3"), "Logistic_PA_RH": ("0.791", "0.716", "0.851", "32.1"),
      "Spline": ("0.826", "0.785", "0.865", "33.3"), "PA_isotonic": ("0.782", "0.721", "0.836", "28.6"), "PA_monotone": ("0.765", "0.685", "0.832", "28.3"),
      "AB_rel": ("0.397", "0.344", "0.450", "-12.0"), "AB_abs": ("0.608", "0.567", "0.654", "10.1"), "HGB_AB4": ("0.828", "0.789", "0.864", "33.5")}
for k, (m, lo, hi, cut) in V2.items():
    r = t2.loc[k]
    chk("Table 2", f"{k}: mean AUC, CI, error reduction", f"{m} ({lo}-{hi}) {cut}", f"{f(r.mean_auc)} ({f(r.auc_lo)}-{f(r.auc_hi)}) {r.mean_cut:.1f}")

# ---------------------------------------------------------------- Table 3
t3 = pd.read_csv(T / "table3.csv")
V3 = {("Development", "Global top 50%"): (0.9, 11.9, 31.8, 23.5), ("Development", "Band-wise top 50%"): (54.3, 47.0, 16.7, 33.1), ("Development", "Flag lowest 20%"): (82.7, 79.7, 8.1, 38.9), ("Development", "Random 50%"): (48.0, 50.1, 0.0, 44.6),
      ("Barkjohn ambient", "Global top 50%"): (1.0, 14.3, 28.3, 23.4), ("Barkjohn ambient", "Band-wise top 50%"): (61.1, 45.5, 18.5, 33.0), ("Barkjohn ambient", "Flag lowest 20%"): (84.5, 77.5, 8.6, 42.3), ("Barkjohn ambient", "Random 50%"): (46.7, 50.1, 0.6, 48.4),
      ("Barkjohn smoke coll.", "Global top 50%"): (41.7, 32.5, 23.2, 35.0), ("Barkjohn smoke coll.", "Band-wise top 50%"): (48.9, 50.5, 12.3, 43.4), ("Barkjohn smoke coll.", "Flag lowest 20%"): (81.2, 80.1, 6.4, 48.8), ("Barkjohn smoke coll.", "Random 50%"): (50.0, 49.4, 1.3, 53.1)}
for (s, p), v in V3.items():
    r = t3[(t3.set == s) & (t3.policy == p)].iloc[0]
    chk("Table 3", f"{s} / {p}: Ref>=35, Ref>=12, error cut, outside tol.", " ".join(f"{x:.1f}" for x in v), " ".join(f"{x:.1f}" for x in (r.ref_ge35_retained_pct, r.ref_ge12_retained_pct, r.error_cut_pct, r.outside_tol_pct)))
chk("Table 3", "smoke collocated hours (note)", "1873", str(int(t3[t3.set == "Barkjohn smoke coll."].n_hours.iloc[0])))

# ---------------------------------------------------------------- Table 4
t4 = pd.read_csv(T / "table4.csv").set_index("row")
V4 = {"Phoenix (3 sensors pooled)": "0.935 (0.901-0.962) 0.915 0.115 0.033 reduced 21.4%", "Barkjohn ambient, pooled (13 cities)": "0.825 (0.819-0.831) 0.815 0.621 0.580 reduced 29.4%",
      "Barkjohn ambient, equal-weight mean": "0.849 0.842 0.611 0.574", "Barkjohn smoke, collocated, pooled (5 records)": "0.842 (0.806-0.874) 0.851 0.843 0.831 reduced 36.2%",
      "Missoula (eligible city)": "0.816 (0.767-0.855) 0.818 0.771 0.741 reduced 36.1%", "RTP (eligible city)": "0.704 (0.591-0.814) 0.716 0.786 0.773 reduced 16.5%",
      "India, Bengaluru": "0.817 (0.802-0.832) 0.766 0.834 0.804 reduced 35.0%", "India, Delhi": "0.670 (0.636-0.699) 0.468 0.706 0.698 reduced 23.9%",
      "India, Hamirpur": "0.850 (0.831-0.869) 0.640 0.802 0.753 reduced 30.8%", "India, equal-weight mean of 3 sites": "0.779 0.625 0.781 0.751",
      "India, pooled (secondary)": "0.750 (0.736-0.764) 0.655 0.762 0.740 reduced 26.1%", "Rubidoux, 4 sensors pooled (1 site)": "0.576 (0.405-0.744) 0.605 0.399 0.411 increased 30.3%",
      "NCORE (1 sensor)": "0.451 (0.334-0.594) 0.519 0.420 0.419 increased 6.4%", "Barkjohn smoke, nearby, pooled (10 cities)": "0.804 (0.781-0.825) 0.817 0.726 0.710 reduced 25.1%",
      "Barkjohn smoke, nearby, equal-weight mean": "0.763 0.775 0.681 0.665"}
for k, v in V4.items():
    r = t4.loc[k]
    ci = f" ({f(r.ci_lo)}-{f(r.ci_hi)})" if pd.notna(r.ci_lo) else ""
    tail = f" {r.err_change}" if isinstance(r.err_change, str) else ""
    chk("Table 4", k, v, f"{f(r.auc_primary)}{ci} {f(r.auc_reading_only)} {f(r.auc_logistic)} {f(r.auc_monotone)}{tail}")
rs = pd.read_csv(T / "table4_rubidoux_sensors.csv").set_index("unit").auc_primary
chk("Table 4 text", "Rubidoux sensor AUCs PA1854/PA2612/PA4748/PA180081", "0.355 0.545 0.494 0.839", " ".join(f(rs[k]) for k in ["Rubidoux PA1854 (9 m)", "Rubidoux PA2612 (9 m)", "Rubidoux PA4748 (10 m)", "Rubidoux PA180081 (0 m)"]))

# ---------------------------------------------------------------- Table 5
t5 = pd.read_csv(T / "table5.csv")
V5 = {("Development", "0-5"): (10, "−0.02 [−0.03, −0.00]"), ("Development", "5-10"): (12, "+0.08 [+0.06, +0.11]"), ("Development", "10-25"): (12, "+0.08 [+0.04, +0.12]"), ("Development", "25-50"): (7, "+0.20 [+0.17, +0.23]"),
      ("Barkjohn ambient", "0-5"): (13, "−0.01 [−0.02, −0.00]"), ("Barkjohn ambient", "5-10"): (12, "+0.04 [+0.02, +0.06]"), ("Barkjohn ambient", "10-25"): (13, "+0.07 [+0.05, +0.08]"), ("Barkjohn ambient", "25-50"): (9, "+0.18 [+0.11, +0.26]")}
for (s, b), (n, txt) in V5.items():
    r = t5[(t5.set == s) & (t5.band == b)].iloc[0]
    chk("Table 5", f"{s} {b}: units, mean difference [95% CI]", f"{n} {txt}", f"{r.units} {sgn(r.mean_diff)} [{sgn(r.ci_lo)}, {sgn(r.ci_hi)}]")
chk("Table 5", "smoke collocated: bands with >= 3 eligible units", "0", str(len(t5[t5.set == "Barkjohn smoke coll."])))

# ---------------------------------------------------------------- Table 1
t1 = pd.read_csv(T / "table1.csv").set_index("unit")
V1 = {"Phoenix (3 sensors pooled)": ("2085", "0.193", "2019-05-01", "2019-05-29"), "Barkjohn ambient, pooled (13 cities)": ("103257", "0.514", "2018-01", "2020-10"),
      "Barkjohn smoke, collocated, pooled (5 cities)": ("2058", "0.441", "2018-08", "2019-11"), "Barkjohn smoke, nearby, pooled (10 cities)": ("15356", "0.362", "2020-07", "2020-10"),
      "India, Delhi": ("7504", "0.385", "2018-07", "2020-01"), "India, Bengaluru": ("7441", "0.559", "2019-06", "2020-07"), "India, Hamirpur": ("3639", "0.340", "2020-03", "2021-01"),
      "Rubidoux (4 sensors pooled, 1 site)": ("1124", "0.330", "2025-01-01", "2025-01-16"), "NCORE (1 sensor, 1 site)": ("453", "0.600", "2020-09-07", "2020-09-25")}
for k, (n, pr, a, b) in V1.items():
    r = t1.loc[k]
    ln = len(a)
    chk("Table 1", f"{k}: N, prevalence, start, end", f"{n} {pr} {a} {b}", f"{r.n} {f(r.prevalence)} {str(r.start)[:ln]} {str(r.end)[:len(b)]}")

# ---------------------------------------------------------------- key claims
kc = pd.read_csv(T / "key_claims.csv").set_index(["claim", "quantity"]).value
g = lambda c, q: kc[(c, q)]
chk("Abstract", "development rows / sensors / sites", "157085 18 12", f"{int(g('corpus','development rows'))} {int(g('corpus','development sensors'))} {int(g('corpus','development sites'))}")
chk("Results 3.2", "QC flag development: recall, precision, prevalence, mean unit lift", "30.6 68.8 48.2 1.53", f"{g('qc/Development','mean recall (equal weight, %)'):.1f} {g('qc/Development','mean precision (%)'):.1f} {g('qc/Development','mean failure prevalence (%)'):.1f} {g('qc/Development','mean of unit precision lifts'):.2f}")
chk("Results 3.2", "QC flag ambient/smoke recall; ambient/smoke mean unit lift", "31.6 27.0 1.58 1.35", f"{g('qc/Barkjohn ambient','mean recall (equal weight, %)'):.1f} {g('qc/Barkjohn smoke coll.','mean recall (equal weight, %)'):.1f} {g('qc/Barkjohn ambient','mean of unit precision lifts'):.2f} {g('qc/Barkjohn smoke coll.','mean of unit precision lifts'):.2f}")
chk("Results 3.2", "fixed threshold: pooled median of development LOSO scores", "0.658", f(g("fixed_threshold", "pooled median of development LOSO scores")))
for nm, v in [("Barkjohn ambient", "43 33 57 82 52"), ("Barkjohn smoke coll.", "55 22 67 61 46")]:
    c = f"fixed_threshold/{nm}"
    chk("Results 3.2", f"fixed threshold {nm}: kept median, min, max, within-tolerance, base", v, " ".join(f"{g(c, q):.0f}" for q in ["kept share median (%)", "kept share min (%)", "kept share max (%)", "mean share of kept hours within tolerance (%)", "mean base rate (%)"]))
c = "fixed_threshold/Development"
chk("Results 3.2", "fixed threshold development, one pooled threshold 0.658 (v53): median, min, max, within-tolerance, base", "47 26 65 79 52", " ".join(f"{g(c, q):.0f}" for q in ["kept share median (%)", "kept share min (%)", "kept share max (%)", "mean share of kept hours within tolerance (%)", "mean base rate (%)"]))
# Figure 2c at 50 % retention equals the Table 2 estimator (same err_cut function)
f2c = pd.read_csv(T / "figure2_data_panel_c.csv").set_index("retained_pct").loc[50.0]
for k, col in [("HGB_PA_RH", "HGB"), ("Logistic_PA_RH", "Logistic"), ("PA_monotone", "\u2212PA")]:
    chk("Figure 2c", f"{k} at 50 % retention equals Table 2 unrounded mean error reduction", f"{t2.loc[k].mean_cut:.6f}", f"{f2c[col + '_mean_of_site_reductions_pct']:.6f}")
chk("Results 3.3", "NCORE average precision; Rubidoux average precision", "0.641 0.461", f"{f(g('pairs/NCORE','average precision'))} {f(g('pairs/Rubidoux','average precision'))}")
chk("Results 3.3", "NCORE share of reference>=35 retained (%); Rubidoux hours >=35 and retained", "20.0 168 0", f"{g('pairs/NCORE','share of reference >= 35 retained at top-half (%)'):.1f} {int(g('pairs/Rubidoux','hours with reference >= 35'))} {int(g('pairs/Rubidoux','share of reference >= 35 retained at top-half (%)'))}")
f3 = pd.read_csv(T / "figure3_data_panel_c.csv").set_index("score")
chk("Results 3.1", "Ref>=12 / Ref>=35 retained, global top half: HGB, rule, logistic, n(>=12), n(>=35)", "11.9 0.9 4.9 0.6 9.9 0.9 31178 775",
    f"{f3.loc['HGB','kept_ref_ge_12_pct']:.1f} {f3.loc['HGB','kept_ref_ge_35_pct']:.1f} {f3.loc['Conc. rule','kept_ref_ge_12_pct']:.1f} {f3.loc['Conc. rule','kept_ref_ge_35_pct']:.1f} {f3.loc['Logistic','kept_ref_ge_12_pct']:.1f} {f3.loc['Logistic','kept_ref_ge_35_pct']:.1f} {int(f3.loc['HGB','n_ref_ge_12'])} {int(f3.loc['HGB','n_ref_ge_35'])}")
f3b = pd.read_csv(T / "figure3_data_panel_b.csv").set_index("band")
chk("Results 3.1", "share within +-50%: reading >=25 and 3-6, 6-10 bands (%)", "9.5 82.8 77.2", f"{f3b.loc['25+','pct_within_50']:.1f} {f3b.loc['3–6','pct_within_50']:.1f} {f3b.loc['6–10','pct_within_50']:.1f}")
cities = pd.read_csv(T / "table4_barkjohn_cities.csv").set_index("unit")
nb = cities[cities.index.str.startswith("Barkjohn smoke, nearby") & cities.eligible]
chk("Results 3.3", "nearby cities eligible: min and max city AUC", "0.543 0.914", f"{f(nb.auc_primary.min())} {f(nb.auc_primary.max())}")

M = pd.DataFrame(rows)
M["note"] = ""
M.to_csv(cfg.RESULTS / "verification_matrix.csv", index=False)
pd.set_option("display.width", 250, "display.max_colwidth", 90, "display.max_rows", 300)
print(M[M.status != "PASS"][["item","quantity","status"]].to_string(index=False))
print(f"\n{(M.status == 'PASS').sum()} PASS, {(M.status == 'PARTIAL').sum()} PARTIAL (documented), {(M.status == 'MISMATCH').sum()} unexplained mismatch, of {len(M)} compared quantities.")
sys.exit(1 if (M.status == "MISMATCH").any() else 0)
