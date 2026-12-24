"""Rerun of July against the saved July results. Args: <saved Analisis> <rerun Analisis>"""
import sys; from pathlib import Path
import numpy as np, rasterio, pandas as pd
a, b = map(Path, sys.argv[1:3])
for p in ["01_datos_procesados/recortados/%s_25830_100m.tif" % n for n in ("worldcover", "ghsl", "mdt", "ndvi", "clima")] + ["02_indicadores/" + n for n in ("degradacion/I1_degradacion.tif", "presion_antropica/I2_presion_antropica.tif", "calidad_habitat/I3_calidad_habitat.tif", "conectividad/I4_conectividad.tif", "biodiversidad_potencial/I5_biodiversidad_potencial.tif")] + ["05_resultados/mapas_INP/INP_final.tif", "05_resultados/mapas_INP/INP_categorias.tif"]:
    with rasterio.open(a / p) as x, rasterio.open(b / p) as y:
        same = x.shape == y.shape and x.transform.almost_equals(y.transform, 1e-3)
        if not same: print(Path(p).name, "GRID DIFFERS", x.shape, y.shape); continue
        X, Y = x.read().astype(float), y.read().astype(float); n = x.nodata
    if n is not None and not np.isnan(n): X[X == n] = np.nan; Y[Y == n] = np.nan
    f = np.isfinite(X) & np.isfinite(Y); d = abs(X - Y)[f]
    print(f"{Path(p).name:36s} valid cells differing {int((np.isfinite(X) != np.isfinite(Y)).sum()):7d} | max diff {d.max():.4g} | mean diff {d.mean():.3g} | cells changed {100*(d>1e-6).mean():.3f}%")
for n in (a, b):
    c = next(n.rglob("*block_cv*.csv")); t = pd.read_csv(c); print(c.name, "scored blocks", t.auc_roc.notna().sum(), "mean", round(t.auc_roc.mean(), 4), "sd", round(t.auc_roc.std(), 4))
