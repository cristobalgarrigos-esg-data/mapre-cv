"""Indexed PNG maps from results/, all with the same extent and pixel size, and no smoothing.

Usage: python scripts/03_export_maps.py   (after 01 and 02)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from PIL import Image

R = Path(__file__).resolve().parents[1]
O = R / "results/deeper"; P = R / "results/maps"; P.mkdir(exist_ok=True)
HEIGHT = 1800
GREY = {i: (i * 2 + 20,) * 3 for i in range(101)}
CLASSES = {0: ("outside or water", (255, 255, 255)), 1: ("built-up", (120, 126, 123)), 2: ("neither", (226, 228, 226)), 3: ("high need only", (244, 190, 120)),
           4: ("near healthy nature only", (170, 205, 185)), 5: ("priority", (138, 58, 178)), 6: ("healthy nature", (20, 90, 66))}
YESNO = {0: ("outside", (255, 255, 255)), 1: ("no", (220, 222, 220)), 2: ("yes", (138, 58, 178))}


def save(a, colours, name):
    im = Image.fromarray(a.astype("uint8"), "P")
    pal = np.full((256, 3), 255, "uint8")
    for k, c in colours.items(): pal[k] = c
    im.putpalette(pal.ravel().tolist()); im.save(P / name, optimize=True)


def main():
    with rasterio.open(R / "results/classes.tif") as f:
        cls, T, B = f.read(1), f.transform, f.bounds
    rob = rasterio.open(O / "robustness.tif").read(1)
    need = rasterio.open(R / "results/need.tif").read(1)
    need = np.where(np.isfinite(need), np.round(100 * np.nan_to_num(need)), 255)
    z = np.load(O / "export_layers.npz")
    region = cls > 0
    for a in (rob, need): a[(a == 255) & region] = 254  # inside the region but not scored: built-up land
    yes = lambda m: np.where(m, 2, np.where(region, 1, 0))
    c = {k: v[1] for k, v in CLASSES.items()}; y = {k: v[1] for k, v in YESNO.items()}; g = GREY | {254: (150, 120, 100), 255: (255, 255, 255)}
    layers = dict(classes=(cls, c), robustness=(rob, g), july_top=(yes(z["july"]), y), no_climate=(yes(z["gap"]), y), need=(need, g))
    h, w = cls.shape; W = round(w * HEIGHT / h)
    ri, ci = (np.arange(HEIGHT) + .5) * h // HEIGHT, (np.arange(W) + .5) * w // W   # nearest neighbour
    for n, (a, pal) in layers.items(): save(a[np.ix_(ri.astype(int), ci.astype(int))], pal, f"{n}.png")
    zones = []
    for _, q in pd.read_csv(O / "D_zones.csv").iterrows():
        s = np.s_[int(q.row0):int(q.row0) + 150, int(q.col0):int(q.col0) + 150]; i = int(q.zone)
        save(cls[s], c, f"zone{i}_classes.png"); save(rob[s], g, f"zone{i}_robustness.png")
        zones.append(dict(zone=i, west=q.west, north=q.north, east=q.west + 15000, south=q.north - 15000, metres_per_pixel=100, pixels=150))
    (P / "maps.json").write_text(json.dumps(dict(crs="EPSG:25830", extent=dict(west=B.left, south=B.bottom, east=B.right, north=B.top), pixels=[W, HEIGHT], metres_per_pixel=(B.right - B.left) / W,
        classes={k: dict(label=v[0], rgb=v[1]) for k, v in CLASSES.items()}, yes_no={k: v[0] for k, v in YESNO.items()}, percent_maps="robustness and need: pixel value is 0 to 100, 254 is built-up land (not scored), 255 is outside the region or water", zones=zones), indent=1))


main()
