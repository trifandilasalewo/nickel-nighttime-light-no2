"""Analysis functions for the three-group light-output study (version 2.0).

Each function reads files from data/ and returns a table. run_all.py calls every
function, writes the tables and figures to outputs/ and checks the main results.
"""
import json, re, warnings
from pathlib import Path
import numpy as np, pandas as pd, rasterio
from affine import Affine
from rasterio.features import rasterize
from scipy.ndimage import maximum_filter, uniform_filter
from scipy.stats import t as tdist, wilcoxon
from shapely.geometry import shape
warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent
DATA, SAT = ROOT / "data", ROOT / "data" / "satellite"
CONTROLS = ["ln_density", "crop", "ln_precip", "tmin", "tmax"]
CLASSES = ["l_estate", "l_settlement", "l_remote"]
OUT = {"lY": "Total GRDP", "lBC": "Sectors B+C", "lNBC": "Other sectors"}
B_WCR, B_PERM = 9999, 10000


def key(s):
    """Harmonize a regency name: lower case letters only, 'Kota' kept as a prefix."""
    return re.sub(r"[^a-z]", "", s.lower().replace("kota ", "kota"))


def dummies(s):
    return pd.get_dummies(s).values.astype(float)


def annihilator(A):
    """Return a function that removes the column space of A."""
    U, s, _ = np.linalg.svd(A, full_matrices=False)
    Q = U[:, s > 1e-9 * s[0]]
    return lambda X: X - Q @ (Q.T @ X)


# ---------------------------------------------------------------- light by pixel class
class Raster:
    """VIIRS stack, building layers, regency weights and estate share per pixel."""
    def __init__(self):
        with rasterio.open(SAT / "viirs_vnl_v2_2015_2025.tif") as r:
            self.v, self.T = r.read().astype(float), r.transform
        with rasterio.open(SAT / "built_2020.tif") as r:
            self.built, self.nonres, self.ob = r.read()
        with rasterio.open(SAT / "regency_id.tif") as r:
            rid, R = r.read(1), r.transform
        self.H, self.W = self.v.shape[1:]
        T, H, W = self.T, self.H, self.W
        ci = np.floor((R.c + (np.arange(rid.shape[1]) + .5) * R.a - T.c) / T.a + 1e-9).astype(int)
        ri = np.floor((R.f + (np.arange(rid.shape[0]) + .5) * R.e - T.f) / T.e + 1e-9).astype(int)
        rr, cc = np.nonzero(rid > 0)
        ok = (ri[rr] >= 0) & (ri[rr] < H) & (ci[cc] >= 0) & (ci[cc] < W)
        rr, cc = rr[ok], cc[ok]
        self.codes, inv = np.unique(rid[rr, cc], return_inverse=True)
        k, n = np.unique(inv.astype(np.int64) * H * W + ri[rr] * W + ci[cc], return_counts=True)
        self.reg, self.pix, self.w = k // (H * W), k % (H * W), n / 16   # 16 subcells per pixel
        self.sites = pd.read_csv(DATA / "nickel_sites.csv").set_index("fid")
        self.patches = json.load(open(SAT / "estate_patches.geojson"))["features"]
        self.share = self._estate_share()

    def _estate_share(self, min_km2=.1):
        F, T = np.zeros((self.H, self.W)), self.T
        for s, q in self.sites.iterrows():
            c, r = int((q.estate_lon - T.c) / T.a), int((q.estate_lat - T.f) / T.e)
            shp = [(shape(f["geometry"]), 1) for f in self.patches
                   if f["properties"]["fid"] == s and f["properties"]["area_km2"] >= min_km2]
            sub = Affine(T.a / 20, 0, T.c + (c - 20) * T.a, 0, T.e / 20, T.f + (r - 20) * T.e)
            fine = rasterize(shp, (800, 800), transform=sub).reshape(40, 20, 40, 20).mean((1, 3))
            F[r - 20:r + 20, c - 20:c + 20] = np.maximum(F[r - 20:r + 20, c - 20:c + 20], fine)
        return F

    def circle(self, km):
        M, T = np.zeros((self.H, self.W), bool), self.T
        yy, xx = np.indices((self.H, self.W), sparse=True)
        for _, q in self.sites.iterrows():
            M |= np.hypot((T.c + (xx + .5) * T.a - q.estate_lon) * 111.3,
                          (T.f + (yy + .5) * T.e - q.estate_lat) * 110.6) <= km
        return M

    def zonal(self, a):
        return np.bincount(self.reg, self.w * a.ravel()[self.pix], len(self.codes))

    def classes(self, estate=None):
        """1 settlement, 2 estate, 3 remote, before the halo correction."""
        estate = self.share >= .25 if estate is None else estate
        return np.where(estate, 2, np.where((self.built >= .01) | (self.ob >= .01), 1, 3))

    def halo(self, b, L, R):
        """Credit remote pixels within R pixels of a built class to the brighter class."""
        c = b.copy()
        if R:
            k = 2 * R + 1
            s1 = uniform_filter(np.where(b == 1, L, 0), k, mode="constant")
            s2 = uniform_filter(np.where(b == 2, L, 0), k, mode="constant")
            h = (b == 3) & (maximum_filter((b < 3).astype("u1"), k) > 0)
            c[h] = np.where(s2[h] > s1[h], 2, 1)
        return c

    def by_class(self, estate=None, R=1):
        b, out = self.classes(estate), []
        for i, L in enumerate(self.v):
            c = self.halo(b, L, R)
            out.append(pd.DataFrame({"gaul2_code": self.codes, "year": 2015 + i, "sol_total": self.zonal(L),
                                     "sol_estate": self.zonal(L * (c == 2)), "sol_settlement": self.zonal(L * (c == 1)),
                                     "sol_remote": self.zonal(L * (c == 3)), "sol_remote_before_halo": self.zonal(L * (b == 3))}))
        d = pd.concat(out)
        nm = pd.read_csv(SAT / "regency_codes.csv").set_index("gaul2_code").gaul2_name
        return d.assign(key=d.gaul2_code.map(nm).map(key))


