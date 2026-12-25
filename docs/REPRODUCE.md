# Run it, data and licences

[Back to the story](../README.md)

## Where things are

| Folder | What is inside |
|---|---|
| [`notebooks/`](../notebooks) | Start here: the main results, redrawn with short code |
| [`scripts/`](../scripts) | The analysis, numbered in the order it runs. `common.py` holds what they share, and `checks/` tests the July index and the new one |
| [`results/`](../results) | Summary figures and tables. `deeper/` has parts A to F of the [plan](METHODS.md), `statistics/` has the checks of script 06, `maps/` has the maps as images, and `v1_as_first_written/` keeps the result before the rule that was changed |
| [`figures/story/`](../figures/story) | The figures of the README, with the code that draws them in `source/` |
| [`docs/`](.) | The method and this page |

## Explore the results

This needs no other data. Python 3.12, Windows. From the root of the repository:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock.txt -r requirements-notebook.txt
.venv\Scripts\python -m jupyterlab notebooks
```

You can also [read the notebook on GitHub](../notebooks/01_explore_the_results.ipynb), with its charts.

## Run the analysis

`<layers>` is the folder with the processed layers. They are not included, and come from the public sources below.

| Order | Command | What it does |
|---|---|---|
| 1 | `.venv\Scripts\python scripts\01_priority_index.py <layers>` | Need, opportunity, priority and the first sensitivity test |
| 2 | `.venv\Scripts\python scripts\02_robustness_and_distance.py <layers>` | The 1,024 maps and parts A to E. Takes several minutes |
| 3 | `.venv\Scripts\python scripts\03_export_maps.py` | The maps in `results/maps/` |
| 4 | `.venv\Scripts\python scripts\04_crop_climate.py` | Species model only: crops the CHELSA climate files |
| 5 | `.venv\Scripts\python scripts\05_species_model_check.py <layers> <species records>` | Species model only: tests it in areas it has not seen |
| 6 | `.venv\Scripts\python scripts\06_statistics.py` | Autocorrelation, effective sample size, block sizes and the interval of the species model. Needs only `results/` |

To draw the README figures again, you also need Node.js and Chrome:

```
.venv\Scripts\python figures\story\source\maps.py
cd figures\story\source
npm i playwright-core
node shot.mjs
```

The figures are saved as PNG in `out/`. The WebP files in `figures/story/` were made from them.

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

Municipality names in the zoom figure come from the boundaries of the Instituto Geográfico Nacional (CC BY 4.0), through [es-atlas](https://github.com/martgnz/es-atlas).

## Licences

- **Code:** [MIT](../LICENSE). You can use and change it if you keep the copyright notice.
- **Data and maps:** not covered by the MIT licence. Each source in the table keeps its own terms. The maps use roads and the boundary from OpenStreetMap, © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright), so credit them if you reuse the maps.
- **Typefaces:** the figures use [Manrope](https://github.com/googlefonts/manrope) and [Michroma](https://github.com/googlefonts/Michroma-font), under the [SIL Open Font License 1.1](../figures/story/source/OFL.txt).

## Checking the July version

The July steps were run again from the original inputs. All five input layers and the four indicators that do not use the model came out identical, cell by cell. The species model did not: its values differ by 0.05 on average (0.29 at most), and 9% of cells change priority class in the July map. This does not affect the new map, which does not use the model. The training table is identical, so the likely cause is the software: July used scikit-learn 1.8.0 and this run used 1.10.0. That was not tested by going back to the old version.
