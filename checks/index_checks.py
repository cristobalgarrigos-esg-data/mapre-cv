"""Checks on the July 2026 MAPRE index, from its saved rasters (read only).
Needs numpy, scipy, Pillow, matplotlib.  Usage: python index_checks.py <Analisis folder>"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
Image.MAX_IMAGE_PIXELS = None
B = Path(sys.argv[1]); OUT = Path(__file__).parent / "out"
rd = lambda p: np.array(Image.open(B / p)).astype("float32")
P = "02_indicadores/"
I1, I2, I3, I4, I5 = (rd(P + p) for p in ("degradacion/I1_degradacion.tif", "presion_antropica/I2_presion_antropica.tif",
    "calidad_habitat/I3_calidad_habitat.tif", "conectividad/I4_conectividad.tif", "biodiversidad_potencial/I5_biodiversidad_potencial.tif"))
saved = rd("05_resultados/mapas_INP/INP_final.tif"); savedcat = rd("05_resultados/mapas_INP/INP_categorias.tif")
wc = rd("01_datos_procesados/recortados/worldcover_25830_100m.tif")
v = np.isfinite(I1) & np.isfinite(I2) & np.isfinite(I3) & np.isfinite(I4); has5 = v & np.isfinite(I5); west = v & ~has5
r = {}
# (a) recompute the July index from its five indicators
july = np.full(v.shape, np.nan, "float32")
july[has5] = 20 * (I1 + I2 + I3 + I4 + I5)[has5]; july[west] = 25 * (I1 + I2 + I3 + I4)[west]
def top(a, m): return m & (a >= np.percentile(a[m], 75))
T = top(july, v)
r["a_recomputed"] = dict(max_abs_diff=float(np.nanmax(abs(july - saved))), same_valid_cells=bool((np.isfinite(saved) == v).all()),
    top_class_cells_differing=int((T != (savedcat == 1)).sum()), mean=float(july[v].mean()), km2=float(v.sum() / 100))
# Natura 2000 recovered algebraically: I3 = (2(1-I1) + N)/3
N = 3 * I3 - 2 * (1 - I1); r["natura_recovered"] = dict(max_dist_from_0_or_1=float(np.nanmax(np.minimum(abs(N[v]), abs(N[v] - 1)))))
n2k = v & (N > .5); r["natura_recovered"]["km2"] = float(n2k.sum() / 100)
def desc(a, m, name):
    t = top(a, m); k = m & np.isfinite(july)
    s = np.random.default_rng(42).choice(np.flatnonzero(k.ravel()), 200000, replace=False)
    f = lambda z: float(spearmanr(a.ravel()[s], z.ravel()[s])[0])
    r[name] = dict(km2=float(m.sum() / 100), pct_top_west=float(100 * t[west & m].mean()) if (west & m).any() else None,
        pct_top_rest=float(100 * t[has5 & m].mean()), pct_top_inside_natura=float(100 * t[n2k & m].mean()), pct_top_outside_natura=float(100 * t[m & ~n2k].mean()),
        share_of_top_in_natura=float(100 * n2k[t].mean()), top_cells_shared_with_july=float(100 * (t & T).sum() / t.sum()),
        rho_july=f(july), rho_degradation_I1=f(I1), rho_connectivity_I4=f(I4))
    return t
def mk(expr, m): a = np.full(v.shape, np.nan, "float32"); a[m] = expr[m]; return a
desc(july, v, "july")
desc(mk(20 * (I1 + I2 + I3 + I4 + I5), has5), has5, "b1_west_masked_5_indicators")
four = mk(25 * (I1 + I2 + I3 + I4), v); T4 = desc(four, v, "b2_same_4_indicators_everywhere")
H = 1 - I1   # habitat quality once Natura 2000 is taken out
r["identity"] = dict(note="I3 without Natura = 1 - I1, so with equal weights I1 and I3 cancel", max_abs_err=float(np.nanmax(abs((3 * I3 - n2k) / 2 - H)[v])))
desc(mk(25 * (I1 + I2 + H + I4), v), v, "d1_four_ind_natura_only_in_I4")
desc(mk(100 * (I1 + I2 + I3) / 3, v), v, "d2_natura_only_in_I3")
desc(mk(100 * (I1 + I2) / 2, v), v, "d3_no_natura_need_only")
r["top_in_built_up_july_km2"] = float((T & (wc == 50)).sum() / 100); r["built_up_km2"] = float((v & (wc == 50)).sum() / 100)
(OUT / "index_checks.json").write_text(json.dumps(r, indent=1))
print(json.dumps(r, indent=1))
cm = LinearSegmentedColormap.from_list("m", ["#f2f3f1", "#a9b3ad", "#0f4c3a", "#0b0f0d"])
fig, ax = plt.subplots(1, 2, figsize=(9, 8), dpi=130)
for x, t, ti in ((ax[0], T, "July index: top priority class"), (ax[1], T4, "Same four indicators everywhere")):
    img = np.ones(v.shape + (3,)); img[v] = (.88, .89, .88); img[t] = (.06, .30, .23); img[t & west] = (.93, .27, .17)
    x.imshow(img[::3, ::3]); x.set_title(ti, loc="left", fontsize=11); x.axis("off")
fig.text(.02, .03, "Green: top quarter of the index. Red: top quarter where the biodiversity indicator is missing.", fontsize=9)
fig.set_facecolor('white'); fig.tight_layout(rect=(0, .05, 1, .97)); fig.savefig(OUT / "west_strip_before_after.png")