# ---------------------------------------------------------------- panel
def build_panel(light):
    """Balanced panel of 79 regencies and cities, 2015-2025, with three groups."""
    p = pd.read_csv(DATA / "panel_gabungan_2015_2025_FINAL.csv").sort_values("tahun")
    s = pd.read_csv(DATA / "PDRB_17_Lapangan_Usaha_ADHB_2015_2025.csv")
    v = pd.read_csv(DATA / "VNL_annual_masked_5prov_2015_2025.csv")
    for d, c in ((p, "kabupaten_kota_standar"), (s, "kabupaten_kota_standar"), (v, "kabupaten_kota")):
        d["key"], d["year"] = d[c].map(key), d.tahun
    p["crop"] = p.groupby("key").crops_frac_mean.bfill()          # 2015 missing for 8 regencies
    s["lBC"], s["lNBC"] = np.log(s.B + s.C), np.log(s.sum17 - s.B - s.C)
    m = (p.merge(s[["key", "year", "lBC", "lNBC"]], on=["key", "year"], how="left")
          .merge(v[["key", "year", "ntl_sum_masked", "ntl_mean_masked"]].rename(columns={"ntl_mean_masked": "ntl_mean"}), on=["key", "year"])
          .merge(light.drop(columns="gaul2_code"), on=["key", "year"]).replace([np.inf, -np.inf], np.nan))
    m["industrial"] = m.industri_dummy.where(m.key != "pulaumorotai", 0)   # reclassified in review
    hosts = pd.read_csv(DATA / "nickel_sites.csv").host.map(key)
    m["nickel"] = m.key.isin(hosts).astype(int)
    m["other"] = ((m.industrial == 1) & (m.nickel == 0)).astype(int)
    m["lY"], m["lY_const"] = np.log(m.pdrb_adhb_miliar), np.log(m.pdrb_adhk_miliar)
    m["L"] = np.log(m.ntl_sum_masked); m["L2"] = m.L ** 2
    m["L_nickel"], m["L_other"], m["L_industrial"] = m.L * m.nickel, m.L * m.other, m.L * m.industrial
    m["ln_density"], m["ln_precip"] = np.log(m.kepadatan_penduduk_per_km2), np.log(m.precip_annual_mm)
    m["tmin"], m["tmax"] = m.tmin_mean_C, m.tmax_mean_C
    m = add_logs(m).sort_values(["key", "year"]).reset_index(drop=True)
    assert len(m) == 869 and m.nickel.sum() == 110 and m.other.sum() == 297
    return m


