import io, os
import PIL.Image
PIL.Image.MAX_IMAGE_PIXELS = None
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd, rasterio
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, PathPatch
from matplotlib.path import Path as MP
from shapely.geometry import shape
from shapely.ops import unary_union
import bed_analysis as A

plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "mathtext.default": "regular", "font.size": 10.3, "axes.titlesize": 11.4, "axes.labelsize": 10.8, "xtick.labelsize": 9.7, "ytick.labelsize": 9.7,
                     "legend.fontsize": 10.3, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titleweight": "bold", "savefig.dpi": 400})
RED, OCHRE, BLUE, GREY, NAVY = "#c2281f", "#b87a14", "#2c6fae", "#8a8a8a", "#1f3b57"
SITE = {"NE1": "IMIP, Morowali", "NE2": "IWIP, Weda Bay", "NS4": "GNI, Bunta", "NE4": "VDNI/OSS, Morosi", "NE3": "Harita, Obi",
        "NS3": "Antam, Buli", "NS5": "BMS, Bua", "NE5": "Huadi, Bantaeng", "NS1": "Antam, Pomalaa", "NS2": "Vale, Sorowako"}


def done(fig, path):
    fig.savefig(path, bbox_inches="tight", pad_inches=.06)
    if os.environ.get("FIGURE_TIFF_DIR"):
        width = PIL.Image.open(path).size[0] / 400; raw = io.BytesIO(); fig.savefig(raw, bbox_inches="tight", pad_inches=.06, dpi=7087 / width)
        PIL.Image.open(raw).convert("RGB").save(os.path.join(os.environ["FIGURE_TIFF_DIR"], os.path.basename(str(path)).replace(".png", ".tif")), compression="tiff_lzw", dpi=(1200, 1200))
    plt.close(fig)


def poly(ax, g, **k):
    V, C = [], []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon": continue
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)[:, :2]; V.append(c); C += [MP.MOVETO] + [MP.LINETO] * (len(c) - 2) + [MP.CLOSEPOLY]
    if V: ax.add_patch(PathPatch(MP(np.concatenate(V), C), **k))


def base_map(ax):
    ax.set_xlim(118.5, 129.3); ax.set_ylim(-7.7, 5.3); ax.set_aspect("equal"); ax.set_facecolor("#f1f5f9"); ax.spines[:].set_visible(True)
    ax.set_xticks([119, 122, 125, 128]); ax.set_xticklabels([f"{i}°E" for i in (119, 122, 125, 128)]); ax.set_yticks([-6, -3, 0, 3]); ax.set_yticklabels(["6°S", "3°S", "0°", "3°N"])
    ax.annotate("N", xy=(119.5, 4.75), xytext=(119.5, 3.5), ha="center", va="center", fontsize=11.4, weight="bold", arrowprops=dict(arrowstyle="-|>", lw=1.4, color="k"))
    k = 200 / 111.3; ax.plot([126.7, 126.7 + k], [-7.1, -7.1], color="k", lw=2.5); ax.text(126.7 + k / 2, -6.85, "200 km", ha="center", va="bottom", fontsize=9.7)


TYPES = [("Nickel", "Nickel Smelter / Estate", "#b3262b"), ("Mine", "Mine", "#e0953a"), ("Agro-industry", "Agro-Industry", "#4c8c3f"), ("Power plant", "Power Plant", "#3b78b5"),
         ("Cement/asphalt", "Cement / Asphalt", "#8f7cc0"), ("Estate/processing", "Industrial Estate / Processing", "#3fb0ac")]


