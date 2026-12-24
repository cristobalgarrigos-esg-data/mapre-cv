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

It does not. There is slightly less priority land than chance would give: 0.93 times what you would expect if need and closeness were unrelated (95% interval 0.87 to 0.99). The map shows where the two meet, not that one causes the other.

## 6. What I left out

The first version also used a machine learning model to predict where threatened species could live. Its average looked acceptable. The detail did not.

<picture>
  <source media="(max-width: 600px)" srcset="figures/story/species-mobile.webp">
  <img src="figures/story/species.webp" width="100%" alt="Species model AUC by area and repeat. The mean is 0.61 with WorldClim and 0.72 with CHELSA, but single areas range from 0.02 to 1.">
</picture>

With 22 usable records, it was excellent in some areas and worse than chance in others. It narrowly passed the limit I had set, and I still left it out.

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

By Cristóbal Garrigós · [Profile](https://github.com/cristobalgarrigos-esg-data) · [LinkedIn](https://www.linkedin.com/in/cristobalgarrigos)