def add_logs(m, f=np.log1p):
    m = m.copy()
    for c in ("total", "estate", "settlement", "remote"):
        m["l_" + c] = f(m["sol_" + c].clip(lower=0))
    return m


def swap_light(m, light, f=np.log1p):
    cols = [c for c in light if c.startswith("sol_")]
    return add_logs(m.drop(columns=cols).merge(light[["key", "year"] + cols], on=["key", "year"]), f)


# ---------------------------------------------------------------- estimation
def fe(M, year_by=None, trends=False, controls=True):
    A = [dummies(M.key), dummies(M.year)]
    if year_by: A.append(dummies(M.year) * M[[year_by]].values)
    if trends: A.append(dummies(M.key) * (M.year.values[:, None] - 2020))
    if controls: A.append(M[CONTROLS].values)
    return np.hstack(A)


def ols(M, y, xs, A, B=B_WCR, seed=1):
    """OLS after partialling out A. Clustered SE and wild cluster restricted p-values."""
    g = pd.factorize(M.key)[0]; G = g.max() + 1; n = len(M)
    I = np.zeros((G, n)); I[g, np.arange(n)] = 1
    W = np.random.default_rng(seed).choice([-1., 1.], (B, G)) if B else None
    rows = []
    for x in xs:
        Z = np.hstack([A, M[[a for a in xs if a != x]].values]); r = annihilator(Z)
        X, Y = r(M[x].values.astype(float)), r(M[y].values); D = X @ X
        c = np.sqrt(G / (G - 1) * (n - 1) / (n - np.linalg.matrix_rank(Z) - 1))
        def bt(YY):
            YY = YY.reshape(n, -1); b = X @ YY / D; s = I @ (X[:, None] * (YY - np.outer(X, b)))
            return b, b / (c * np.sqrt((s ** 2).sum(0)) / D)
        b, t0 = (q[0] for q in bt(Y)); p = np.nan
        if B:
            ts = np.concatenate([bt(r(Y[:, None] * W[i:i + 1000][:, g].T))[1] for i in range(0, B, 1000)])
            p = ((abs(ts) >= abs(t0)).sum() + 1) / (B + 1)
        rows.append((x, b, b / t0, 2 * tdist.sf(abs(t0), G - 1), p, n))
    return pd.DataFrame(rows, columns=["term", "coef", "se", "p_cluster", "p_wcr", "n"])


def joint(M, y, xs, A):
    r = annihilator(A); X, Y = r(M[xs].values.astype(float)), r(M[y].values)
    I = np.linalg.inv(X.T @ X); b = I @ X.T @ Y
    return X, b, I, Y - X @ b


TERMS = ["L_nickel", "L_other", "L", "L2"]


def table_3(m):
    """Elasticity of output with respect to light in three groups."""
    co, el = [], []
    for y in OUT:
        M = m.dropna(subset=[y]).reset_index(drop=True)
        co.append(ols(M, y, TERMS, fe(M)).assign(outcome=y))
        X, b, I, e = joint(M, y, TERMS, fe(M)); g = pd.factorize(M.key)[0]; G = g.max() + 1
        S = np.stack([np.bincount(g, X[:, j] * e, G) for j in range(4)], 1); V = I @ S.T @ S @ I * G / (G - 1)
        mean = {"nickel": M.L[M.nickel == 1].mean(), "other": M.L[M.other == 1].mean(), "non": M.L[M.industrial == 0].mean()}
        w = {"nickel": [1, 0, 1, 2 * mean["nickel"]], "other": [0, 1, 1, 2 * mean["other"]], "non": [0, 0, 1, 2 * mean["non"]]}
        w = {k: np.array(q, float) for k, q in w.items()}
        w["nickel - other"], w["nickel - non"] = w["nickel"] - w["other"], w["nickel"] - w["non"]
        for k, q in w.items():
            est, se = q @ b, np.sqrt(q @ V @ q); c = tdist.ppf(.975, G - 1)
            el.append((y, k, est, se, est - c * se, est + c * se))
    return pd.concat(co), pd.DataFrame(el, columns=["outcome", "quantity", "elasticity", "se", "lo", "hi"])


