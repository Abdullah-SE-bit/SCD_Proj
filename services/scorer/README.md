# services/scorer (M10)

`POST /score` with `rubric`, `idea`, `evidence` (and optionally `features`) answers:

- 200: a dimension score (`contracts/schemas/dimension-score.schema.json`);
- 422: `{"abstain": true, "dimension", "reason"}` when there is no evidence, the model abstains, or two replies are
  invalid. No score is ever invented;
- 503: the model cannot be reached. A rate limit the tool layer could not wait out is waited for once more, when
  the provider asks for at most 30 seconds.

## Models

With `MODEL_URL` set (the cluster sets it to the `model-server` Deployment of `k8s/model.yaml`), the fine-tuned model
scores. The hosted model, reached through the tool layer (`TOOLS_URL`, default `http://tools:8000`, so no key is held
here), scores instead when the model server cannot be reached, answers an error or takes more than 130 seconds, or
when its reply is still invalid after one retry (M10-004, FT-008). Each fallback is logged (`"event": "fallback"`) and
traced with the reason; the score names the model that gave it. The fine-tuned model's own abstention
stands. Without `MODEL_URL` the hosted model scores.

The server answers one request at a time: on this laptop one score took about 20 to 35 seconds
(`docs/evidence/phase6/P06.03-serving.txt`). Specification: `docs/architecture/ModuleSpecifications.md`.

Run from this directory: `python -m scd_scorer.app` (port from `PORT`, default 8000).
