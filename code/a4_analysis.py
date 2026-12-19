"""ECO346 Assignment 4 - foreign remittances across Pakistan's districts (PSLM 2019-20). Python.
Run:  python code/a4_analysis.py 82      (82 = last three digits of FA24-BED-082)"""
import io, os, sys, urllib.request
import pandas as pd, geopandas as gpd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import mapclassify as mc
from pyproj import CRS

# Work from the project root and create figures/ if missing
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
os.makedirs("figures", exist_ok=True)

N = int(sys.argv[1]) if len(sys.argv) > 1 else 82
B = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"

def get_bytes(path):
    with urllib.request.urlopen(B + path) as r:
        return r.read()

hh = pd.read_csv(io.BytesIO(get_bytes("pslm_hh_subset.csv")))
codes = pd.read_csv(io.BytesIO(get_bytes("geo/pslm2019_district_codes.csv")))
world = gpd.read_file(io.BytesIO(get_bytes("geo/pak_districts_pslm2019.gpkg")))

PROJ = CRS.from_proj4("+proj=aea +lat_1=24 +lat_2=36 +lat_0=30 +lon_0=69 +datum=WGS84 +units=m +no_defs")
PROJ_TXT = "Albers equal-area (lat1 24, lat2 36, lon0 69)"
SRC = "Source: PSLM 2019-20 (PBS), survey-weighted"
VAR = "Households receiving foreign remittances (% of households)"
PROV = {1: "Khyber Pakhtunkhwa", 2: "Punjab (incl. Islamabad)", 3: "Sindh", 4: "Balochistan"}

# ======================= Q1 district shares and the join =======================
# receives remittances if hh_inc_remit_for > 0; households with a missing value are dropped from every share
d = hh.dropna(subset=["hh_inc_remit_for"]).copy()
d["rec"] = (d["hh_inc_remit_for"] > 0).astype(int)
print(f"households in file: {len(hh)}; missing remittance value: {hh['hh_inc_remit_for'].isna().sum()}; used: {len(d)}")

def wshare(x):
    return pd.Series({"share": np.average(x["rec"], weights=x["hhweight"]) * 100,
                      "n_recipients": int(x["rec"].sum())})
dist = d.groupby("dist_code").apply(wshare, include_groups=False)
dist["n_hh"] = hh.groupby("dist_code").size()          # households in the file
dist = dist.reset_index()
print("Q1.1 districts:", len(dist))

m = world.merge(dist, on="dist_code", how="left")
print("Q1.2 map units:", len(m), "| with a value:", int(m["share"].notna().sum()))
print("     districts with < 50 households:", int((dist.n_hh < 50).sum()))
print("     districts with share exactly zero:", int((dist.share == 0).sum()))
m["small"] = m["n_hh"] < 50
print("     unsurveyed units:", m.loc[m["share"].isna(), "district"].tolist())

# ======================= Q2 classification =======================
s = dist["share"].values
# 2.1 five-class quantiles
edges = np.quantile(s, [0, .2, .4, .6, .8, 1])
print("\nQ2.1 quantile edges (0,20,40,60,80,100%):", np.round(edges, 3))
print("     duplicate edges:", len(edges) - len(np.unique(edges)), "| share of districts at zero:", round((s == 0).mean() * 100, 1), "%")
q = mc.Quantiles(s, k=5)
print("     quantile class upper bounds:", np.round(q.bins, 3), "| class sizes:", np.bincount(q.yb, minlength=5).tolist())

# 2.2 own classification: zero as its own class, round breaks for the rest
own_bins = [0, 2, 5, 10, np.inf]                       # classes: =0 | (0,2] | (2,5] | (5,10] | >10
def own_class(v):
    if v == 0: return 0
    return 1 + int(np.digitize(v, own_bins[1:-1], right=True))
dist["own"] = dist["share"].apply(own_class)
print("\nQ2.2 own classes: 0 | (0,2] | (2,5] | (5,10] | >10 ; sizes:", np.bincount(dist["own"], minlength=5).tolist())

fj = mc.FisherJenks(s, k=5)
dist["fj"] = fj.yb
print("     Fisher-Jenks upper bounds:", np.round(fj.bins, 3), "| min:", round(s.min(), 3), "| sizes:", np.bincount(fj.yb, minlength=5).tolist())
m = m.merge(dist[["dist_code", "own", "fj"]], on="dist_code", how="left")

