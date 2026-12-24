"""Robustness, distance and location of priority land. Plan: METHODS_INDEX.md, "Deeper analysis".

Usage: python deeper_analysis.py <Analisis folder with the processed layers>
Writes small tables to results/deeper/ and the cell-by-cell robustness map to results/deeper/robustness.tif
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.features import rasterize
import rasterio
from scipy.ndimage import distance_transform_edt, uniform_filter
from scipy.stats import qmc, rankdata

from priority_index import BUILT, NAMES, NATURAL, WATER, distance_to_patches, ranks, read

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/deeper"
SEED, N, N_ALT, BOOT, THREADS = 42, 512, 256, 2000, 6
PATCHES = np.geomspace(25, 500, 14)
LOW, HIGH = [0.25, 0.25, 0.5, 0.0], [0.75, 0.40, 2.0, 1.0]  # weight, share, km, position in PATCHES
FACTORS = ["degradation weight", "high-need share", "distance", "patch size"]


def load(base):
    """Same inputs and masks as priority_index.main."""
    ind, rec, rep = base / "02_indicadores", base / "01_datos_procesados/recortados", base / "01_datos_procesados/reproyectados"
    wc, prof = read(rec / "worldcover_25830_100m.tif")
    i1, _ = read(ind / "degradacion/I1_degradacion.tif")
    i2, _ = read(ind / "presion_antropica/I2_presion_antropica.tif")
    geoms = [g for f in ("zec", "zepa") for g in gpd.read_file(rep / f"{f}_25830.gpkg").geometry if g is not None and not g.is_empty]
    n2k = rasterize(((g, 1) for g in geoms), out_shape=wc.shape, transform=prof["transform"], fill=0, dtype="uint8").astype(bool)
    land = np.isfinite(wc) & (wc != 0) & (wc != WATER)
    eligible = land & (wc != BUILT) & np.isfinite(i1) & np.isfinite(i2)
    return wc, prof, ranks(i1, eligible), ranks(i2, eligible), n2k, np.isin(wc, NATURAL), eligible


def distances(target, eligible):
    """Distance to healthy nature (eligible cells) for each patch size; -1 marks healthy nature itself."""
    out = np.empty((len(PATCHES), eligible.sum()), "float32")
    for i, ha in enumerate(PATCHES):
        d, src = distance_to_patches(target, ha, 100.0)
        out[i] = np.where(src, -1, d)[eligible]
    return out


def run(x, r1, r2, dist, base):
    """One map per row of x. Returns how often each cell is priority, and the area and overlap with the base map."""
    area, jac, nbase = np.empty(len(x)), np.empty(len(x)), base.sum()

    def part(rows):
        count = np.zeros(r1.size, "uint16")
        for i in rows:
            w, share, km, p = x[i]
            d = dist[min(int(p * len(PATCHES)), len(PATCHES) - 1)]
            need = np.float32(w) * r1 + np.float32(1 - w) * r2
            k = int((1 - share) * need.size)
            m = (need >= np.partition(need, k)[k]) & (d >= 0) & (d <= km * 1000)
            both = (m & base).sum()
            area[i], jac[i] = m.sum() / 100, both / (m.sum() + nbase - both)
            count += m
        return count

    with ThreadPoolExecutor(THREADS) as pool:  # NumPy frees the lock, so threads share the arrays and save memory
        return sum(pool.map(part, np.array_split(np.arange(len(x)), THREADS))), area, jac


def sobol(fa, fb, fab, rng):
    """First-order (Saltelli 2010) and total (Jansen) indices with bootstrap intervals."""
    def est(i):
        a, b, ab = fa[i], fb[i], fab[:, i]
        v = np.var(np.r_[a, b])
        return np.r_[(b * (ab - a)).mean(1) / v, ((a - ab) ** 2).mean(1) / 2 / v]
    full = est(np.arange(len(fa)))
    bs = np.array([est(rng.integers(0, len(fa), len(fa))) for _ in range(1000)])
    lo, hi = np.quantile(bs, [.025, .975], axis=0)
    k = len(FACTORS)
    return pd.DataFrame(dict(choice=FACTORS, first_order=full[:k], first_low=lo[:k], first_high=hi[:k], total=full[k:], total_low=lo[k:], total_high=hi[k:]))


def block_sums(block, columns):
    """Sum each column by block, so a block bootstrap only has to resample rows."""
    n = block.max() + 1
    return np.stack([np.bincount(block, c, n) for c in columns], 1)


def by_distance(need, high, dist, block, weights):
    """Mean need and share of high need in 0.5 km bands, with a block bootstrap."""
    band = np.minimum((dist / 500).astype(int), 19)
    n = block.max() + 1
    idx = block * 20 + band
    t = [np.bincount(idx, c, n * 20).reshape(n, 20) for c in (np.ones(need.size), need, high)]
    tot = [weights @ a for a in t]
    q = lambda a: np.quantile(a, [.025, .975], axis=0)
    m, h = q(tot[1] / tot[0]), q(tot[2] / tot[0])
    s = [a.sum(0) for a in t]
    return pd.DataFrame(dict(from_km=np.arange(20) / 2, to_km=np.arange(1, 21) / 2, km2=s[0] / 100, mean_need=s[1] / s[0], mean_low=m[0], mean_high=m[1],
                             pct_high_need=100 * s[2] / s[0], pct_low=100 * h[0], pct_high=100 * h[1]))


def spearman(need, dist, block, weights):
    """Rank correlation; ranks are fixed on the full sample and blocks are resampled."""
    a, b = rankdata(need) / need.size, rankdata(dist) / need.size
    s = block_sums(block, [np.ones(a.size), a, b, a * b, a * a, b * b])
    def r(t):
        n, x, y, xy, xx, yy = t.T
        return (xy / n - x * y / n**2) / np.sqrt((xx / n - (x / n) ** 2) * (yy / n - (y / n) ** 2))
    lo, hi = np.quantile(r(weights @ s), [.025, .975])
    return dict(rho=float(r(s.sum(0)[None])[0]), low=float(lo), high=float(hi))


def main(base_dir):
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    wc, prof, r1, r2, n2k, natural, ok = load(base_dir)
    cls = rasterio.open(ROOT / "results/classes.tif").read(1)
    a1, a2, base = r1[ok], r2[ok], (cls == 5)[ok]
    report = {}

    # A. Robustness
    s = qmc.scale(qmc.Sobol(8, seed=SEED).random(N), LOW * 2, HIGH * 2)
    A, B = s[:, :4], s[:, 4:]
    dist = distances(natural & n2k, ok)
    ca, fa, ja = run(A, a1, a2, dist, base)
    cb, fb, jb = run(B, a1, a2, dist, base)
    fab = np.empty((4, N))
    for k in range(4):
        X = A.copy(); X[:, k] = B[:, k]
        fab[k] = run(X, a1, a2, dist, base)[1]
    freq, area, jac = (ca.astype(float) + cb) / (2 * N), np.r_[fa, fb], np.r_[ja, jb]
    pd.DataFrame(np.c_[np.r_[A, B][:, :3], PATCHES[np.minimum((np.r_[A, B][:, 3] * 14).astype(int), 13)], area, jac],
                 columns=["degradation_weight", "high_need_share", "distance_km", "patch_ha", "priority_km2", "overlap_with_base"]).round(4).to_csv(OUT / "A_maps.csv", index=False)
    sobol(fa, fb, fab, rng).round(3).to_csv(OUT / "A_sobol.csv", index=False)
    pct = lambda v: {f"p{q}": float(np.percentile(v, q)) for q in (2.5, 25, 50, 75, 97.5)}
    km2 = lambda m: float(m.sum() / 100)
    report["A"] = dict(maps=2 * N, area_km2=pct(area), overlap_with_base=pct(jac), robust_90_km2=km2(freq >= .9), likely_50_km2=km2(freq >= .5), ever_km2=km2(freq > 0), always_km2=km2(freq == 1),
                       base_cells_robust_pct=float(100 * (freq[base] >= .9).mean()), base_cells_likely_pct=float(100 * (freq[base] >= .5).mean()), base_mean_frequency=float(freq[base].mean()))
    alt = distances(natural, ok)
    X = qmc.scale(qmc.Sobol(4, seed=SEED + 1).random(N_ALT), LOW, HIGH)
    c2, f2, j2 = run(X, a1, a2, alt, base)
    report["A_any_natural_cover"] = dict(maps=N_ALT, area_km2=pct(f2), overlap_with_base=pct(j2), robust_90_km2=km2(c2 / N_ALT >= .9), robust_in_both_km2=km2((c2 / N_ALT >= .9) & (freq >= .9)))
    del dist, alt
    rob = np.full(wc.shape, 255, "uint8"); rob[ok] = np.round(100 * freq)
    with rasterio.open(OUT / "robustness.tif", "w", **(prof | dict(driver="GTiff", dtype="uint8", count=1, nodata=255, compress="LZW", predictor=2))) as f:
        f.write(rob, 1)
    f2d = np.zeros(wc.shape); f2d[ok] = freq

    print('A done', flush=True)

    # B. Need against distance to healthy nature
    d2, src = distance_to_patches(natural & n2k, 100, 100.0)
    need = .5 * r1 + .5 * r2
    cut = np.nanquantile(need[ok], 2 / 3)
    rr, cc = np.indices(wc.shape, "int32")
    use = ok & ~src & (d2 < 10000)
    edge = distance_transform_edt(np.pad(np.isfinite(wc) & (wc != 0), 1), sampling=100)[1:-1, 1:-1]
    cover = need.copy()
    for c in NAMES:
        m = use & (wc == c)
        if m.any(): cover[m] = need[m] - need[m].mean() + need[use].mean()
    res = {}
    for name, m, v in (("main", use, need), ("same_land_cover", use, cover), ("away_from_edge", use & (edge > d2), need)):
        b = np.unique((rr[m] // 100) * 1000 + cc[m] // 100, return_inverse=True)[1]
        w = rng.multinomial(b.max() + 1, np.ones(b.max() + 1) / (b.max() + 1), BOOT)
        by_distance(v[m], (need[m] >= cut).astype(float), d2[m], b, w).round(4).to_csv(OUT / f"B_{name}.csv", index=False)
        res[name] = spearman(v[m], d2[m], b, w) | dict(blocks=int(b.max() + 1), km2=km2(m))
        for c in (NAMES if name == "main" else ()):
            k = wc[m] == c
            if k.sum() > 20000: res[f"only {NAMES[c]}"] = spearman(v[m][k], d2[m][k], b[k], w) | dict(km2=km2(k))
    report["B_spearman_need_distance"] = res

    # C. Two-way density, and priority compared with independence
    m = ok & ~src
    h, _, _ = np.histogram2d(need[m], np.minimum(d2[m], 9999.9), bins=[np.linspace(0, 1, 51), np.linspace(0, 10000, 41)])
    pd.DataFrame(h / 100, index=pd.Index(np.arange(50) / 50, name="need_from"), columns=[f"{x:.2f}" for x in np.arange(40) / 4]).round(2).to_csv(OUT / "C_need_by_distance_km2.csv")
    b = np.unique((rr[m] // 100) * 1000 + cc[m] // 100, return_inverse=True)[1]
    hi, near = need[m] >= cut, d2[m] <= 1000
    t = block_sums(b, [np.ones(b.size), hi, near, hi & near])
    ratio = lambda t: t[..., 3] * t[..., 0] / (t[..., 1] * t[..., 2])
    w = rng.multinomial(len(t), np.ones(len(t)) / len(t), BOOT)
    lo, up = np.quantile(ratio(w @ t), [.025, .975])
    s_ = t.sum(0)
    report["C"] = dict(need_cut=float(cut), candidates_km2=s_[0] / 100, high_need_km2=s_[1] / 100, near_km2=s_[2] / 100, both_km2=s_[3] / 100, expected_if_independent_km2=s_[1] * s_[2] / s_[0] / 100, observed_over_expected=float(ratio(s_)), low=float(lo), high=float(up),
                       beyond_10_km_km2=km2(m & (d2 >= 10000)))

    # D. Three 15 km windows with the most robust priority land, centres 40 km apart or more
    win = uniform_filter((f2d >= .9).astype("float32"), 150, mode="constant") * 150 * 150 / 100
    zones = []
    for i in range(3):
        y, x = np.unravel_index(np.argmax(win), win.shape)
        T = prof["transform"]
        r0, c0 = int(np.clip(y - 75, 0, wc.shape[0] - 150)), int(np.clip(x - 75, 0, wc.shape[1] - 150))
        q = np.s_[r0:r0 + 150, c0:c0 + 150]
        zones.append(dict(zone=i + 1, row0=r0, col0=c0, cells=150, west=T.c + c0 * 100, north=T.f - r0 * 100, robust_km2=km2(f2d[q] >= .9), likely_km2=km2(f2d[q] >= .5), priority_km2=km2(cls[q] == 5), healthy_nature_km2=km2(cls[q] == 6)))
        win[np.hypot(rr - y, cc - x) < 400] = -1
    pd.DataFrame(zones).round(2).to_csv(OUT / "D_zones.csv", index=False)
    pd.DataFrame([dict(cover=NAMES[c], candidates_km2=km2(m & (wc == c)), priority_km2=km2((cls == 5) & (wc == c)), robust_km2=km2((f2d >= .9) & (wc == c))) for c in NAMES]).round(1).to_csv(OUT / "D_cover.csv", index=False)

    # E. July map against the present one
    july = rasterio.open(base_dir / "05_resultados/mapas_INP/INP_categorias.tif").read(1) == 1
    ind = base_dir / "02_indicadores"
    four = np.ones(wc.shape, bool)
    for p in ("degradacion/I1_degradacion", "presion_antropica/I2_presion_antropica", "calidad_habitat/I3_calidad_habitat", "conectividad/I4_conectividad"):
        four &= np.isfinite(read(ind / f"{p}.tif")[0])
    gap = four & ~np.isfinite(read(ind / "biodiversidad_potencial/I5_biodiversidad_potencial.tif")[0])
    now = cls == 5
    report["E"] = dict(no_climate_km2=km2(gap), july_top_km2=km2(july), july_top_pct_of_gap=float(100 * july[gap].mean()), july_top_pct_elsewhere=float(100 * july[four & ~gap].mean()),
                       now_priority_pct_of_gap=float(100 * now[gap].mean()), now_priority_pct_elsewhere=float(100 * now[four & ~gap].mean()), in_both_km2=km2(now & july), july_pct_inside_natura=float(100 * n2k[july].mean()), now_pct_inside_natura=float(100 * n2k[now].mean()))
    np.savez_compressed(ROOT / "logs/export_layers.npz", july=july, gap=gap)
    (OUT / "deeper.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1)); print(pd.read_csv(OUT / "A_sobol.csv").to_string(index=False)); print(pd.DataFrame(zones).to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