def conley(m, y="lY", cuts=(50, 100, 200, 300, 500)):
    M = m.dropna(subset=[y]).reset_index(drop=True); X, b, I, e = joint(M, y, TERMS, fe(M))
    with rasterio.open(SAT / "regency_id.tif") as r: rid, T = r.read(1)[::4, ::4], r.transform
    rr, cc = np.nonzero(rid)
    c = pd.DataFrame({"c": rid[rr, cc], "x": T.c + (cc * 4 + 2) * T.a, "y": T.f + (rr * 4 + 2) * T.e}).groupby("c").mean()
    k = pd.read_csv(SAT / "regency_codes.csv"); k = k.assign(key=k.gaul2_name.map(key)).set_index("key").gaul2_code
    x_, y_ = M.key.map(k.map(c.x)).values, M.key.map(k.map(c.y)).values; u = pd.factorize(M.key)[0]
    d = np.hypot((x_[:, None] - x_) * 111.3, (y_[:, None] - y_) * 110.6); same = M.year.values[:, None] == M.year.values
    S, out = X * e[:, None], []
    for h in cuts:
        V = I @ (S.T @ (((d <= h) & same) | (u[:, None] == u)) @ S) @ I; se = np.sqrt(V[0, 0])
        out.append((h, b[0], se, 2 * tdist.sf(abs(b[0] / se), 78)))
    return pd.DataFrame(out, columns=["cutoff_km", "coef", "se", "p"])


def table_4(m):
    rows = []
    def add(l, M, y="lY", xs=TERMS, **k):
        M = M.reset_index(drop=True); rows.append(ols(M, y, xs, fe(M, **k)).assign(check=l))
    add("Main model", m); add("Constant prices", m, "lY_const"); add("Without squared term", m, xs=TERMS[:3])
    add("Separate year effects for nickel hosts", m, year_by="nickel"); add("2015-2021 only", m[m.year <= 2021])
    add("Without 2024-2025", m[m.year <= 2023]); add("Linear trend for each regency", m, trends=True)
    for h in sorted(m[m.nickel == 1].key.unique()): add("Drop " + h, m[m.key != h])
    return pd.concat(rows)


def table_5(m):
    s = m.groupby("year")[["sol_estate", "sol_settlement", "sol_remote", "sol_remote_before_halo"]].sum()
    s = s.div(m.groupby("year").sol_total.sum(), axis=0) * 100
    fit = [ols(q, y, CLASSES, fe(q, controls=False)).assign(outcome=y) for y in ("lBC", "lNBC")
           for q in [m.dropna(subset=[y]).reset_index(drop=True)]]
    return s, pd.concat(fit)


def table_s16(m, R):
    rows = []
    def add(l, q, **k):
        q = q.dropna(subset=["lBC"]).reset_index(drop=True); rows.append(ols(q, "lBC", CLASSES, fe(q, controls=False, **k), B=0).assign(check=l))
    add("Main: threshold 25%, halo 1 pixel", m)
    for l, e, r in (("Estate threshold 10%", R.share >= .1, 1), ("Estate threshold 50%", R.share >= .5, 1), ("No halo correction", None, 0),
                    ("Halo of 2 pixels", None, 2), ("Estate = circle of 5 km", R.circle(5), 1), ("Estate = circle of 3 km", R.circle(3), 1),
                    ("Estate without mainly residential pixels", (R.share >= .25) & ((R.nonres >= .5) | (R.built < .01)), 1)):
        add(l, swap_light(m, R.by_class(e, r)))
    add("Log of (10 + light)", add_logs(m, lambda a: np.log(a + 10))); add("Log of (0.1 + light)", add_logs(m, lambda a: np.log(a + .1)))
    add("Nickel hosts only", m[m.nickel == 1]); add("Separate year effects for nickel hosts", m, year_by="nickel"); add("Linear trend for each regency", m, trends=True)
    return pd.concat(rows)


