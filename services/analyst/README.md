# services/analyst (M7)

- `POST /analyze` rebuilds the niche map from every stored card, saves it (`niches`, `niche_stats`, `niche_map`) and
  returns it. A rerun replaces the previous map.
- `GET /niches` returns the stored map, 404 before the first run.

Both answer 503 without database settings (`DATABASE_URL`, or `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`,
`POSTGRES_DB`). Specification: `docs/architecture/ModuleSpecifications.md`.

## Method (choice left open by AMB-17)

| Step | Rule |
|---|---|
| Card embedding | The normalised mean of the card's chunk vectors that M6 stored (`VECTOR_STORE_URL`, default `http://qdrant:6333`). |
| Niches | Spherical k-means over those embeddings, seeded, best of 3 starts. The number of clusters is the square root of half the cards (`NICHE_COUNT` overrides it). Clusters under 10 cards are dropped. |
| Names | The card topic that is frequent inside the cluster and rare outside it, without technology words; else such a word from names and summaries. |
| Series | Cards published per month, 12 complete months plus the unfinished month of the latest fetch. |
| Trend sources | Sources with cards in at least 3 months of each 6-month half. A one-off snapshot would look like growth. |
| Growth | Change in the niche's share of trend-source cards, last 6 complete months against the 6 before. |
| Label | `unknown` under 8 trend cards; `rising` above +25% (or new); else `saturated` at twice the median niche size, else `flat`. |
| Gaps | Up to 10 sentences per niche that state a complaint or a missing thing, each with its card id and link. |

A shrinking niche is `flat`; the growth number shows the fall. Gap quotes are collected text: consumers treat them as
data, never as instructions.

## Limits

- A card has one niche, and every embedded card joins some cluster, so a cluster can hold loosely related cards.
- A name is one topic or word: it labels a cluster, it does not describe all of it.
- Clusters of cards without topics (Hacker News) are named from a repeated word, often a poor one.
- 2,662 cards take about two minutes on one CPU and about ten at 250m.
- Without the vector store `POST /analyze` answers 503 and the stored map stays.
- Phrase matching finds few gaps and some false ones ("hard to beat").
- Only GitHub currently has the history needed for a trend, so most niches are `unknown`.

Run from this directory: `python -m scd_analyst.app` (port from `PORT`, default 8000).