colors = [plt.cm.YlOrRd(x) for x in (0.08, 0.3, 0.5, 0.72, 0.95)]
own_lab = ["0 (zero)", "> 0 to 2", "> 2 to 5", "> 5 to 10", "> 10 to 37.7"]
fmt = lambda a, b: f"{a:.1f} to {b:.1f}"
lo = [s.min()] + list(fj.bins[:-1])
fj_lab = [fmt(lo[i], fj.bins[i]) for i in range(5)]

def class_map(ax, col, labels, title):
    g = m.to_crs(PROJ)
    g[g[col].isna()].plot(ax=ax, color="#bdbdbd", edgecolor="white", linewidth=0.2)
    for i in range(5):
        g[g[col] == i].plot(ax=ax, color=colors[i], edgecolor="white", linewidth=0.2)
    g[g["small"]].plot(ax=ax, facecolor="none", edgecolor="black", hatch="//////", linewidth=0.2)
    for _, r_ in g[g[col].isna()].iterrows():
        p = r_.geometry.representative_point()
        ax.annotate("not surveyed", (p.x, p.y), fontsize=4, ha="center", color="#222")
    cnt = g[col].value_counts()
    h = [Patch(facecolor=colors[i], label=f"{labels[i]}  (n={int(cnt.get(i, 0))})") for i in range(5)]
    h += [Patch(facecolor="#bdbdbd", label="not surveyed (7 units)"),
          Patch(facecolor="white", edgecolor="black", hatch="//////", label="fewer than 50 households")]
    ax.legend(handles=h, title="% of households, 2019-20", fontsize=7, title_fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2, frameon=False)
    ax.set_title(title, fontsize=9); ax.set_axis_off()

fig, axes = plt.subplots(1, 2, figsize=(15, 7))
class_map(axes[0], "own", own_lab, f"{VAR}\nOwn classes (zero separate), PSLM 2019-20. {SRC}\nProjection: {PROJ_TXT}")
class_map(axes[1], "fj", fj_lab, f"{VAR}\nFisher-Jenks, 5 classes, PSLM 2019-20. {SRC}\nProjection: {PROJ_TXT}")
fig.savefig("figures/q2_own_vs_fisher_jenks.svg", bbox_inches="tight"); plt.close(fig)

# ======================= Q3 province against district =======================
dprov = d.groupby("prov_code").apply(lambda x: pd.Series({"share": np.average(x["rec"], weights=x["hhweight"]) * 100, "n_hh": len(x)}), include_groups=False)
print("\nQ3.1 provincial shares (%):")
for k_, v in dprov["share"].items():
    print(f"     {PROV[k_]}: {v:.1f}   (households used: {int(dprov.loc[k_, 'n_hh'])})")
pm = m[m["pslm_prov"].notna()].dissolve(by="pslm_prov")[["geometry"]].join(dprov["share"])
vmax = float(np.ceil(s.max()))
norm = matplotlib.colors.Normalize(vmin=0, vmax=vmax)
fig, axes = plt.subplots(1, 2, figsize=(15, 7))
gm = m.to_crs(PROJ); gp = pm.to_crs(PROJ)
unsurv = gm[gm["share"].isna()]
for ax, data, ttl in [(axes[0], gm[gm["share"].notna()], "Districts"), (axes[1], gp, "Provinces")]:
    unsurv.plot(ax=ax, color="#bdbdbd", edgecolor="white", linewidth=0.2)
    data.plot(ax=ax, column="share", cmap="YlOrRd", norm=norm, edgecolor="white", linewidth=0.2)
    ax.set_title(f"{ttl}: {VAR}, PSLM 2019-20\n{SRC}\nProjection: {PROJ_TXT}. Gray = not surveyed", fontsize=8); ax.set_axis_off()
for k_, row in gp.iterrows():
    p = row.geometry.representative_point()
    axes[1].annotate(f"{row['share']:.1f}%", (p.x, p.y), fontsize=9, ha="center", weight="bold")
sm = matplotlib.cm.ScalarMappable(norm=norm, cmap="YlOrRd")
fig.colorbar(sm, ax=axes, orientation="horizontal", shrink=0.4, pad=0.03, label="% of households receiving foreign remittances (same scale in both maps)")
fig.savefig("figures/q3_province_vs_district.svg", bbox_inches="tight"); plt.close(fig)

