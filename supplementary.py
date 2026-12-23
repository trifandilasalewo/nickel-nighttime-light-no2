import itertools, json
import numpy as np, pandas as pd
from scipy.stats import norm
from shapely.geometry import shape
from shapely.validation import make_valid
import bed_analysis as A

KAT = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M_N", "O", "P", "Q", "R_S_T_U"]


def boundaries():
    f = json.load(open(A.DATA / "batas_administrasi_5provinsi.geojson"))["features"]
    return {A.key(q["properties"]["kabupaten_kota_standar"]): make_valid(shape(q["geometry"])) for q in f}


def structure():
    s = pd.read_csv(A.DATA / "PDRB_17_Lapangan_Usaha_ADHB_2015_2025.csv")
    s["key"], s["year"] = s.kabupaten_kota_standar.map(A.key), s.tahun
    s = s.sort_values(["key", "year"]).reset_index(drop=True)
    p = s[KAT].div(s[KAT].sum(axis=1, min_count=17), axis=0)
    s["hhi"] = 100 * (p ** 2).sum(axis=1, min_count=17)
    s["share_bc"] = 100 * (p.B + p.C)
    s["sci"] = 50 * (p - p.groupby(s.key).shift()).abs().sum(axis=1, min_count=17)
    return s[["key", "year", "hhi", "share_bc", "sci"]]


def light_by_distance(m, g):
    st = pd.read_csv(A.DATA / "nickel_sites.csv"); st["key"] = st.host.map(A.key)
    r = pd.read_csv(A.SAT / "light_rings_sites.csv")
    r = r[r.spec == "c5_r20"].pivot(index=["fid", "year"], columns="zone", values="sol").reset_index()
    sol = m.pivot(index="key", columns="year", values="ntl_sum_masked"); non = m[m.industrial == 0].key.unique(); rows = []
    for _, s in st[st.start_year.between(2016, 2024)].iterrows():
        q = r[r.fid == s.fid].set_index("year"); nb = [k for k in g if k != s.key and g[k].intersects(g[s.key])]
        for z, v in {"core": np.log1p(q.core), "ring": np.log1p(q.ring), "rest": np.log(q.rest_of_host),
                     "neighbours": np.log(sol.loc[nb].sum()), "non": np.log(sol.loc[non]).mean()}.items():
            rows += [(z, y - s.start_year, v[y] - v[s.start_year - 1]) for y in v.index]
    d = pd.DataFrame(rows, columns=["zone", "event_time", "change"]).groupby(["zone", "event_time"]).change.agg(["mean", "count"]).reset_index()
    r["share_20km"] = 100 * (r.core + r.ring) / (r.core + r.ring + r.rest_of_host)
    return d[d.event_time.between(-4, 5)], r.merge(st[["fid", "host", "start_year"]], on="fid")


def leave_one_out(m, B=A.B_WCR):
    x = ["L_industrial", "L", "L2"]; rows = []
    def add(kind, name, M):
        M = M.reset_index(drop=True); q = A.ols(M, "lY", x, A.fe(M), B=B).iloc[0]; rows.append((kind, name, q.coef, q.se, q.p_wcr))
    add("main", "Main Model", m)
    for k, d in m[m.industrial == 1].groupby("key"): add("regency", d.kabupaten_kota_standar.iloc[0], m[m.key != k])
    for p in sorted(m.provinsi.unique()): add("province", p, m[m.provinsi != p])
    return pd.DataFrame(rows, columns=["kind", "dropped", "coef", "se", "p_wcr"])


def specification_curve(m):
    rows = []
    for y, narrow, quad, urban, yfe, drop, tw in itertools.product(["lY", "lY_const"], [0, 1], [1, 0], [1, 0], [1, 0], [0, 1], [0, 1]):
        M = m.copy(); ind = M.industrial.where(~(M.key.isin(["jeneponto", "sidenrengrappang", "poso"]) & bool(narrow)), 0); M["LI"] = M.L * ind
        if drop: M = M[~M.year.isin([2020, 2021])]
        M = M.reset_index(drop=True)
        Z = [A.dummies(M.key), M[A.CONTROLS + ["L"] + (["L2"] if quad else [])].values, A.dummies(M.year) if yfe else np.ones((len(M), 1))]
        r = A.annihilator(np.hstack(Z)); X, Y = r(M.LI.values.astype(float)), r(M[y].values); D = X @ X; b = X @ Y / D; s = X * (Y - X * b)
        v = lambda c: (np.bincount(pd.factorize(c)[0], s) ** 2).sum(); V = v(M.key) + ((v(M.year) - (s ** 2).sum()) if tw else 0)
        se = np.sqrt(V) / D; rows.append((y == "lY", narrow, quad, urban, yfe, drop, tw, b, se, 2 * norm.sf(abs(b / se))))
    return pd.DataFrame(rows, columns=["current_prices", "narrow", "squared", "urban", "year_effects", "no_2020_2021", "two_way", "coef", "se", "p"])


def event_study(m, s, y, control="nevertreated", last=2025):
    import contextlib, io
    from csdid.att_gt import ATTgt
    st = pd.read_csv(A.DATA / "industrial_units.csv"); st["g"] = st.start.astype(str).str.extract(r"(\d{4})")[0].astype(int)
    d = m.merge(s, on=["key", "year"], how="left").merge(st[["key", "g"]], on="key", how="left"); d["g"] = d.g.fillna(0).astype(int)
    d = d[((d.g == 0) | (d.g > 2015)) & (d.year <= last)].copy(); d["id"] = pd.factorize(d.key)[0] + 1; d["lNTL"] = d.L
    with contextlib.redirect_stdout(io.StringIO()):
        np.random.seed(2026)
        e = ATTgt(yname=y, tname="year", idname="id", gname="g", data=d, control_group=control, clustervar="id", biters=9999, cband=True).fit(est_method="reg", base_period="universal")
        np.random.seed(2026); q = e.aggte(typec="dynamic", min_e=-5, max_e=5, cband=True, biters=9999).atte
    o = pd.DataFrame({"event_time": np.asarray(q["egt"]).astype(int), "att": np.ravel(q["att_egt"]), "se": np.ravel(q["se_egt"])})
    c = float(np.ravel(q["crit_val_egt"])[0]); return o.assign(lo=o.att - c * o.se, hi=o.att + c * o.se, outcome=y, control=control)
