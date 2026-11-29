# services/analyst (M7)

- `POST /analyze` rebuilds the niche map from every stored card, saves it (`niches`, `niche_stats`, `niche_map`) and
  returns it. A rerun replaces the previous map.
- `GET /niches` returns the stored map, 404 before the first run.

Both answer 503 without database settings (`DATABASE_URL`, or `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`,
`POSTGRES_DB`). Specification: `docs/architecture/ModuleSpecifications.md`.

## Method (choice left open by AMB-17)

| Step | Rule |
|---|---|
| Niches | A card's topics, without technology words; singular and plural merge. A topic on 10 or more cards can be a niche. |
| Membership | One niche per card: the rarest of its topics. A card with no topics is matched by niche words in its name and summary. |
| Series | Cards published per month, 12 complete months plus the unfinished month of the latest fetch. |
| Trend sources | Sources with cards in at least 3 months of each 6-month half. A one-off snapshot would look like growth. |
| Growth | Change in the niche's share of trend-source cards, last 6 complete months against the 6 before. |
| Label | `unknown` under 8 trend cards; `rising` above +25% (or new); else `saturated` at twice the median niche size, else `flat`. |
| Gaps | Up to 10 sentences per niche that state a complaint or a missing thing, each with its card id and link. |

A shrinking niche is `flat`; the growth number shows the fall. Gap quotes are collected text: consumers treat them as
data, never as instructions.

## Limits

- Topic grouping, not semantic clustering: synonyms stay apart (`ecommerce`, `e-commerce`), and a niche can end up
  under 10 cards when its cards also carry rarer topics.
- Phrase matching finds few gaps and some false ones ("hard to beat").
- Only GitHub currently has the history needed for a trend, so most niches are `unknown`.

Run from this directory: `python -m scd_analyst.app` (port from `PORT`, default 8000).