def table_6(m):
    """Leave-one-regency-out prediction of growth, 2015-2025."""
    a, b = (m[m.year == y].set_index("key") for y in (2015, 2025))
    D = b[["lY", "lBC", "l_total"] + CLASSES] - a[["lY", "lBC", "l_total"] + CLASSES]
    D["nickel"] = a.nickel; D["inter"] = D.nickel * D.l_total
    S = {"No light": [], "Total light": ["l_total"], "Light in three pixel classes": CLASSES, "Nickel dummy": ["nickel"],
         "Nickel dummy + total light": ["nickel", "l_total"], "Nickel dummy x total light": ["nickel", "l_total", "inter"]}
    out, tests, err = [], [], {}
    for y in ("lY", "lBC"):
        q = D.dropna(subset=[y]); E = {}; h = (q.nickel == 1).values
        for l, xs in S.items():
            e = []
            for k in q.index:
                tr = q.drop(k); c = np.linalg.lstsq(np.c_[np.ones(len(tr)), tr[xs]], tr[y], rcond=None)[0]
                e.append(q.loc[k, y] - np.r_[1, q.loc[k, xs].astype(float)] @ c)
            e = E[l] = np.array(e); rm = lambda z: np.sqrt((z ** 2).mean())
            out.append((y, l, len(q), rm(e), abs(e).mean(), rm(e[h]), rm(e[~h])))
        for p_, r in (("Nickel dummy x total light", "Nickel dummy + total light"), ("Nickel dummy x total light", "Nickel dummy"), ("Light in three pixel classes", "Total light")):
            tests.append((y, p_, r, wilcoxon(abs(E[p_]), abs(E[r])).pvalue))
        err[y] = pd.DataFrame(E, index=q.index)
    return (pd.DataFrame(out, columns=["outcome", "model", "n", "rmse", "mae", "rmse_nickel", "rmse_other"]),
            pd.DataFrame(tests, columns=["outcome", "model", "reference", "wilcoxon_p"]), err)


def table_s17():
    f = pd.read_csv(SAT / "s5p_sites_monthly.csv").pivot_table(index=["fid", "year", "month"], columns="zone", values="no2").reset_index()
    return f.assign(excess=f.core - f.background).groupby(["fid", "year"]).excess.agg(["mean", "sem"]).reset_index()


def regency_no2(m):
    e = pd.read_csv(SAT / "s5p_regency_annual.csv"); e["key"] = e.gaul2_name.map(key)
    q = m.merge(e[["key", "year", "no2"]], on=["key", "year"])
    return pd.concat([ols(d, y, ["no2"], fe(d, controls=False)).assign(outcome=y) for y in OUT for d in [q.dropna(subset=[y]).reset_index(drop=True)]])


TYPE = {"NS": "Nickel", "NE": "Nickel", "MN": "Mine", "AG": "Agro-industry", "PP": "Power plant", "CM": "Cement/asphalt",
        "AS": "Cement/asphalt", "IE": "Estate/processing", "PR": "Estate/processing"}


