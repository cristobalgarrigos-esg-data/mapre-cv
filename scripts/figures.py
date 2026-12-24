"""Figures for the README, from results/ only."""
import json
from pathlib import Path
import numpy as np, pandas as pd, rasterio
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch
R = Path(__file__).resolve().parents[1]; F = R / "figures"
INK, SOFT = "#0b0f0d", "#59605c"
plt.rcParams.update({"font.family": "Segoe UI", "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "savefig.facecolor": "white"})
s = json.loads((R / "results/summary.json").read_text())

def priority_map():
    c = rasterio.open(R / "results/classes.tif").read(1)
    col = {0: "#ffffff", 1: "#8d9490", 2: "#e6e8e6", 3: "#e6e8e6", 4: "#e6e8e6", 5: "#ee442b", 6: "#0f4c3a"}
    img = np.array([to_rgb(col[i]) for i in range(7)])[c]
    rr, cc = np.where(c > 0); img = img[rr.min():rr.max() + 1, cc.min():cc.max() + 1]
    fig = plt.figure(figsize=(9, 10.4), dpi=200)
    ax = fig.add_axes([.36, .05, .62, .83]); ax.imshow(img, interpolation="antialiased"); ax.axis("off")
    fig.text(.05, .945, "Degraded land close to healthy nature", fontsize=21, weight="bold")
    fig.text(.05, .915, "Valencian Community, 100 m cells", fontsize=12, color=SOFT)
    fig.text(.05, .74, f"{s['priority_km2']:,.0f} km²", fontsize=34, weight="bold")
    fig.text(.05, .67, f"of priority land, {s['priority_pct_of_candidates']:.0f}% of the land\nthat could be restored", fontsize=12, color=SOFT, linespacing=1.4)
    fig.legend(handles=[Patch(color=col[5], label="Priority: high need, healthy\nnature within 1 km"), Patch(color=col[6], label="Healthy nature (Natura 2000,\nnatural cover, 100 ha or more)"),
        Patch(color=col[2], label="Other land"), Patch(color=col[1], label="Built-up, not assessed")], loc="upper left", bbox_to_anchor=(.04, .6), frameon=False, fontsize=11, labelspacing=1.1, handlelength=1.2)
    y0 = img.shape[0] * .97; ax.plot([1250, 1750], [y0, y0], color=INK, lw=2); ax.text(1500, y0 - 25, "50 km", ha="center", fontsize=10)
    fig.text(.05, .025, "Data: ESA WorldCover 2021, GHSL, Sentinel-2, Natura 2000 (MITECO), © OpenStreetMap contributors.", fontsize=8.5, color=SOFT)
    fig.savefig(F / "priority_map.png"); plt.close(fig)

def sensitivity():
    d = pd.read_csv(R / "results/sensitivity.csv").iloc[1:].copy()
    lab = {"degradation weight 0.25": "Degradation counts 25%", "degradation weight 0.75": "Degradation counts 75%", "high need 25%": "High need: top 25%", "high need 40%": "High need: top 40%", "within 0.5 km": "Nature within 0.5 km", "within 2 km": "Nature within 2 km",
           "patch 25 ha": "Patches from 25 ha", "patch 500 ha": "Patches from 500 ha", "natural cover anywhere": "Healthy nature: any natural cover", "all of Natura 2000": "Healthy nature: all of Natura 2000"}
    d["l"] = d.case.map(lab); d = d.sort_values("jaccard"); low = d.case == "natural cover anywhere"
    fig, ax = plt.subplots(figsize=(9, 5.6), dpi=200); fig.subplots_adjust(left=.34, right=.94, top=.80, bottom=.11)
    ax.barh(d.l, 100 * d.jaccard, height=.55, color=np.where(low, "#ee442b", "#0f4c3a"))
    for i, v in enumerate(100 * d.jaccard): ax.text(v + 1.2, i, f"{v:.0f}%", va="center", fontsize=10.5)
    ax.set_xlim(0, 105); ax.set_xticks([]); ax.tick_params(length=0, labelsize=11); [x.set_visible(False) for x in ax.spines.values()]
    fig.text(.04, .93, "What counts as healthy nature matters most", fontsize=18, weight="bold")
    fig.text(.04, .87, "Overlap with the base map when one choice changes (shared area as % of the two maps combined)", fontsize=10.5, color=SOFT)
    fig.savefig(F / "sensitivity.png"); plt.close(fig)

priority_map(); sensitivity()