nm = world.dropna(subset=["dist_code"]).set_index("dist_code")["district"]
dist["district"] = dist["dist_code"].map(nm)
dist["prov_code"] = dist["dist_code"].map(d.drop_duplicates("dist_code").set_index("dist_code")["prov_code"])
print("\nQ3.3 within-province spread (district share: min / max, # zero districts):")
for k_, gdf in dist.groupby("prov_code"):
    hi = gdf.loc[gdf.share.idxmax()]; lo_ = gdf.loc[gdf.share.idxmin()]
    print(f"     {PROV[k_]}: province {dprov.loc[k_,'share']:.1f} | highest {hi.district} {hi.share:.1f} (n={int(hi.n_hh)}) | zeros {(gdf.share==0).sum()} of {len(gdf)}")

# ======================= Q4 focus district =======================
k = ((N - 1) % 126) + 1
fcode = int(codes.iloc[k - 1]["dist_code"])
f = dist[dist["dist_code"] == fcode].iloc[0]
print(f"\nQ4 N={N}, k={k}, focus district code {fcode} = {f['district']} (PSLM name: {codes.iloc[k-1]['pslm_name']})")
print(f"   share {f['share']:.2f}% | households in file {int(f['n_hh'])} | recipients (unweighted) {int(f['n_recipients'])} | Fisher-Jenks class {int(f['fj']) + 1} (1 = lowest)")
print("   zero-share districts: smallest n =", int(dist.loc[dist.share == 0, 'n_hh'].min()), "largest n =", int(dist.loc[dist.share == 0, 'n_hh'].max()))

# ======================= Q5 redesign: share with 95% interval and sample size =======================
# Kish effective sample size per district, Wilson interval on the weighted share
def wilson(p, n, z=1.96):
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return max(c - h, 0), c + h
eff = d.groupby("dist_code")["hhweight"].apply(lambda w: w.sum()**2 / (w**2).sum()).rename("n_eff")
dist = dist.merge(eff, on="dist_code")
ci = [wilson(p / 100, n) for p, n in zip(dist["share"], dist["n_eff"])]
dist["lo"] = [c_[0] * 100 for c_ in ci]; dist["hi"] = [c_[1] * 100 for c_ in ci]
zr = dist[dist.share == 0]
print(f"\nQ5 zero-share districts: {len(zr)}; their 95% upper limits range {zr.hi.min():.1f}% to {zr.hi.max():.1f}%")
o = dist.sort_values("share").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(13, 6))
colr = o["n_hh"].lt(50).map({True: "#d62728", False: "#1f4e79"})
ax.vlines(o.index, o["lo"], o["hi"], color=colr, linewidth=1)
ax.scatter(o.index, o["share"], c=colr, s=12, zorder=3)
foc = o.index[o.dist_code == fcode][0]
ax.scatter([foc], [o.loc[foc, "share"]], s=90, facecolors="none", edgecolors="black", zorder=4)
ax.annotate(f"focus: {f['district']}", (foc, o.loc[foc, "share"]), xytext=(foc + 3, o.loc[foc, "share"] + 6), arrowprops=dict(arrowstyle="-"), fontsize=8)
ax.set_xlabel("126 PSLM districts, ordered by estimated share"); ax.set_ylabel("% of households receiving foreign remittances")
ax.set_xticks([])
ax.legend(handles=[Patch(color="#1f4e79", label="50 or more households"), Patch(color="#d62728", label="fewer than 50 households")], frameon=False, loc="upper left")
ax.set_title(f"District shares with 95% intervals (Wilson, Kish effective n), PSLM 2019-20. {SRC}", fontsize=10)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
fig.savefig("figures/q5_redesign_intervals.svg", bbox_inches="tight"); plt.close(fig)
f2 = dist[dist.dist_code == fcode].iloc[0]
print(f"   focus 95% interval: {f2.lo:.2f} to {f2.hi:.2f} (n_eff {f2.n_eff:.0f})")
print("   districts with interval upper limit above 10%:", int((dist.hi > 10).sum()), "| zero-share with upper limit above 5%:", int(((dist.share==0)&(dist.hi>5)).sum()))
print("done")