def table_s19(m, B=B_PERM, seed=20261222):
    """Shuffle facility types among the 37 industrial units."""
    rng = np.random.default_rng(seed); ft = pd.read_csv(DATA / "industrial_units.csv").set_index("key").type_code.map(TYPE)
    types = list(dict.fromkeys(TYPE.values())); rows, draws, fw = [], {}, []
    for y in ("lY", "lBC"):
        M = m.dropna(subset=[y]).reset_index(drop=True); keys = M.key.unique(); g = pd.factorize(M.key)[0]
        ind = [i for i, k in enumerate(keys) if k in ft.index]; lab = ft[keys[ind]].values
        r = annihilator(np.hstack([fe(M), M[["L", "L2", "L_industrial"]].values]))
        C = np.stack([r((M.L * (g == i)).values) for i in ind], 1); Y = r(M[y].values); CY, CC = C.T @ Y, C.T @ C
        SY = np.stack([C[g == c].T @ Y[g == c] for c in range(len(keys))]); SC = np.stack([C[g == c].T @ C[g == c] for c in range(len(keys))])
        def stat(s):
            D = s @ CC @ s; b = (s @ CY) / D; sc = SY @ s - b * ((SC @ s) @ s); return b, b / (np.sqrt((sc ** 2).sum()) / D)
        ob = np.array([stat((lab == t).astype(float)) for t in types]); P = np.empty((B, len(types), 2))
        for i in range(B):
            l = rng.permutation(lab); P[i] = [stat((l == t).astype(float)) for t in types]
        p = (1 + (abs(P) >= abs(ob)).sum(0)) / (B + 1)
        rows += [(y, t, (lab == t).sum(), *ob[j], *p[j]) for j, t in enumerate(types)]; draws[y] = P[:, 0, 0]
        big = [j for j, t in enumerate(types) if (lab == t).sum() >= 5]
        for l, s in (("types with at least 5 units", big), ("all six types", range(len(types)))):
            fw.append((y, l, *((1 + (abs(P[:, list(s)]).max(1) >= abs(ob[0])).sum(0)) / (B + 1))))
    return (pd.DataFrame(rows, columns=["outcome", "type", "units", "difference", "t", "p_difference", "p_t"]),
            pd.DataFrame(fw, columns=["outcome", "family", "p_difference", "p_t"]), draws)


def table_s20(m):
    rows = []
    for y in OUT:
        for k in (1, 2, 3, 4, 5, 7, 10):
            d = m.set_index(["key", "year"])[[y, "L"] + CONTROLS].groupby(level=0).diff(k).reset_index()
            d = d.merge(m[["key", "year", "nickel", "other"]], on=["key", "year"]).dropna().reset_index(drop=True)
            d["d_nickel"], d["d_other"], d["d_non"] = d.L * d.nickel, d.L * d.other, d.L * (1 - d.nickel - d.other)
            A = np.hstack([dummies(d.year), d[CONTROLS].values])
            for l, Z in (("with group growth", np.hstack([A, d[["nickel", "other"]].values])), ("without group growth", A)):
                rows.append(ols(d, y, ["d_nickel", "d_other", "d_non"], Z).assign(outcome=y, years=k, model=l))
    return pd.concat(rows)


def table_s21():
    """Error matrix, area-weighted accuracy (Olofsson et al. 2014) and rater agreement."""
    K = pd.read_csv(SAT / "accuracy_labels_300.csv"); C = ["estate", "settlement", "remote"]; M = dict(E=C[0], S=C[1], R=C[2])
    def score(ref, l):
        d = K.assign(ref=ref.map(M)).dropna(subset=["ref"])
        n = pd.crosstab(d.map_class, d.ref).reindex(index=C, columns=C, fill_value=0); ni = n.sum(axis=1)
        N = K.groupby("map_class").stratum_pixels.first()[C]; W = N / N.sum(); P = n.div(ni, axis=0).mul(W, axis=0)
        u = pd.Series(np.diag(n) / ni, C); q = n.add_prefix("ref_"); q["user_accuracy"] = u; q["user_se"] = np.sqrt(u * (1 - u) / (ni - 1))
        q["producer_accuracy"] = np.diag(P) / P.sum(); q["overall"] = np.trace(P); q["overall_se"] = np.sqrt((W ** 2 * u * (1 - u) / (ni - 1)).sum())
        return q.assign(labels=l).reset_index()
    a = pd.concat([score(K.label_AI, "AI, 300 pixels"), score(K.label_AI.where(K.AI_doubtful == 0), "AI, without doubtful labels"), score(K.author_final, "Author, after re-examination")])
    rows = []
    for l, x in (("first", K.author_first), ("after re-examination", K.author_final)):
        v = x.isin(list("ESR")); x, z = x[v], K.label_AI[v]; po = (x == z).mean(); pe = sum((x == c).mean() * (z == c).mean() for c in "ESR")
        rows.append((l, len(x), (x == z).sum(), po, (po - pe) / (1 - pe)))
    e = K[K.map_class == "estate"]
    return a, pd.DataFrame(rows, columns=["author_labels", "n", "agree", "share", "kappa"]), e[e.label_AI == "S"].light_2025.sum() / e.light_2025.sum()
