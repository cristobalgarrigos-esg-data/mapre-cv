"""Check the global CHELSA files and crop them to the study window.

Usage: python scripts/04_crop_climate.py   (needs data/chelsa/global_bio1.tif, global_bio12.tif and global_bio15.tif)
"""
from pathlib import Path
import numpy as np, rasterio
from rasterio.windows import from_bounds
D = Path(__file__).resolve().parents[1] / "data" / "chelsa"
WINDOW = (-2.2, 37.3, 1.3, 41.3)
for b in ("bio1", "bio12", "bio15"):
    with rasterio.open(D / f"global_{b}.tif") as s:
        w = from_bounds(*WINDOW, transform=s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w); t = s.window_transform(w)
        nod = np.zeros(a.shape, bool) if s.nodata is None else a == s.nodata
        v = np.where(nod, np.nan, a * s.scales[0] + s.offsets[0]).astype("float32")
        print(b, "size", s.width, s.height, s.crs, s.dtypes[0], "nodata", s.nodata, "scale", s.scales, "offset", s.offsets, "| window", v.shape, "missing", int(nod.sum()), "range", np.nanmin(v), np.nanmax(v), "tags", s.tags())
    with rasterio.open(D / f"{b}.tif", "w", driver="GTiff", width=v.shape[1], height=v.shape[0], count=1, dtype="float32", crs="EPSG:4326", transform=t, nodata=np.nan, compress="LZW") as d:
        d.write(v, 1)
