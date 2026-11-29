# services/agentops (M13)

- `POST /trace` stores one record of `contracts/schemas/trace-record.schema.json`; `GET /runs/{id}/trace` returns a
  run in time order; `GET /metrics` gives totals (steps by kind, errors, cache hits, tokens, cost).
- Records go to `TRACE_DIR` as one JSON-lines file per run, or stay in memory (lost on restart) when it is unset.
  Each record's metadata is also printed as one JSON line; inputs, outputs and error text are not logged.
- Every service carries `trace.py` (identical copies) and sends records when `TRACE_URL` is set. Today tools, kb,
  scouts and profile record their steps; secrets are redacted before sending.
- `python -m scd_agentops.replay <run_id>` recomputes each recorded decision from its recorded input and compares.
  Tool and model calls are not repeated: their recorded results are shown. Only verdict decisions can be replayed so
  far, and no service records one until the orchestrator does (P05.02).

- `GET /registry` lists the registered prompt and rubric versions (`config/registry.json`); add versions with
  `python -m scd_agentops.registry .`. A test fails when a file differs from its registered version.
- Budgets: `config/budgets.json`. The tool layer enforces hard per-run page, cost and token caps; the orchestrator's
  `Budget` pauses a run and asks before it passes the lower caps (the run workflow uses it from P05.02).

The cluster sets neither `TRACE_URL` nor a trace volume yet.

Tests: `pytest services/agentops tests/unit`.
