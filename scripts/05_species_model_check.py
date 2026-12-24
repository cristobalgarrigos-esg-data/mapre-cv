"""Does the species model predict places it has not seen? Climate source swapped, spatial blocks held out.

Usage: python scripts/05_species_model_check.py <folder with the processed layers> <GBIF csv>
Repeats the July set-up (same variables, forest and 4x4 blocks) for several draws of pseudo-absences.
Prints and saves scores only: no coordinates leave this script.
"""
import sys
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd, rasterio, shapely
from rasterio.enums import Resampling
from rasterio.transform import rowcol
from rasterio.warp import reproject
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
A = Path(sys.argv[1]); REC = A / "01_datos_procesados/recortados"; IND = A / "02_indicadores"
SEEDS = range(42, 47)

def rd(p, b=1):
    with rasterio.open(p) as s:
        a = s.read(b).astype("float32")
        if s.nodata is not None and not np.isnan(s.nodata): a[a == s.nodata] = np.nan
        return a, s.transform, s.crs

wc, T, crs = rd(REC / "worldcover_25830_100m.tif")
base = {n: rd(IND / p)[0] for n, p in dict(I1="degradacion/I1_degradacion.tif", I2="presion_antropica/I2_presion_antropica.tif", I3="calidad_habitat/I3_calidad_habitat.tif", I4="conectividad/I4_conectividad.tif").items()}
base["elev"] = rd(REC / "mdt_25830_100m.tif")[0]
world = {f"bio{k}": rd(REC / "clima_25830_100m.tif", b)[0] for b, k in ((1, 1), (2, 12), (3, 15))}
chelsa = {}
for k in (1, 12, 15):
    a, t, c = rd(ROOT / f"data/chelsa/bio{k}.tif"); d = np.full(wc.shape, np.nan, "float32")
    reproject(a, d, src_transform=t, src_crs=c, dst_transform=T, dst_crs=crs, src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
    chelsa[f"bio{k}"] = d
ok = np.isfinite(base["I1"]) & np.isfinite(base["I2"]) & np.isfinite(base["I3"]) & np.isfinite(base["I4"])
gap = {n: float((ok & ~np.isfinite(c["bio12"])).sum() / 100) for n, c in (("WorldClim", world), ("CHELSA", chelsa))}
print("land without climate, km2:", gap)

g = pd.read_csv(sys.argv[2]); g = g[g.iucnRedListCategory.isin(["VU", "EN", "CR"])]
pt = gpd.GeoSeries(gpd.points_from_xy(g.decimalLongitude, g.decimalLatitude), crs=4326).to_crs(25830)
lim = gpd.read_file(A / "01_datos_procesados/limite_cv_25830.gpkg"); poly = lim.geometry.iloc[0]; x0, y0, x1, y1 = lim.total_bounds

def sample(L, x, y):
    r, c = map(np.asarray, rowcol(T, x, y)); good = (r >= 0) & (r < wc.shape[0]) & (c >= 0) & (c < wc.shape[1])
    r, c = r.clip(0, wc.shape[0] - 1).astype(int), c.clip(0, wc.shape[1] - 1).astype(int)
    X = np.column_stack([a[r, c] for a in L.values()] + [(wc[r, c] == k) for k in (10, 20, 30, 40, 50, 60, 90)]).astype("float32")
    X[~good] = np.nan
    return X, np.isfinite(X).all(1) & np.isfinite(wc[r, c])

rf = lambda: RandomForestClassifier(300, min_samples_leaf=2, class_weight="balanced", random_state=42, n_jobs=4)
rows, folds = [], []
hidden = np.random.default_rng(42).permutation(16) + 1  # random block numbers, so results cannot be placed on a map
for name, clim in (("WorldClim", world), ("CHELSA", chelsa)):
    L = base | clim; px, py = pt.x.to_numpy(), pt.y.to_numpy(); Xp, k = sample(L, px, py); Xp, px, py = Xp[k], px[k], py[k]
    for seed in SEEDS:
        rng = np.random.default_rng(seed); X, Y = rng.uniform(x0, x1, 3000), rng.uniform(y0, y1, 3000); i = shapely.contains_xy(poly, X, Y); X, Y = X[i], Y[i]
        Xn, k = sample(L, X, Y); n = 5 * len(g); Xn, X, Y = Xn[k][:n], X[k][:n], Y[k][:n]
        F = np.vstack([Xp, Xn]); y = np.r_[np.ones(len(Xp)), np.zeros(len(Xn))]; x_, y_ = np.r_[px, X], np.r_[py, Y]
        blk = ((y_ - y0) / (y1 - y0) * 4).astype(int).clip(0, 3) * 4 + ((x_ - x0) / (x1 - x0) * 4).astype(int).clip(0, 3)
        oof = np.full(len(y), np.nan); aucs = []
        for b in np.unique(blk):
            te = blk == b
            if y[~te].sum() < 2: continue
            oof[te] = rf().fit(F[~te], y[~te]).predict_proba(F[te])[:, 1]
            if len(np.unique(y[te])) == 2:
                aucs.append(roc_auc_score(y[te], oof[te]))
                folds.append(dict(climate=name, seed=seed, block=int(hidden[b]), auc=aucs[-1]))
        m = np.isfinite(oof)
        rows.append(dict(climate=name, seed=seed, positives=len(Xp), blocks_scored=len(aucs), mean_block_auc=np.mean(aucs), sd_block_auc=np.std(aucs, ddof=1), pooled_auc=roc_auc_score(y[m], oof[m])))
(ROOT / "results/deeper").mkdir(exist_ok=True)
pd.DataFrame(folds).sort_values(["climate", "seed", "block"]).round(3).to_csv(ROOT / "results/deeper/F_species_auc_by_block.csv", index=False)
d = pd.DataFrame(rows); d.round(3).to_csv(ROOT / "results/species_model_check.csv", index=False)
print(d.round(3).to_string(index=False)); print(d.groupby("climate")[["positives", "blocks_scored", "mean_block_auc", "pooled_auc"]].agg(["mean", "min", "max"]).round(3).to_string())
