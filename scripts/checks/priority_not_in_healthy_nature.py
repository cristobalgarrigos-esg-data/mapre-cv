"""Priority land must never be healthy nature itself. Expected now: 0 km2. In the first run it was 945 of 2,119 km2 (docs/METHODS.md).

Usage: python scripts/checks/priority_not_in_healthy_nature.py <folder with the processed layers>
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, rasterio, geopandas as gpd
from rasterio.features import rasterize
from common import read, distance_to_patches, NATURAL
b = Path(sys.argv[1]); r = Path(__file__).resolve().parents[2] / "results"
wc, p = read(b / "01_datos_procesados/recortados/worldcover_25830_100m.tif")
g = [x for f in ("zec", "zepa") for x in gpd.read_file(b / f"01_datos_procesados/reproyectados/{f}_25830.gpkg").geometry]
n = rasterize(((x, 1) for x in g), out_shape=wc.shape, transform=p["transform"], dtype="uint8").astype(bool)
_, src = distance_to_patches(np.isin(wc, NATURAL) & n, 100, 100.0)
c = rasterio.open(r / "classes.tif").read(1) == 5
print("priority km2", c.sum() / 100, "of which itself healthy nature km2", (c & src).sum() / 100, "pct", 100 * (c & src).sum() / c.sum())
