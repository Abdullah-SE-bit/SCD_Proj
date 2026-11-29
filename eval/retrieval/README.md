# eval/retrieval

How well the knowledge base search finds the right cards (M06-006), and the CI gate that stops it getting worse
(CIC-003).

## Files
| File | What it is |
|---|---|
| `queries.jsonl` | 20 hand-written queries with relevant cards, 10 under each member's name. People only: no AI edits. |
| `label.py` | Helper the members used: looks cards up by keyword (not with the search being measured) and saves choices. |
| `record.py` | Records one live run into `snapshot.json` from the cluster's knowledge base pod. |
| `snapshot.json` | Ids, text lengths, query-word counts, vector ranking and rerank scores. No collected text. |
| `retrieval_eval.py` | Runs the real search code over the recording and computes the scores. |
| `results.json`, `baseline.json` | Written by real runs only. |
| `test_retrieval_gate.py` | The `retrieval-gate` check, including seeded regressions that must fail. |

## Scores (2026-11-29, 2,662 cards, 2,743 chunks, 20 queries)
| Search | recall@5 | MRR |
|---|---|---|
| Words only (BM25) | 0.0642 | 0.7326 |
| Vectors only | 0.0427 | 0.4704 |
| Hybrid | 0.0782 | 0.6054 |
| Vectors, reranked | 0.0647 | 0.5750 |
| **Hybrid, reranked (what the service runs)** | **0.0980** | **0.6958** |

- recall@5 is the share of a query's relevant cards among the first five cards. Queries keep 2 to 64 relevant cards,
  so **the best possible mean is 0.2563**, not 1.
- MRR is 1 / place of the first relevant card, among the cards of the 10 results.
- Reranked hybrid search has the best recall@5. Word search alone puts a relevant card first more often (higher MRR).
- Two queries (`q03`, `q19`) have no relevant card among the results.
- 20 queries from two people over one snapshot of public data: small differences mean little.

## Use
```sh
python -m pytest eval/retrieval -q             # the gate: no cluster, model or network needed
python eval/retrieval/retrieval_eval.py        # print the scores, write results.json
```
The gate fails when recall@5 or MRR is below `baseline.json`, with no tolerance (AMB-15 recommendation).

Record again after a change to the models, the tokeniser, the candidate count, the corpus or the queries
(cluster running):
```sh
python eval/retrieval/record.py
python eval/retrieval/retrieval_eval.py --save-baseline   # a new baseline goes through a pull request
```

## Limit
The gate replays a recording: it catches regressions in the search code (word ranking, fusion, ordering, result
count), not in the embedding or reranking models, the ingestion job or the live stores.
