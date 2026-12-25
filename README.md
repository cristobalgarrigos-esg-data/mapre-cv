<picture>
  <source media="(max-width: 600px)" srcset="figures/story/hero-mobile.webp">
  <img src="figures/story/hero.webp" width="100%" alt="Where should nature be restored first? A map of the Valencian Community, redrawn 1,024 times to see what holds.">
</picture>

EU countries have to restore damaged nature, and nobody can restore everything at once. **So where do you start?** This project answers that for the Valencian Community, with open data and 100 m map cells. Then it tries to prove its own answer wrong.

**In short**

- **1,174 km²** of damaged or pressured land has healthy nature within 1 km. That is 8% of the land that could be restored.
- **501 km²** of it stays on the map in at least 90% of 1,024 versions with different rules. Start there.
- It is a pilot. It tells you where to look first, and nobody has checked it in the field yet.

## 1. The first answer was wrong

My first map, in July 2026, added five indicators into one number. The west of the region lit up as urgent. The edges were suspiciously straight.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/before-mobile.webp">
  <img src="figures/story/before.webp" width="100%" alt="Three maps: the July map, the area without climate data, and the new map. In July, 63% of the area without climate data came out in the top class, against 19% elsewhere. Now it is 6% against 5%.">
</picture>

The climate data did not reach that strip, so one indicator was missing there and the other four pushed the score up. Checking it uncovered two more problems. Two indicators came from the same data with opposite signs and largely cancelled out, and Natura 2000 counted twice.

## 2. A better question

One number was hiding two different questions, so I split them:

- **Need:** how damaged is this land, and how much pressure do people and roads put on it?
- **Opportunity:** is there healthy nature close enough to help it recover?

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/quad-mobile.webp">
  <img src="figures/story/quad.webp" width="100%" alt="Land that could be restored, by need and distance to healthy nature. High need covers 6,394 km², healthy nature within 1 km covers 2,837 km², and both together cover 1,174 km².">
</picture>

Land is a priority only when both answers are yes. A very high score on one cannot make up for the other.

## 3. The answer

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/map-mobile.webp">
  <img src="figures/story/map.webp" width="100%" alt="Map of the Valencian Community with 1,174 km² of priority land around the edges of healthy nature. It is 8% of the land that could be restored, and 26% of it is inside Natura 2000.">
</picture>

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/zooms-mobile.webp">
  <img src="figures/story/zooms.webp" width="100%" alt="Three 15 km squares with the most robust priority land: Petrer, Castalla and Sax; Alpuente and Titaguas; Orihuela and Pilar de la Horadada.">
</picture>

## 4. Would it survive a sceptic?

Every map like this depends on choices. How close is close? How damaged is damaged? I changed the four numerical choices at the same time, 1,024 times, and counted how often each cell stayed a priority.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/robust-mobile.webp">
  <img src="figures/story/robust.webp" width="100%" alt="Robustness map. 501 km² are priority land in at least 90% of 1,024 versions. The total ranges from 639 to 2,145 km² in 95% of them. Distance explains 82% of the variation.">
</picture>

The total moves a lot, from 639 to 2,145 km². A core of 501 km² holds. **The definition of healthy nature matters even more.** If any natural cover counted, inside or outside Natura 2000, the typical overlap with this map would fall to 16%. That is a decision to agree with whoever uses it.

## 5. What the data did not say

It would be a neat story if the damaged land sat right next to healthy nature. I tested it.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/gradient-mobile.webp">
  <img src="figures/story/gradient.webp" width="100%" alt="Share of land with high need by distance to healthy nature. It goes from 44% in the first 500 metres to 39% and then up to 55% beyond 8 km. Spearman correlation 0.08, 95% interval 0.03 to 0.13.">
</picture>