def figure_1(m, g, path):
    t = pd.read_csv(A.DATA / "industrial_units.csv").set_index("key").type_code.map(A.TYPE); L = m.groupby("key").L.mean(); st = pd.read_csv(A.DATA / "nickel_sites.csv")
    pv = m.drop_duplicates("key").set_index("key").provinsi; prov = [unary_union([g[k].buffer(.004) for k in pv.index[pv == p]]) for p in pv.unique()]
    fig, ax = plt.subplots(1, 2, figsize=(9.6, 7.2)); col = {a: c for a, _, c in TYPES}; nm = Normalize(4.5, 10); cm = plt.get_cmap("viridis")
    for k, q in g.items():
        poly(ax[0], q, fc=col.get(t.get(k), "#dedede"), ec="white", lw=.5); poly(ax[1], q, fc=cm(nm(L[k])), ec="white", lw=.3)
    for q in prov: poly(ax[0], q, fc="none", ec="#222222", lw=.8)
    for k in t.index: poly(ax[1], g[k], fc="none", ec=RED, lw=.9)
    ax[0].plot(st.estate_lon, st.estate_lat, "k^", ms=5.5, mfc="white", mew=1.1)
    for a, s in zip(ax, ("(a) Industrial Classification", "(b) Nighttime Light Intensity")): base_map(a); a.set_title(s)
    n = t.value_counts(); h = [Patch(fc=c, label=f"{l} ({n[a]})") for a, l, c in TYPES] + [Patch(fc="#dedede", label="Non-Industrial (42)"), Line2D([], [], marker="^", ls="", color="k", mfc="white", mew=1.1, ms=6, label="Nickel Site"), Line2D([], [], color="#222222", label="Province Boundary")]
    fig.subplots_adjust(left=.05, right=.98, top=.95, bottom=.27, wspace=.14)
    b0, b1 = ax[0].get_position(), ax[1].get_position(); fig.legend(handles=h, loc="upper center", bbox_to_anchor=((b0.x0 + b0.x1) / 2, .235), ncol=2, columnspacing=1.2)
    c = fig.colorbar(ScalarMappable(nm, cm), cax=fig.add_axes([b1.x0 + .04, .185, b1.width - .08, .02]), orientation="horizontal"); c.set_label("Mean Log Sum Of Lights, 2015–2025")
    fig.legend(handles=[Patch(fc="none", ec=RED, lw=1.2, label="Industrial Regency Or City")], loc="upper center", bbox_to_anchor=((b1.x0 + b1.x1) / 2, .105)); done(fig, path)


