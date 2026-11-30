# services/scorer (M10)

`POST /score` with `rubric`, `idea`, `evidence` (and optionally `features`) answers:

- 200: a dimension score (`contracts/schemas/dimension-score.schema.json`);
- 422: `{"abstain": true, "dimension", "reason"}` when there is no evidence, the model abstains, or two replies are
  invalid. No score is ever invented;
- 503: the model cannot be reached. A rate limit the tool layer could not wait out is waited for once more, when
  the provider asks for at most 30 seconds.

The model is the hosted one, reached through the tool layer (`TOOLS_URL`, default `http://tools:8000`), so no key is
held here. It is not the fine-tuned model yet (P06). Specification: `docs/architecture/ModuleSpecifications.md`.

Run from this directory: `python -m scd_scorer.app` (port from `PORT`, default 8000).
