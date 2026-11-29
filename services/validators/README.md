# services/validators (M9)

`POST /scores` with `idea`, `profile` and `evidence` computes the features in code, runs the four scorers in parallel
against `SCORER_URL` (default `http://scorer:8000`) and answers `scores`, `abstained` and per-scorer `timings`.

| Scorer | Dimensions | Computed features |
|---|---|---|
| demand_pain | demand_pain | sources, platforms, complaints |
| competition | competition, differentiation | similar cards, saturation, gaps |
| feasibility | feasibility, learning | hours, skill gaps, compute fit, wanted skills |
| risk | risk | sensitive data, platforms, legal and safety words |

Features that evidence cannot show (growth, competitor strength, launch dates, goal fit) are null. A score that cites
no retrieved evidence becomes an abstention. With
`TRACE_URL` set, each scorer's run is traced. `scd_validators/rubrics/` are exact copies of `rubrics/` (a test checks
this). Specification: `docs/architecture/ModuleSpecifications.md`.

Run from this directory: `python -m scd_validators.app` (port from `PORT`, default 8000).
