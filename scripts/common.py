"""Constants and functions shared by the numbered scripts."""
import numpy as np
import rasterio
from scipy.ndimage import distance_transform_edt, label
from scipy.stats import rankdata

NATURAL = [10, 20, 30, 90, 95]
WATER, BUILT = 80, 50
NAMES = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 60: "Bare or sparse", 90: "Wetland", 95: "Mangrove"}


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
