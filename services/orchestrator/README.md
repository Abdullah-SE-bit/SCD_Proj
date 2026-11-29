# services/orchestrator (M3)

Runs the Validate state machine of `docs/architecture/AgentWorkflows.md`:
intake → evidence → scorers → verdict → challenge → stability → card.

| Route | Body | Does |
|---|---|---|
| `POST /runs` | `{profile, idea: {text, title?, idea_id?}, deep?, objections?}` | starts a run (202) |
| `GET /runs/{id}` | | state, question, events, budget use and card |
| `POST /runs/{id}/answer` | `{answers: {field: value}}` | answers a clarifying question |
| `POST /runs/{id}/approve` | `{approved: true or false}` | answers a budget question |
| `POST /runs/{id}/change` | any of `{text, profile, objections, deep}` | new run that redoes only what changed |

- A run waits in `clarify` (only for values that would change the verdict or a gate) or in `await_approval` (the
  question states what the work needs and the limit). It ends as `done`, `stopped` or `failed`.
- Pages and steps are counted here; M5 enforces its own hard caps on pages, tokens and cost.
- Intake sends everything the student typed to the critic's input rail (`POST /input`). Refused input ends the run
  with the reason, and so does a rail that cannot be reached.
- The challenge step calls the Skeptic (M8, `POST /objections`) and the critic (M12, `POST /check`). Until those are
  built the card says they did not run, and no objection changes a score.
- Runs are held in memory, so there is one replica and a restart forgets unfinished runs.
- Addresses: `KB_URL`, `SCOUTS_URL`, `VALIDATORS_URL`, `VERDICT_URL`, `IDEATION_URL`, `CRITIC_URL`, `PROFILE_URL`
  (defaults are the cluster service names); `TRACE_URL` turns tracing on.

These routes are internal: the gateway authenticates students and checks that a run is theirs (P05.04).

Run from this directory: `python -m scd_orchestrator.app` (port from `PORT`, default 8000).
Tests: `pytest services/orchestrator -q` from the repository root.
