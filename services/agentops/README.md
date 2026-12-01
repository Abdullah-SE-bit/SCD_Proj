# services/agentops (M13)

- `POST /trace` stores one record of `contracts/schemas/trace-record.schema.json`; `GET /runs/{id}/trace` returns a
  run in time order; `GET /metrics` gives totals (steps by kind, errors, cache hits, tokens, cost).
- Records go to `TRACE_DIR` as one JSON-lines file per run, or stay in memory (lost on restart) when it is unset.
  Each record's metadata is also printed as one JSON line; inputs, outputs and error text are not logged.
- Every service carries `trace.py` (identical copies) and sends records when `TRACE_URL` is set. Every module
  except the UI (no server side) and M13 itself records its steps; secrets are redacted before sending. The gateway,
  profile and the input rail record ids and outcomes, never what a user wrote.
- `python -m scd_agentops.replay <run_id>` recomputes each recorded decision from its recorded input and compares.
  Tool and model calls are not repeated: their recorded results are shown. Only verdict decisions are recomputed;
  the orchestrator records them (`docs/evidence/phase5/P05.05-all-modules-live.txt`).

- `GET /registry` lists the registered prompt and rubric versions (`config/registry.json`); add versions with
  `python -m scd_agentops.registry .`. A test fails when a file differs from its registered version.
- `GET /metrics` also carries `operations`: cost per verdict, latency per agent, cache hit rate, fallbacks, approvals
  and blocked injections, computed from the stored traces (OPS-008).
- Budgets: `config/budgets.json`. The tool layer enforces hard per-run page, cost and token caps; the orchestrator's
  `Budget` pauses a run and asks before it passes the lower caps (the run workflow uses it from P05.02).

On the cluster `TRACE_URL` comes from the `app-config` ConfigMap and M13 keeps its files on a volume.

Tests: `pytest services/agentops tests/unit`.
