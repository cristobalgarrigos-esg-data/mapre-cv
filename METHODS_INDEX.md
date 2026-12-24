# Priority index: definitions

Written on 24 December 2026, before this index was calculated or mapped. The July 2026 index and some checks on it had already been seen, so this is a fixed plan, not a blind one. Any later change is listed at the end.

## The question

Which degraded land has healthy nature close by that could help it recover?

The July index added five indicators into one number. Two of them (degradation and habitat quality) were built from the same data with opposite signs and largely cancelled out, and Natura 2000 entered twice. This version keeps two separate axes.

## Which cells count

- Grid: 100 m cells, EPSG:25830, Valencian Community.
- Left out: permanent water and built-up land (WorldCover classes 80 and 50). Built-up land is degraded, but it is not a candidate for ecological restoration.
- Every cell uses the same indicators. A cell with any indicator missing is marked "no data" and gets no score.

## Axis 1: Need

How degraded is the cell, and how much human pressure is it under?

- **Degradation**: the July indicator I1, from the land cover of the cell and its vegetation greenness (NDVI).
- **Pressure**: the July indicator I2, from population and distance to roads.

Each is turned into a percentile rank from 0 to 1 among eligible cells, so that both really weigh the same. Need is their average (0.5 and 0.5).

## Axis 2: Opportunity

How far is the nearest healthy nature?

- **Healthy nature**: land inside Natura 2000 with natural cover (WorldCover 10, 20, 30, 90 or 95), in patches of at least 100 ha.
- Opportunity falls in a straight line from 1 at 0 m to 0 at 5 km.

Natura 2000 enters once. Land cover plays a part in both axes, but in different ways: Need looks at the cell itself, Opportunity at the land around it. The correlation between the axes is reported.

## Priority

- **High need**: the top third of Need among eligible cells.
- **High opportunity**: healthy nature within 1 km (Opportunity of 0.8 or more).
- **Priority**: both at once.

For ranking inside the priority class, the score is the square root of Need x Opportunity, so a high value on one axis cannot make up for a very low value on the other.

## Biodiversity model

The random forest enters the index only if its spatial validation reaches an AUC of at least 0.70. Otherwise it stays out and is reported as information only. The random-split AUC is never used as a measure of performance.

## Sensitivity, decided in advance

| Choice | Base | Alternatives |
|---|---|---|
| Weight of degradation in Need | 0.50 | 0.25, 0.75 |
| Share of cells with high need | 33% | 25%, 40% |
| Distance for high opportunity | 1 km | 0.5 km, 2 km |
| Minimum patch of healthy nature | 100 ha | 25 ha, 500 ha |
| Healthy nature | natural cover inside Natura 2000 | natural cover anywhere; all of Natura 2000 |

For each one: area with priority, and how much of it overlaps with the base result.

## Changes after seeing the result

**1. Healthy nature is no longer a candidate (24 December 2026).** In the first run, 945 of the 2,119 km2 of priority land (45%) also counted as healthy nature. The same cell was both the place to restore and the source of its recovery, and its distance to healthy nature was zero by definition. Those cells are now left out of the priority class. Everything else (ranks, weights, thresholds) is as first written. The first result is kept in `results/v1_as_first_written/`.

**2. The biodiversity model stays out, although it passed the limit (24 December 2026).** With CHELSA climate, the mean spatial AUC over five draws of pseudo-absences was 0.72, just above the 0.70 set in advance. It is still left out, for three reasons: one of the five draws fell to 0.64; only 5 of the 16 spatial blocks could be scored, with 22 usable records; and the plan did not say how the model would enter the index, so any rule written now would be chosen after seeing the map. This departs from the plan. The scores are in `results/species_model_check.csv`.
