# Run it, data and checks

[Back to the story](../README.md)

## Run it

Python 3.12, Windows. From the root of the repository:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock.txt
.venv\Scripts\python scripts\priority_index.py <folder with the processed layers>
.venv\Scripts\python scripts\figures.py
```

The processed layers are not included. They come from the public sources below.

### Robustness, distance and zoom analyses

Run these after `priority_index.py`. The plan, written before the results, is in [METHODS_INDEX.md](../METHODS_INDEX.md).

```
.venv\Scripts\python scripts\deeper_analysis.py <folder with the processed layers>
.venv\Scripts\python scripts\export_maps.py
```

The first script draws the 1,024 maps and takes several minutes. Tables go to `results/deeper/`, maps to `results/deeper/png/`.

### Story figures

The sources are in `figures/story/source/`, with the exported maps in `d/`. Colouring the maps again needs only Python. Drawing the figures also needs Node.js and Chrome.

```
cd figures\story\source
..\..\..\.venv\Scripts\python maps.py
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

The figures use the [Inter](https://github.com/rsms/inter) typeface, under the [SIL Open Font License 1.1](../figures/story/source/OFL.txt).

## Checking the July version

The July steps were run again from the original inputs. All five input layers and the four indicators that do not use the model came out identical, cell by cell. The species model did not: its values differ by 0.05 on average (0.29 at most), and 9% of cells change priority class in the July map. This does not affect the new map, which does not use the model. The training table is identical, so the likely cause is the software: July used scikit-learn 1.8.0 and this run used 1.10.0. That was not tested by going back to the old version.