It does not. There is slightly less priority land than chance would give: 0.93 times what you would expect if need and closeness were unrelated (95% interval 0.87 to 0.99). That small gap does not survive a [harder test](#3-neighbouring-cells-are-not-independent), so I do not claim it. The map shows where the two meet, not that one causes the other.

## 6. What I left out

The first version also used a machine learning model to predict where threatened species could live. Its average looked acceptable. The detail did not.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/species-mobile.webp">
  <img src="figures/story/species.webp" width="100%" alt="Species model AUC by area and repeat. The mean is 0.61 with WorldClim and 0.72 with CHELSA, but single areas range from 0.02 to 1.">
</picture>

With 22 usable records, it was excellent in some areas and worse than chance in others. It narrowly passed the limit I had set, and I still left it out.

## The statistics behind it

| Question | Method | Result |
|---|---|---|
| Which land comes first? | Percentile ranks and two thresholds that cannot make up for each other | 1,174 km² |
| Which of my choices matters? | Variance-based sensitivity analysis (Sobol indices) | Distance, 82% |
| How much do 399,422 cells really tell? | Spatial autocorrelation and effective sample size | As much as about 560 |
| Is damaged land closer to healthy nature? | Spearman correlation with a spatial block bootstrap | 0.08, negligible |
| Can the species model be trusted? | Spatial cross-validation, AUC with a t interval over areas | No: 0.43 to 1 |

### 1. The index: two conditions, not a sum

Degradation and pressure have different units, so each one becomes a percentile rank between 0 and 1. A rank keeps the order and ignores outliers. For cell $i$, with weight $w = 0.5$:

```math
N_i = w\,R(\text{degradation}_i) + (1-w)\,R(\text{pressure}_i)
```

A cell is a priority when need is in the top third and healthy nature is within 1 km:

```math
P_i = \mathbf{1}\left[N_i \ge q_{2/3}\right]\cdot\mathbf{1}\left[d_i \le 1\ \text{km}\right]
```

The product matters. In a sum, a very high need could hide the absence of healthy nature. Here one zero is enough to leave a cell out.

### 2. Which choice moves the result?

Changing one choice at a time misses what happens when several change together. So I treat the area $Y$ as a function of the four choices $X_1,\dots,X_4$, and split its variance. The **first-order** index is the share explained by one choice alone. The **total** index adds all its interactions:

```math
S_k = \frac{\mathrm{Var}\left(\mathrm{E}[Y \mid X_k]\right)}{\mathrm{Var}(Y)} \qquad\qquad S_{Tk} = \frac{\mathrm{E}\left[\mathrm{Var}(Y \mid X_{-k})\right]}{\mathrm{Var}(Y)}
```

With two independent samples $A$ and $B$ of $n = 512$ settings, and $A_B^{(k)}$ equal to $A$ except for column $k$, which comes from $B$, the estimators are those of Saltelli (2010) and Jansen (1999):

```math
\hat S_k = \frac{\frac{1}{n}\sum_j f(B)_j\left[f(A_B^{(k)})_j - f(A)_j\right]}{\hat V} \qquad \hat S_{Tk} = \frac{\frac{1}{2n}\sum_j \left[f(A)_j - f(A_B^{(k)})_j\right]^2}{\hat V}
```

The settings come from a Sobol sequence, which fills the space more evenly than random numbers.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/sensitivity-mobile.webp">
  <img src="figures/story/sensitivity.webp" width="100%" alt="Priority area in 1,024 maps against the distance that counts as close, which explains most of the variation, and the Sobol indices of the four choices with 95% intervals.">
</picture>

| Choice | First-order (95% interval) | Total (95% interval) | Squared regression coefficient |
|---|---|---|---|
| Distance | 0.82 (0.43 to 1.19) | 0.82 (0.74 to 0.91) | 0.81 |
| Need cut-off | 0.15 (-0.02 to 0.32) | 0.17 (0.15 to 0.20) | 0.16 |
| Weights | 0.01 (-0.04 to 0.05) | 0.01 (0.01 to 0.01) | 0.01 |
| Patch size | 0.01 (-0.03 to 0.05) | 0.01 (0.01 to 0.01) | 0.01 |

**Reading:** the first-order indices add up to 0.985, so the choices barely interact. Their intervals are wide, because that estimator is noisy with 512 settings. Some even leave the possible range of 0 to 1. The last column is a second opinion with a different method: a linear regression on the 1,024 maps, with an R² of 0.984. It gives the same order and almost the same numbers.

### 3. Neighbouring cells are not independent

The usual formula for a confidence interval assumes that every cell brings new information. On a map that is false. Moran's I measures how much a cell looks like its neighbours, from about 0 (not at all) to 1:

```math
I = \frac{n}{\sum_{i \ne j} w_{ij}}\cdot\frac{\sum_{i \ne j} w_{ij}\,(x_i-\bar x)(x_j-\bar x)}{\sum_i (x_i-\bar x)^2}
```

For the ranks of need it is 0.65, and for distance 0.95. With the autocorrelation of both maps, $\rho_x$ and $\rho_y$, I estimated how many independent cells would carry the same information about their correlation (Clifford, Richardson and Hémon, 1989), adding up pairs of cells up to 30 km apart:

```math
n_{\text{eff}} = \frac{n^2}{\sum_{i}\sum_{j}\rho_x(d_{ij})\,\rho_y(d_{ij})}
```

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/independence-mobile.webp">
  <img src="figures/story/independence.webp" width="100%" alt="Correlation between two cells by distance, and the 95% interval of the link between need and distance: tiny if cells are treated as independent, and up to 27 times wider with the effective sample size of 564.">
</picture>

This changes the interval, not the correlation. My plan was to resample 10 km blocks of land instead of single cells. Need is still slightly correlated beyond 10 km, so I checked other sizes:

| Blocks | How many | Need and distance: Spearman, 95% interval | Priority land against chance: ratio, 95% interval |
|---|---|---|---|
| 2 km | 5,097 | 0.08 (0.06 to 0.10) | 0.93 (0.90 to 0.96) |
| 5 km | 1,013 | 0.08 (0.04 to 0.12) | 0.93 (0.88 to 0.98) |
| 10 km (planned) | 295 | 0.08 (0.03 to 0.13) | 0.93 (0.86 to 0.99) |
| 20 km | 90 | 0.08 (0.01 to 0.14) | 0.93 (0.85 to 1.02) |
| 30 km | 48 | 0.08 (0.01 to 0.15) | 0.93 (0.85 to 1.02) |
| 40 km | 30 | 0.08 (0.01 to 0.14) | 0.93 (0.85 to 1.03) |

**Reading:** the correlation stays small, but the widest interval, the one from the effective size, goes from 0 to 0.16. A weak link cannot be ruled out. The ratio of 0.93 looked different from 1 with the blocks I had planned, and stops being so from 20 km. I trust the wider blocks more, so I do not claim that priority land is rarer than chance. I ran this check after seeing the main result, and the plan had not foreseen it.

### 4. An average of 0.72 with only five areas

The AUC is the probability that the model gives a higher score to a place where the species was recorded than to a random background point:

```math
\mathrm{AUC} = P\left(s_{+} > s_{-}\right) + \tfrac{1}{2}P\left(s_{+} = s_{-}\right)
```

To test the model where it had seen nothing, whole areas are left out of the training. That gives 25 scores with CHELSA climate, but the five repeats in one area share the same records. The sample is the $m = 5$ areas, not the 25 scores:

```math
\overline{\mathrm{AUC}} \pm t_{0.975,\,m-1}\,\frac{s}{\sqrt{m}} = 0.72 \pm 2.78 \times 0.104
```

**Reading:** the interval goes from 0.43 to 1 (cut at 1, the highest possible AUC), so it includes 0.5, which is pure chance. Passing the 0.70 limit says very little with so few areas. With WorldClim the mean is 0.61, from four areas, and the interval is even wider.

### Check these numbers

`python scripts/06_statistics.py` repeats parts 3 and 4 and the regression in one or two minutes, only with files from this repository. It uses the reduced maps, with 183 m cells. With 10 km blocks its intervals are within 0.01 of those of the full 100 m map, which are the ones quoted in section 5. The Sobol indices come from [script 02](scripts/02_robustness_and_distance.py), which needs the original layers.

## Before you use it

- Need comes from land cover, one satellite date (10 July 2026), population and roads. It does not see soil, water quality or fire history, and dry vegetation can look damaged in summer.
- Part of the pattern follows roads, because distance to roads is part of need.
- Natura 2000 stops at the regional border in this data, so healthy nature next door is missing.
- Robust means the result depends little on my choices. It does not mean restoration will work there.
- Land ownership and cost are not included.

## Look inside

- [Method, and every decision changed after seeing a result](docs/METHODS.md)
- [Explore the results in a notebook](notebooks/01_explore_the_results.ipynb)
- [Run it yourself, data sources and licences](docs/REPRODUCE.md)
- [Licence: MIT for the code](LICENSE)

Built with Python: rasterio, GeoPandas, SciPy and scikit-learn.

**References:** Clifford, Richardson and Hémon (1989), *Biometrics* 45. Jansen (1999), *Computer Physics Communications* 117. Saltelli et al. (2010), *Computer Physics Communications* 181.

By Cristóbal Garrigós · [Profile](https://github.com/cristobalgarrigos-esg-data) · [LinkedIn](https://www.linkedin.com/in/cristobalgarrigos)
