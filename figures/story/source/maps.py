"""Prepare the inputs of figs.html from results/: the maps in black, greys and one ice blue, and data.js.

Run from any folder: python figures/story/source/maps.py
Only the contour lines are smoothed. The map cells are drawn as they are.
"""
import json
from pathlib import Path
import contourpy
import numpy as np
import pandas as pd
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

HERE = Path(__file__).resolve().parent
RES = HERE.parents[2] / "results"
WIDTH = 940  # the sea to the east is cropped
KM = 0.18252895752895753  # size of one pixel of the maps
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
CLEAR = (0, 0, 0, 0)
LAND, BUILT, NEAR, HEALTHY, MARK, ACCENT = "#1b1f23", "#2e3338", "#343a40", "#4d555c", "#8b939a", "#a9d3e0"
BRIGHT = "#c3c9cd"

read = lambda name, crop=WIDTH: np.array(Image.open(RES / f"maps/{name}.png"))[:, :crop]


def paint(values, target, colours):
    table = np.zeros((256, 4), "uint8")
    for value, colour in colours.items():
        table[value] = colour if isinstance(colour, tuple) else rgb(colour)
    Image.fromarray(table[values]).save(HERE / f"{target}.png")


classes, july, gap, robust = read("classes"), read("july_top"), read("no_climate"), read("robustness")
paint(classes, "m_now", {1: BUILT, 2: LAND, 3: LAND, 4: LAND, 5: ACCENT, 6: HEALTHY})

# Before and after: ice blue is always the strip without climate data
inside = gap == 2
paint(np.where(july == 0, 0, np.where(july == 2, np.where(inside, 3, 2), 1)), "m_july", {1: LAND, 2: BRIGHT, 3: ACCENT})
paint(gap, "m_gap", {1: LAND, 2: ACCENT})
top = classes == 5
paint(np.where(classes == 0, 0, np.where(top, np.where(inside, 3, 2), 1)), "m_after", {1: LAND, 2: BRIGHT, 3: ACCENT})

# Robustness: brighter grey is more often, ice blue is 90% or more
steps = {**{i: LAND for i in range(0, 10)}, **{i: "#363c42" for i in range(10, 40)}, **{i: "#626a71" for i in range(40, 70)},
         **{i: MARK for i in range(70, 90)}, **{i: ACCENT for i in range(90, 101)}, 254: BUILT}
paint(robust, "m_rob", steps)

for z in "123":
    paint(read(f"zone{z}_classes", 150), f"m_z{z}", {0: "#070809", 1: LAND, 2: LAND, 3: MARK, 4: NEAR, 5: ACCENT, 6: HEALTHY})

# Contour lines: distance to healthy nature, every 2 km
land = classes > 0
distance = distance_transform_edt(classes != 6) * KM
weight = gaussian_filter(land.astype(float), 2)
smooth = np.where(land, gaussian_filter(np.where(land, distance, 0), 2) / np.maximum(weight, 1e-6), np.nan)
lines = {}
for level in range(2, int(np.nanmax(smooth)) + 1, 2):
    found = contourpy.contour_generator(z=np.ma.masked_invalid(smooth)).lines(level)
    lines[level] = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in line[::2]) for line in found if len(line) > 24)
print("Farthest land from healthy nature on this map:", round(float(np.nanmax(distance[land])), 1), "km")

table = lambda name: pd.read_csv(RES / f"deeper/{name}.csv")
data = dict(
    A=table("A_maps").priority_km2.tolist(),  # area of each of the 1,024 maps
    B=table("B_main")[["from_km", "to_km", "pct_high_need", "pct_low", "pct_high"]].values.tolist(),  # need by distance
    C=table("C_need_by_distance_km2").iloc[:, 1:].values.tolist(),  # need (rows) by distance (columns)
    F=table("F_species_auc_by_block")[["climate", "block", "auc"]].values.tolist(),  # species model
    S=table("A_sobol")[["choice", "total"]].values.tolist(),  # what moves the total
    Z=table("D_zones")[["zone", "robust_km2"]].values.tolist(),  # the three squares
    L=lines,
    M=pd.read_csv(RES / "deeper/A_maps.csv")[["distance_km", "priority_km2"]].values.tolist(),  # distance and area of each map
    O=pd.read_csv(RES / "deeper/A_sobol.csv").iloc[:, :].values.tolist(),  # both Sobol indices with intervals
    R=pd.read_csv(RES / "statistics/correlogram.csv")[["to_km", "need", "distance"]].values.tolist(),  # autocorrelation
    K=pd.read_csv(RES / "statistics/block_size.csv").query("measure == 'spearman'")[["block_km", "low", "high"]].values.tolist(),
    X=json.loads((RES / "statistics/statistics.json").read_text()),
)
(HERE / "data.js").write_text("const D=" + json.dumps(data) + ";\n", encoding="utf-8")
