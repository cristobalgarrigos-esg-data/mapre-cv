# MAPRE-CV: where to restore nature first

**Which degraded land in the Valencian Community has healthy nature close by that could help it recover?**

<picture>
  <source media="(max-width: 600px)" srcset="figures/slide-mobile.webp">
  <img src="figures/slide.webp" width="100%" alt="One-slide summary. 1,174 km² of degraded land sit within 1 km of healthy nature: 8% of the land that could be restored, 26% of it inside Natura 2000. Need covers 6,394 km², opportunity 2,837 km² and priority, where both overlap, 1,174 km². Overlap with this map when one choice changes: patch size 94–96%, need cut-off 73–84%, weights 71%, distance 57–60%, any natural cover counted as healthy 18%. Use it to shortlist sites, then check them in the field.">
</picture>

![Map of priority land for restoration in the Valencian Community](figures/priority_map.png)

The map finds **1,174 km² of priority land**, 8% of the land that could be restored. It is a first filter for deciding where to look, not a list of sites ready for a project. This is a pilot and has not been validated in the field.

By Cristóbal Garrigós.

## How it works

Each 100 m cell gets two separate scores:

- **Need:** how degraded the cell is, and how much pressure it gets from people and roads.
- **Opportunity:** how close it is to healthy nature, meaning natural cover inside Natura 2000 in patches of at least 100 ha.

Priority land is in the top third for need and has healthy nature within 1 km. Counting only land that could be restored, 6,394 km² have high need and 2,837 km² have healthy nature within 1 km. Priority land is where both overlap. Water, built-up land and the healthy nature itself are not candidates. The definitions were written before the map was made. Two later decisions are listed in [METHODS_INDEX.md](METHODS_INDEX.md).

## What changed from the first version

The first version, from July 2026, added five indicators into one number. Checking it showed three problems:

| Problem | Effect | Now |
|---|---|---|
| Climate data were missing for about 2,950 km², mostly in the west, and those cells were scored with four indicators instead of five | 63% of that area came out as top priority, against 19% elsewhere | Every cell uses the same indicators |
| Degradation and habitat quality came from the same data with opposite signs | They largely cancelled out, so the index hardly rose with degradation (rank correlation 0.14) | Need is kept apart from opportunity |
| Natura 2000 was counted twice | 65% of top priority fell inside protected areas, which cover 36% of the territory | It counts once |

Of the new priority land, 26% is inside Natura 2000.

## How solid is it?

![Overlap with the base map when one choice changes](figures/sensitivity.png)

Changing the patch size hardly matters. Changing the weights or the need threshold keeps most of the map. **The definition of healthy nature matters most:** if any natural cover counted, inside or outside Natura 2000, the two maps would share only 18% of their combined area. That is a choice to agree with whoever uses the map.

### The species model

The July index also used a random forest that predicts where threatened species could live. It is not part of the new index. Tested on areas it had not seen, and repeated with five sets of random background points, it scored a mean AUC of 0.61 with the original climate data (WorldClim 2.1) and 0.72 with CHELSA (0.5 is chance, 1 is perfect). The two are not a strict comparison, because CHELSA also recovers four records that had no climate data. With only 22 usable records, results swing widely between areas.

## Limits

- Need is measured from land cover, greenness on one date (10 July 2026), population and roads. It does not see soil, water quality or fire history.
- Land cover plays a part in both scores: the cell itself in need, its surroundings in opportunity.
- Sparse natural vegetation in dry areas can look degraded in summer.
- Nothing has been checked in the field, and land ownership and cost are not included.

## Run it

Python 3.12, Windows. From this folder:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock.txt
.venv\Scripts\python scripts\priority_index.py <folder with the processed layers>
.venv\Scripts\python scripts\figures.py
```

The processed layers are not included. They come from the public sources below.

## Data

| Layer | Source | Licence |
|---|---|---|
| Land cover 2021 | ESA WorldCover v200 | CC BY 4.0 |
| Population 2025 | GHSL-POP R2023A, European Commission JRC | CC BY 4.0 |
| Greenness (NDVI), 10 July 2026 | Contains modified Copernicus Sentinel data 2026 | Free and open |
| Protected areas | Natura 2000, MITECO | Open data, cite source |
| Roads and boundary | © OpenStreetMap contributors | ODbL |
| Elevation (species model) | MDT25, IGN Spain | CC BY 4.0 |
| Climate 1981-2010 (species model) | [CHELSA V2.1](https://doi.org/10.16904/envidat.228.v2.1), Karger et al. 2017, [Scientific Data 4, 170122](https://doi.org/10.1038/sdata.2017.122) | CC0 |
| Species records (species model) | GBIF.org occurrence records, 2026 | Set by each data publisher |

Records of threatened species and the training table are not published here, because precise locations could put those species at risk. The priority map does not use them. The DOI of the original GBIF download was not kept, so the species model cannot be repeated exactly from public data.

## Checking the July version

The July steps were run again from the original inputs. All five input layers and the four indicators that do not use the model came out identical, cell by cell. The species model did not: its values differ by 0.05 on average (0.29 at most), and 9% of cells change priority class in the July map. This does not affect the new map, which does not use the model. The training table is identical, so the likely cause is the software: July used scikit-learn 1.8.0 and this run used 1.10.0. That was not tested by going back to the old version.
