"""Need x Opportunity index. Definitions: METHODS_INDEX.md (fixed before running this).

Usage: python priority_index.py <Analisis folder with the processed layers> [output folder]
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, label
from scipy.stats import rankdata, spearmanr

NATURAL = [10, 20, 30, 90, 95]
WATER, BUILT = 80, 50
NAMES = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 60: "Bare or sparse", 90: "Wetland", 95: "Mangrove"}
MAX_DIST = 5000.0


def read(path):
    with rasterio.open(path) as s:
        a = s.read(1).astype("float32")
        if s.nodata is not None and not np.isnan(s.nodata):
            a[a == s.nodata] = np.nan
        return a, s.profile


def ranks(a, m):
    out = np.full(a.shape, np.nan, "float32")
    r = rankdata(a[m], method="average")
    out[m] = (r - r.min()) / (r.max() - r.min())
    return out


def distance_to_patches(target, min_ha, res):
    lab, _ = label(target, structure=np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    keep = size * (res * res / 1e4) >= min_ha
    keep[0] = False
    src = keep[lab]
    return distance_transform_edt(~src, sampling=res).astype("float32"), src


def main(base, out):
    out.mkdir(parents=True, exist_ok=True)
    ind, rec, rep = base / "02_indicadores", base / "01_datos_procesados/recortados", base / "01_datos_procesados/reproyectados"
    wc, prof = read(rec / "worldcover_25830_100m.tif")
    i1, _ = read(ind / "degradacion/I1_degradacion.tif")
    i2, _ = read(ind / "presion_antropica/I2_presion_antropica.tif")
    res = prof["transform"].a
    geoms = [g for f in ("zec", "zepa") for g in gpd.read_file(rep / f"{f}_25830.gpkg").geometry if g is not None and not g.is_empty]
    n2k = rasterize(((g, 1) for g in geoms), out_shape=wc.shape, transform=prof["transform"], fill=0, dtype="uint8").astype(bool)

    land = np.isfinite(wc) & (wc != 0) & (wc != WATER)
    eligible = land & (wc != BUILT) & np.isfinite(i1) & np.isfinite(i2)
    natural = np.isin(wc, NATURAL)
    r1, r2 = ranks(i1, eligible), ranks(i2, eligible)

    targets = {"natural_in_natura": natural & n2k, "natural_anywhere": natural, "all_natura": n2k & land}
    cache = {}

    def solve(w=0.5, share=1 / 3, km=1.0, ha=100, target="natural_in_natura"):
        key = (target, ha)
        if key not in cache:
            cache[key] = distance_to_patches(targets[target], ha, res)
        d, src = cache[key]
        need = w * r1 + (1 - w) * r2
        opp = np.where(eligible, 1 - np.minimum(d, MAX_DIST) / MAX_DIST, np.nan).astype("float32")
        cut = np.nanquantile(need[eligible], 1 - share)
        # healthy nature is the source of recovery, so it is never a place to restore
        return need, opp, eligible & ~src & (need >= cut) & (d <= km * 1000), cut, src

    need, opp, prio, cut, src = solve()
    score = np.sqrt(need * opp)
    km2 = lambda m: float(m.sum() * res * res / 1e6)
    pick = np.random.default_rng(42).choice(np.flatnonzero(eligible.ravel()), 200_000, replace=False)
    s = lambda a, b: float(spearmanr(a.ravel()[pick], b.ravel()[pick])[0])

    rep_ = {
        "land_km2": km2(land), "eligible_km2": km2(eligible), "built_up_left_out_km2": km2(land & (wc == BUILT)),
        "no_data_km2": km2(land & (wc != BUILT) & ~eligible), "healthy_nature_km2": km2(src),
        "candidates_km2": km2(eligible & ~src), "priority_pct_of_candidates": 100 * km2(prio) / km2(eligible & ~src),
        "need_cut": float(cut), "high_need_km2": km2(eligible & (need >= cut)), "high_opportunity_km2": km2(eligible & (opp >= 0.8)),
        "priority_km2": km2(prio), "priority_pct_of_eligible": 100 * km2(prio) / km2(eligible),
        "priority_pct_inside_natura": 100 * km2(prio & n2k) / km2(prio), "eligible_pct_inside_natura": 100 * km2(eligible & n2k) / km2(eligible),
        "rho_need_opportunity": s(need, opp), "rho_need_opportunity_candidates": float(spearmanr(need[eligible & ~src][::20], opp[eligible & ~src][::20])[0]), "rho_need_degradation": s(need, i1), "rho_need_pressure": s(need, i2),
        "priority_by_cover_km2": {NAMES[c]: km2(prio & (wc == c)) for c in NAMES if (prio & (wc == c)).any()},
    }
    july = base / "05_resultados/mapas_INP/INP_categorias.tif"
    if july.exists():
        with rasterio.open(july) as f:
            jt = f.read(1) == 1
        rep_["july_top_km2"] = km2(jt)
        rep_["priority_also_top_in_july_pct"] = 100 * km2(prio & jt) / km2(prio)
        rep_["july_top_built_up_km2"] = km2(jt & (wc == BUILT))

    rows = []
    for name, kw in [("base", {}), ("degradation weight 0.25", dict(w=.25)), ("degradation weight 0.75", dict(w=.75)),
                     ("high need 25%", dict(share=.25)), ("high need 40%", dict(share=.40)), ("within 0.5 km", dict(km=.5)), ("within 2 km", dict(km=2.)),
                     ("patch 25 ha", dict(ha=25)), ("patch 500 ha", dict(ha=500)), ("natural cover anywhere", dict(target="natural_anywhere")), ("all of Natura 2000", dict(target="all_natura"))]:
        p = solve(**kw)[2]
        both = km2(p & prio)
        rows.append(dict(case=name, priority_km2=km2(p), pct_of_base_kept=100 * both / km2(prio), jaccard=both / km2(p | prio), pct_inside_natura=100 * km2(p & n2k) / km2(p)))
    pd.DataFrame(rows).round(3).to_csv(out / "sensitivity.csv", index=False)

    p = prof | dict(driver="GTiff", dtype="float32", count=1, nodata=np.nan, compress="LZW", predictor=3)
    for n, a in (("need", need), ("opportunity", opp), ("score", score)):
        with rasterio.open(out / f"{n}.tif", "w", **p) as f:
            f.write(np.where(eligible & ~src if n == "score" else eligible, a, np.nan).astype("float32"), 1)
    cls = np.zeros(wc.shape, "uint8")  # 0 no data/water, 1 built-up, 2 neither, 3 need only, 4 opportunity only, 5 priority, 6 healthy nature
    cls[land & (wc == BUILT)] = 1
    hn, ho = need >= cut, opp >= 0.8
    cls[eligible & ~hn & ~ho] = 2; cls[eligible & hn & ~ho] = 3; cls[eligible & ~hn & ho] = 4; cls[prio] = 5; cls[eligible & src] = 6
    with rasterio.open(out / "classes.tif", "w", **(p | dict(dtype="uint8", nodata=0, predictor=2))) as f:
        f.write(cls, 1)
    (out / "summary.json").write_text(json.dumps(rep_, indent=1))
    print(json.dumps(rep_, indent=1)); print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "results")