def figure_2(path):
    fig, a = plt.subplots(figsize=(11, 6.6)); a.axis("off"); a.set_xlim(-4, 100); a.set_ylim(0, 58)
    def box(x, y, w, h, t, c, b=None): a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=.2,rounding_size=.8", fc=c, ec="#444", lw=.9)); a.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=10.8, weight=b)
    def ar(x, y1, y2): a.annotate("", (x, y2), (x, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#444"))
    X = [1, 21, 41, 61, 81]; w = 18
    for y, t in ((50.5, "Data"), (34.2, "Variables"), (17.2, "Analysis"), (3.9, "Result")): a.text(-2.2, y, t, fontsize=12.5, weight="bold", color=NAVY, ha="center", va="center", rotation=90)
    for x, t in zip(X, ("VIIRS VNL V2\nAnnual Light\n2015–2025", "Sentinel-5P\nTropospheric NO$_2$\n2019–2025", "GHSL, SRTM,\nOpen Buildings,\nDynamic World", "ERA5-Land,\nCropland,\nPopulation Density", "BPS Accounts\nIn 17 Industries\n2015–2025")): box(x, 45, w, 11, t, "#e8eef5")
    for x, t in zip(X, ("Sum Of Lights\nPer Regency", "Excess NO$_2$ At\nTen Nickel Sites", "Pixel Classes:\nEstate, Settlement,\nRemote", "Control\nVariables", "GRDP: Total,\nSectors B+C,\nOther Sectors")): box(x, 29, w, 10.5, t, "#fbf0dc"); ar(x + w / 2, 44.6, 40)
    Q = [1.5, 26.5, 51.5, 76.5]
    for x, t in zip(Q, ("Panel Model:\nTwo And Three Groups\n(Sections 2.5–2.6)", "Timing Of Light\nAnd NO$_2$\n(Section 2.8)", "Light By Pixel Class\nAnd By Distance\n(Sections 2.7–2.8)", "Leave-One-Regency-Out\nValidation\n(Section 2.9)")): box(x, 12, 22, 10.5, t, "#f7e3e0")
    a.plot([10, 90], [26.6, 26.6], color="#444", lw=1.1)
    for x in X: a.plot([x + w / 2] * 2, [28.6, 26.6], color="#444", lw=1.1)
    for x in Q: ar(x + 11, 26.6, 23); a.plot([x + 11] * 2, [11.6, 9.6], color="#444", lw=1.1)
    a.plot([12.5, 87.5], [9.6, 9.6], color="#444", lw=1.1); ar(50, 9.6, 7.4)
    box(14, .8, 72, 6.2, "Where Light Tracks Output, What Each Signal Records,\nAnd Whether A Separate Elasticity Improves Estimates", "#e6f0e6", "bold"); done(fig, path)


GROUPS = [("nickel", "Nickel Hosts (10)", RED, "o"), ("other", "Other Industrial (27)", OCHRE, "s"), ("non", "Non-Industrial (42)", BLUE, "^")]


def figure_3(el, path):
    fig, a = plt.subplots(figsize=(7.4, 3.9)); Y = list(A.OUT)
    for j, (k, l, c, mk) in enumerate(GROUPS):
        q = el[el.quantity == k].set_index("outcome").loc[Y]; y = [-(i + (j - 1) * .24) for i in range(3)]
        a.errorbar(q.elasticity, y, xerr=[q.elasticity - q.lo, q.hi - q.elasticity], fmt=mk, color=c, capsize=3, ms=6.5, lw=1.6, label=l)
        for x, h, v in zip(q.elasticity, q.hi, y): a.text(h + .02, v, f"{x:.2f}".replace("-", "−"), va="center", fontsize=9.7, color=c)
    a.set_yticks([0, -1, -2]); a.set_yticklabels(["Total GRDP", "Mining And\nManufacturing (B+C)", "All Other\nSectors"], fontsize=10.8); a.axvline(0, color="grey", lw=.8); a.set_xlim(-.25, 1.08); a.set_ylim(-2.5, .5)
    a.set_xlabel("Elasticity Of Output With Respect To Light (95% CI)"); a.legend(loc="lower center", bbox_to_anchor=(.42, 1.0), ncol=3, handletextpad=.4, columnspacing=1.4); done(fig, path)


def figure_4(R, path):
    b, L, T = R.classes(), R.v[10], R.T; c = R.halo(b, L, 1); c = np.where((b == 3) & (c < 3), c + 3, c); c = np.where(L > 0, c, 0)
    col = [BLUE, RED, "#f0a13c", "#a9cfe8", "#efa39b"]; ext = [T.c, T.c + R.W * T.a, T.f + R.H * T.e, T.f]
    with rasterio.open(A.SAT / "regency_id.tif") as r: rid, n = r.read(1)[::4, ::4], r.transform
    e2 = [n.c, n.c + rid.shape[1] * 4 * n.a, n.f + rid.shape[0] * 4 * n.e, n.f]
    inside = np.zeros(R.H * R.W, bool); inside[R.pix] = True; q = np.where(inside.reshape(R.H, R.W), c, 0); s = 8
    h, w = R.H // s, R.W // s; k = q[:h * s, :w * s].reshape(h, s, w, s).transpose(0, 2, 1, 3).reshape(h, w, s * s)
    n_ = np.stack([np.zeros((h, w)), ((k == 1) | (k == 4)).sum(-1), 3 * ((k == 2) | (k == 5)).sum(-1), (k == 3).sum(-1)], -1); dom = np.where(n_.max(-1) >= 4, n_.argmax(-1), 0)
    mk = lambda z: np.ma.masked_equal(z, 0); fig = plt.figure(figsize=(11.5, 9.6)); gs = fig.add_gridspec(3, 4, width_ratios=[1.35, 1.35, 1.25, 1.25], hspace=.28, wspace=.3, bottom=.1, top=.96, left=.05, right=.98)
    a = fig.add_subplot(gs[:, :2]); a.imshow(mk(rid > 0), cmap=ListedColormap(["#e3e3e3"]), extent=e2, interpolation="nearest")
    a.imshow(mk(dom), cmap=ListedColormap(col[:3]), vmin=1, vmax=3, extent=[T.c, T.c + w * s * T.a, T.f + h * s * T.e, T.f], interpolation="nearest"); base_map(a); a.set_title("(a) Dominant Class Of Lit Pixels, 2025")
    a.plot(R.sites.estate_lon, R.sites.estate_lat, "k^", ms=7, mfc="white", mew=1.3)
    P = [("NE1", (6, 8), "left"), ("NE2", (-6, -14), "right"), ("NE3", (-8, 0), "right"), ("NE4", (8, 0), "left"), ("NS4", (8, 6), "left"), ("NS2", (-8, 4), "right"), ("NS1", (-8, -10), "right"), ("NS3", (0, 12), "center"), ("NE5", (8, -12), "left"), ("NS5", (-8, 0), "right")]
    for f, o, ha in P:
        q = R.sites.loc[f]; a.annotate({"NS3": "Antam Buli", "NS1": "Antam Pomalaa"}.get(f, SITE[f].split(",")[0]), (q.estate_lon, q.estate_lat), xytext=o, textcoords="offset points", ha=ha, va="center", fontsize=9.7, weight="bold", bbox=dict(fc="white", ec="none", alpha=.75, pad=.6))
    for i, f in enumerate(["NE1", "NE2", "NE3", "NE4", "NS4", "NS2"]):
        a = fig.add_subplot(gs[i // 2, 2 + i % 2]); x, y = R.sites.loc[f, ["estate_lon", "estate_lat"]]; a.imshow(mk(c), cmap=ListedColormap(col), vmin=1, vmax=5, extent=ext, interpolation="nearest")
        for p in R.patches:
            if p["properties"]["fid"] == f and p["properties"]["area_km2"] >= .1: poly(a, shape(p["geometry"]), fc="none", ec="k", lw=.9)
        a.set_xlim(x - .09, x + .09); a.set_ylim(y - .09, y + .09); a.spines[:].set_visible(True); a.set_title(f"({'bcdefg'[i]}) {SITE[f]}", fontsize=10.8)
        a.set_xticks([x - .05, x + .05]); a.set_xticklabels([f"{v:.2f}°E" for v in (x - .05, x + .05)]); a.set_yticks([y - .05, y + .05]); a.set_yticklabels([f"{abs(v):.2f}°{'N' if v > 0 else 'S'}" for v in (y - .05, y + .05)], rotation=90, va="center"); a.tick_params(labelsize=8)
    H = [Patch(fc=col[j], label=l) for j, l in ((0, "Settlement"), (3, "Settlement Halo"), (1, "Estate"), (4, "Estate Halo"), (2, "Remote"))] + [Line2D([], [], marker="^", ls="", color="k", mfc="white", mew=1.3, ms=7, label="Nickel Site"), Line2D([], [], color="k", lw=1.1, label="Estate Outline")]
    fig.legend(handles=H, loc="lower center", ncol=7, fontsize=11.4, bbox_to_anchor=(.5, .015), columnspacing=1.5); done(fig, path)


def figure_5(d, r, path):
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.9), gridspec_kw=dict(wspace=.38, width_ratios=[1.15, 1]))
    for z, l, c, ls, mk in (("core", "Estate Core (0–5 km)", RED, "-", "o"), ("ring", "Surrounding Ring (5–20 km)", OCHRE, "-", "s"), ("rest", "Rest Of Host Regency", NAVY, "-", "^"), ("neighbours", "Neighbouring Regencies", "#5b9bd0", "-", "D"), ("non", "Non-Industrial Regencies", "k", "--", None)):
        q = d[d.zone == z]; ax[0].plot(q.event_time, q["mean"], color=c, ls=ls, marker=mk, ms=5, lw=1.7, label=l)
    ax[0].axhline(0, color=GREY, lw=.8); ax[0].axvline(-.5, color=GREY, ls=":", lw=1.2); ax[0].set_xticks(range(-4, 6)); ax[0].set_xlabel("Years Relative To Start Of Operation"); ax[0].set_ylabel("Change In Log Light (Year −1 = 0)"); ax[0].set_title("(a) Seven Sites That Started In 2016–2024")
    ax[0].legend(loc="upper center", bbox_to_anchor=(.5, -.15), ncol=2, columnspacing=1.2)
    p = r.pivot(index="fid", columns="year", values="share_20km")[[2015, 2025]].sort_values(2025); y = np.arange(len(p)); ax[1].hlines(y, p.min(axis=1), p.max(axis=1), color="#c4c4c4", lw=2.5, zorder=1)
    ax[1].scatter(p[2015], y, s=48, color=BLUE, marker="o", label="2015", zorder=3); ax[1].scatter(p[2025], y, s=48, color=RED, marker="D", label="2025", zorder=3); ax[1].set_yticks(y); ax[1].set_yticklabels([SITE[f] for f in p.index]); ax[1].set_xlim(0, 104)
    ax[1].set_xlabel("Share Of Host-Regency Light Within 20 km (%)"); ax[1].set_title("(b) Concentration Of Light"); ax[1].grid(axis="x", color="#e8e8e8"); ax[1].set_axisbelow(True); ax[1].legend(loc="upper center", bbox_to_anchor=(.5, -.15), ncol=2); done(fig, path)


def figure_6(s17, path):
    r = pd.read_csv(A.SAT / "light_rings_sites.csv"); r = r[(r.spec == "c5_r20") & (r.zone == "core")]; st = pd.read_csv(A.DATA / "nickel_sites.csv").set_index("fid").start_year
    fig, axs = plt.subplots(5, 2, figsize=(8.6, 11.2), sharex=True); fig.subplots_adjust(hspace=.36, wspace=.42, bottom=.095, top=.97, left=.09, right=.91)
    for i, (a, (f, l)) in enumerate(zip(axs.flat, SITE.items())):
        d, q = s17[s17.fid == f], r[r.fid == f]; b = a.twinx(); b.spines["right"].set_visible(True); a.set_zorder(b.get_zorder() + 1); a.patch.set_visible(False)
        b.bar(q.year, np.log1p(q.sol), width=.62, color="#a9c8e4", zorder=1); b.set_ylim(0, 14); b.set_yticks([0, 5, 10])
        b.axvspan(2021.5, 2025.6, color="#f4f1ea", zorder=0, lw=0); a.errorbar(d.year, d["mean"], yerr=d["sem"], fmt="o-", color=RED, ms=5, lw=1.9, capsize=2.5, zorder=5); a.axhline(0, color=GREY, lw=.7)
        a.set_ylim(-8, 100 if f == "NE1" else 48); a.set_xlim(2014.4, 2025.6); a.set_xticks([2015, 2017, 2019, 2021, 2023, 2025]); a.set_title(f"({'abcdefghij'[i]}) {l}")
        if st[f] >= 2015: a.axvline(st[f], color="k", ls="--", lw=1.4, zorder=4)
        a.tick_params(axis="y", colors=RED); b.tick_params(axis="y", colors=BLUE); a.tick_params(labelbottom=True)
    fig.text(.012, .53, "Excess NO$_2$ (µmol m$^{-2}$)", rotation=90, va="center", color=RED, fontsize=12); fig.text(.985, .53, "Core Light, ln(1 + SOL), 0–5 km", rotation=270, va="center", ha="right", color=BLUE, fontsize=12)
    fig.legend(handles=[Line2D([], [], color=RED, marker="o", lw=1.9, label="Excess NO$_2$ (Left Axis)"), Patch(fc="#a9c8e4", label="Core Light (Right Axis)"), Line2D([], [], color="k", ls="--", lw=1.4, label="Start Of Commercial Operation"), Patch(fc="#f4f1ea", ec="#d8d2c4", label="TROPOMI Processor V2.2 (From July 2021)")], loc="lower center", ncol=2, bbox_to_anchor=(.5, .008)); done(fig, path)


def figure_s1(m, path):
    fig, a = plt.subplots(figsize=(7, 4)); q = m.groupby(["industrial", "year"]).ntl_mean.mean().unstack(0)
    for k, l, c, mk in ((1, "Industrial (37)", RED, "o"), (0, "Non-Industrial (42)", BLUE, "s")): a.plot(q.index, q[k], color=c, marker=mk, lw=1.9, ms=6, label=l)
    a.set_xticks(range(2015, 2026)); a.set_xlabel("Year"); a.set_ylabel("Mean VIIRS Radiance (nW cm$^{-2}$ sr$^{-1}$)"); a.set_ylim(0, 1.05); a.grid(axis="y", color="#e8e8e8"); a.legend(loc="lower center", bbox_to_anchor=(.5, 1.0), ncol=2); done(fig, path)


def figure_s2(d, path):
    fig, ax = plt.subplots(2, 1, figsize=(7.4, 10.4), gridspec_kw=dict(height_ratios=[37, 6.5], hspace=.13), sharex=True); m0 = d[d.kind == "main"].coef.iloc[0]
    for a, k, t in ((ax[0], "regency", "(a) One Industrial Regency Or City Dropped"), (ax[1], "province", "(b) One Province Dropped")):
        q = d[d.kind == k].sort_values("coef").reset_index(drop=True); a.hlines(q.index, q.coef - 1.99 * q.se, q.coef + 1.99 * q.se, color="#d8a49f", lw=1.8)
        for s, fc in ((q.p_wcr < .05, RED), (q.p_wcr >= .05, "white")): a.scatter(q.coef[s], q.index[s], s=32, fc=fc, ec=RED, zorder=3)
        a.axvline(0, color="k", lw=.8); a.axvline(m0, color=NAVY, ls="--", lw=1.2); a.set_yticks(q.index); a.set_yticklabels(q.dropped); a.set_title(t); a.set_ylim(-.8, len(q) - .2)
    ax[1].set_xlabel("Light × Industrial (95% CI)"); fig.legend(handles=[Line2D([], [], marker="o", ls="", color=RED, label="WCR p < 0.05"), Line2D([], [], marker="o", ls="", mfc="white", mec=RED, label="WCR p ≥ 0.05"), Line2D([], [], color=NAVY, ls="--", label="Main Model")], loc="lower center", ncol=3, bbox_to_anchor=(.55, .035)); done(fig, path)


def figure_s3(s, path):
    q = s.sort_values("coef", kind="stable").reset_index(drop=True); sig = q.p < .05; fig, ax = plt.subplots(2, 1, figsize=(9.6, 8), gridspec_kw=dict(height_ratios=[1, 1.5], hspace=.06), sharex=True)
    for w, c in ((~sig, "#a9a9a9"), (sig, NAVY)): ax[0].errorbar(q.index[w], q.coef[w], 1.96 * q.se[w], fmt="o", color=c, ms=3.8, lw=1)
    ax[0].axhline(0, color="k", lw=.8); ax[0].set_ylabel("Estimate (95% CI)"); ax[0].legend(handles=[Line2D([], [], marker="o", ls="", color=NAVY, label="Significant (p < 0.05)"), Line2D([], [], marker="o", ls="", color="#a9a9a9", label="Not Significant (p ≥ 0.05)")], loc="lower center", bbox_to_anchor=(.45, 1.0), ncol=2)
    R = [("current_prices", 1, "GRDP, Current Prices"), ("current_prices", 0, "GRDP, Constant Prices"), ("narrow", 0, "Industrial: Broad (37)"), ("narrow", 1, "Industrial: Narrow (34)"), ("squared", 1, "With Squared Light"), ("squared", 0, "Without Squared Light"), ("urban", 1, "With Urban Share"), ("urban", 0, "Without Urban Share"),
         ("year_effects", 1, "Year Effects"), ("year_effects", 0, "No Year Effects"), ("no_2020_2021", 0, "Sample 2015–2025"), ("no_2020_2021", 1, "Without 2020–2021"), ("two_way", 0, "SE Clustered By Regency"), ("two_way", 1, "SE Clustered Two-Way")]
    for i, (c, v, l) in enumerate(R):
        if i % 4 < 2: ax[1].axhspan(-i - .5, -i + .5, color="#f5f5f5", lw=0)
        w = q[c] == v; ax[1].scatter(q.index[w], [-i] * w.sum(), s=11, marker="s", c=np.where(sig[w], NAVY, "#a9a9a9"), lw=0)
    ax[1].set_yticks([-i for i in range(14)]); ax[1].set_yticklabels([r[2] for r in R]); ax[1].set_xlabel("Specification (Ranked By Estimate)"); ax[1].set_ylim(-13.6, .6); ax[1].set_xlim(-2, 129); done(fig, path)


def figure_s4(s, m, g, path):
    p = s.pivot(index="key", columns="year", values="share_bc"); d = p[2024] - p[2015]; ind = m[m.industrial == 1].key.unique(); fig, a = plt.subplots(figsize=(7.4, 9))
    B = [(-99, -5, "Below −5", "#2f6ea8"), (-5, 0, "−5 To 0", "#a9cbe5"), (0, 5, "0 To 5", "#f7ead0"), (5, 15, "5 To 15", "#f0b566"), (15, 40, "15 To 40", "#d9692b"), (40, 999, "Above 40", "#8c1c13")]
    for k, q in g.items(): poly(a, q, fc=next(c for lo, hi, _, c in B if lo <= d[k] < hi), ec="white", lw=.4)
    for k in ind: poly(a, g[k], fc="none", ec="k", lw=1.1)
    base_map(a); fig.legend(handles=[Patch(fc=c, ec="#999", lw=.4, label=l) for *_, l, c in B] + [Patch(fc="none", ec="k", lw=1.2, label="Industrial Regency Or City")], loc="lower center", ncol=4, bbox_to_anchor=(.52, .0), title="Change In Share Of Mining And Manufacturing, 2015–2024 (Percentage Points)", title_fontsize=10.8); fig.subplots_adjust(bottom=.13, top=.99); done(fig, path)


def event_plot(P, path):
    fig, ax = plt.subplots(1, 2, figsize=(9.6, 4.5), gridspec_kw=dict(wspace=.28))
    for a, (q, q2, t) in zip(ax, P):
        a.fill_between(q.event_time, q.lo.fillna(0), q.hi.fillna(0), color="#cfdce9", lw=0); a.plot(q.event_time, q.att, color=NAVY, marker="o", ms=5.5, lw=1.8)
        if q2 is not None: a.plot(q2.event_time, q2.att, color=OCHRE, marker="D", ls="none", ms=8, mfc="none", mew=1.5)
        a.axhline(0, color="k", lw=.8); a.axvline(-.5, color=RED, ls=":", lw=1.4); a.set_xticks(range(-5, 6)); a.set_title(t); a.set_xlabel("Years Relative To Start Of Operation")
    ax[0].set_ylabel("ATT Relative To Year −1"); H = [Patch(fc="#cfdce9", label="95% Simultaneous Band"), Line2D([], [], color=NAVY, marker="o", label="Never-Treated Controls"), Line2D([], [], color=RED, ls=":", label="Start Of Operation")]
    if P[0][1] is not None: H.insert(2, Line2D([], [], color=OCHRE, marker="D", ls="", mfc="none", mew=1.5, ms=8, label="Not-Yet-Treated Controls"))
    fig.legend(handles=H, loc="lower center", ncol=len(H), bbox_to_anchor=(.5, -.08)); done(fig, path)


def figure_s7(m, s, path):
    d = m[["key", "kabupaten_kota_standar", "year", "industrial", "L"]].merge(s, on=["key", "year"], how="left"); fig, ax = plt.subplots(1, 3, figsize=(12, 4.5), gridspec_kw=dict(wspace=.3, width_ratios=[1, 1, 1.35])); C = ((1, "Industrial (37)", RED, "o"), (0, "Non-Industrial (42)", BLUE, "s"))
    for a, v, t, y in ((ax[0], "hhi", "(a) Sectoral Concentration", "Herfindahl Index × 100"), (ax[1], "sci", "(b) Annual Structural Change", "Structural Change Index (%)")):
        for k, l, c, mk in C: q = d[d.industrial == k].groupby("year")[v].mean().dropna(); a.plot(q.index, q, color=c, marker=mk, lw=1.8, ms=5)
        a.set_title(t); a.set_ylabel(y); a.set_xlabel("Year"); a.set_xticks([2015, 2017, 2019, 2021, 2023, 2025])
    w = d.pivot(index="key", columns="year", values=["L", "hhi"]); X, Y = w["L"][2024] - w["L"][2015], w["hhi"][2024] - w["hhi"][2015]; i = d.drop_duplicates("key").set_index("key"); a = ax[2]
    for k, l, c, mk in C: q = i.index[i.industrial == k]; a.scatter(X[q], Y[q], s=34, color=c, marker=mk, alpha=.75, lw=0)
    for k, o, ha in (("morowali", (-7, 0), "right"), ("halmaheratengah", (-7, 0), "right"), ("halmaheraselatan", (0, 10), "center"), ("konawe", (-7, 0), "right"), ("pulautaliabu", (7, 0), "left")): a.annotate(i.kabupaten_kota_standar[k], (X[k], Y[k]), xytext=o, textcoords="offset points", ha=ha, va="center", fontsize=9.7)
    a.axhline(0, color=GREY, lw=.8); a.set_xlabel("Change In Log Light, 2015–2024"); a.set_ylabel("Change In Herfindahl Index × 100"); a.set_title("(c) Light Growth And Concentration")
    fig.legend(handles=[Line2D([], [], color=c, marker=mk, label=l) for _, l, c, mk in C], loc="lower center", ncol=2, bbox_to_anchor=(.5, -.08)); done(fig, path)


def figure_s8(s19, draws, s20, path):
    fig, ax = plt.subplots(1, 3, figsize=(12, 4.5), gridspec_kw=dict(wspace=.3)); o = s19[s19.type == "Nickel"].set_index("outcome").difference; b = np.linspace(-.7, .7, 47)
    ax[0].hist(draws["lBC"], b, density=True, color="#bdbdbd"); ax[0].hist(draws["lY"], b, density=True, histtype="step", color=NAVY, lw=1.7); ax[0].axvline(o["lY"], color=NAVY, lw=2.2); ax[0].axvline(o["lBC"], color="#7a7a7a", lw=2.2, ls="--")
    ax[0].set_xlabel("Difference In Slope From Other Industrial Units"); ax[0].set_ylabel("Density"); ax[0].set_title("(a) Random Groups Of Ten")
    ax[0].legend(handles=[Line2D([], [], color=NAVY, lw=1.7, label="Total GRDP, Random"), Line2D([], [], color=NAVY, lw=2.2, label="Total GRDP, Nickel Hosts"), Patch(fc="#bdbdbd", label="Sectors B+C, Random"), Line2D([], [], color="#7a7a7a", ls="--", lw=2.2, label="Sectors B+C, Nickel Hosts")], loc="upper center", bbox_to_anchor=(.5, -.17), ncol=1)
    for a, y, t in ((ax[1], "lY", "(b) Total GRDP"), (ax[2], "lBC", "(c) Mining And Manufacturing")):
        for (k, l, c, mk), dx in zip(GROUPS, (0, .16, -.16)): q = s20[(s20.outcome == y) & (s20.model == "with group growth") & (s20.term == "d_" + k)]; a.errorbar(q.years + dx, q.coef, 1.99 * q.se, color=c, marker=mk, ms=5.5, lw=1.6, capsize=2.5, label=l)
        a.axhline(0, color=GREY, lw=.8); a.set_xticks([1, 2, 3, 4, 5, 7, 10]); a.set_xlabel("Length Of Change (Years)"); a.set_title(t); a.set_ylabel("Elasticity"); a.legend(loc="upper center", bbox_to_anchor=(.5, -.17), ncol=1)
    done(fig, path)
