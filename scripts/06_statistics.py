"""Statistical checks behind the README, from the small files in results/. No downloads needed.

Usage: python scripts/06_statistics.py
Need and distance are read from the reduced maps (183 m pixels), so figures differ slightly from the full 100 m map.
Writes results/statistics/.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy.fft import irfft2, next_fast_len, rfft2
from scipy.ndimage import distance_transform_edt
from scipy.stats import rankdata, t as student

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "results/statistics"
KM = json.loads((RES / "maps/maps.json").read_text())["metres_per_pixel"] / 1000
SEED, BOOT, ORIGINS = 42, 1000, 10
CUTOFFS = (15, 20, 30, 40, 60)  # km


def standard_ranks(values, use):
    """Ranks with mean 0 and variance 1 inside the mask, and 0 outside."""
    out, r = np.zeros(use.shape), rankdata(values[use])
    out[use] = (r - r.mean()) / r.std()
    return out


def correlogram(x, y, use, step=0.5, top=60):
    """Autocorrelation of two maps by distance. Every pair of cells is used, through the fast Fourier transform."""
    size = [next_fast_len(2 * s) for s in use.shape]
    auto = lambda f: irfft2(np.abs(rfft2(f, size)) ** 2, size)
    row, col = (np.fft.fftfreq(s) * s for s in size)
    lag = np.hypot(row[:, None], col[None]) * KM
    pairs = np.round(auto(use.astype(float)))
    band = np.minimum((lag / step).astype(int), int(top / step))
    total = lambda a: np.bincount(band.ravel(), a.ravel())[: int(top / step)]
    n, cx, cy = total(pairs), total(auto(x)), total(auto(y))
    near = (lag > 0) & (lag < 1.5 * KM)  # the eight neighbours
    moran = [float(auto(f)[near].sum() / pairs[near].sum()) for f in (x, y)]
    return pd.DataFrame(dict(from_km=np.arange(len(n)) * step, to_km=np.arange(1, len(n) + 1) * step, pairs=n, need=cx / n, distance=cy / n)), moran


def effective_size(table, cells, cutoff):
    """Clifford, Richardson and Hemon (1989): the number of independent cells that would carry the same information."""
    t = table[table.to_km <= cutoff]
    return cells**2 / float((t.pairs * t.need * t.distance).sum())


def block_bootstrap(columns, statistic, use, km, rng):
    """95% interval when whole squares of land are resampled. Averaged over random origins of the grid."""
    row, col = np.nonzero(use)
    size, limits, blocks = km / KM, [], []
    for _ in range(ORIGINS):
        a, b = rng.uniform(0, size, 2)
        block = np.unique(((row + a) // size).astype(int) * 10_000 + ((col + b) // size).astype(int), return_inverse=True)[1]
        sums = np.stack([np.bincount(block, c) for c in columns], 1)
        n = len(sums)
        limits.append(np.quantile(statistic(rng.multinomial(n, np.full(n, 1 / n), BOOT) @ sums), [0.025, 0.975]))
        blocks.append(n)
    return (*np.mean(limits, 0), float(np.mean(blocks)))


def correlation(s):
    n, x, y, xy, xx, yy = s.T
    return (xy / n - x * y / n**2) / np.sqrt((xx / n - (x / n) ** 2) * (yy / n - (y / n) ** 2))


def main():
    OUT.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    classes, need = (np.array(Image.open(RES / f"maps/{f}.png")).astype(int) for f in ("classes", "need"))
    distance = distance_transform_edt(classes != 6) * KM
    land = np.isin(classes, [2, 3, 4, 5]) & (need <= 100)  # land that could be restored
    use = land & (distance < 10)

    # 1. Spatial autocorrelation and effective sample size
    x, y = standard_ranks(need, use), standard_ranks(distance, use)
    cells, rho = int(use.sum()), float((x * y).sum() / use.sum())
    table, moran = correlogram(x, y, use)
    table.round(4).to_csv(OUT / "correlogram.csv", index=False)
    sizes = {c: effective_size(table, cells, c) for c in CUTOFFS}
    se = lambda n: 1 / np.sqrt(n - 1)
    report = dict(cells=cells, spearman=rho, moran_need=moran[0], moran_distance=moran[1], effective_size={str(k): round(v) for k, v in sizes.items()},
                  interval_if_independent=[rho - 1.96 * se(cells), rho + 1.96 * se(cells)],
                  interval_effective=[rho - 1.96 * se(sizes[30]), rho + 1.96 * se(sizes[30])])

    # 2. Does the answer depend on the size of the blocks?
    a, b = x[use], y[use]
    high, near = np.isin(classes, [3, 5])[land], np.isin(classes, [4, 5])[land]
    ratio = lambda s: s[:, 3] * s[:, 0] / (s[:, 1] * s[:, 2])
    ones, rows = np.ones(land.sum()), []
    observed = float(ratio(np.array([[ones.sum(), high.sum(), near.sum(), (high & near).sum()]], float))[0])
    for km in (2, 5, 10, 20, 30, 40):
        low, up, n = block_bootstrap([np.ones(cells), a, b, a * b, a * a, b * b], correlation, use, km, rng)
        rows.append(dict(measure="spearman", block_km=km, blocks=round(n), estimate=rho, low=low, high=up))
        low, up, n = block_bootstrap([ones, high, near, high & near], ratio, land, km, rng)
        rows.append(dict(measure="observed_over_expected", block_km=km, blocks=round(n), estimate=observed, low=low, high=up))
    blocks = pd.DataFrame(rows).sort_values(["measure", "block_km"])
    blocks.round(4).to_csv(OUT / "block_size.csv", index=False)

    # 3. Second opinion on the Sobol indices: squared standardised regression coefficients
    maps = pd.read_csv(RES / "deeper/A_maps.csv")
    X = maps.iloc[:, :4].assign(patch_ha=np.log(maps.patch_ha))
    X, f = (X - X.mean()) / X.std(), (maps.priority_km2 - maps.priority_km2.mean()) / maps.priority_km2.std()
    beta = np.linalg.lstsq(X, f, rcond=None)[0]
    report["regression"] = dict(squared_coefficients=dict(zip(X, np.round(beta**2, 3).tolist())), r2=float(1 - ((f - X @ beta) ** 2).sum() / (f**2).sum()))

    # 4. Species model: the areas are the sample, not the 25 scores
    auc = pd.read_csv(RES / "deeper/F_species_auc_by_block.csv")
    report["species"] = {}
    for climate, part in auc.groupby("climate"):
        m = part.groupby("block").auc.mean()
        error = m.std(ddof=1) / np.sqrt(len(m))
        half = student.ppf(0.975, len(m) - 1) * error
        report["species"][climate] = dict(areas=len(m), mean=float(m.mean()), se=float(error), low=float(max(0, m.mean() - half)), high=float(min(1, m.mean() + half)))
    (OUT / "statistics.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=1)); print(blocks.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
