# services/orchestrator (M3)

Runs the two flows of `docs/architecture/AgentWorkflows.md`:

- Validate: intake → evidence → scorers → verdict → challenge → stability → card.
- Discover: request → debate → validations → done.

| Route | Body | Does |
|---|---|---|
| `POST /runs` | `{profile, idea: {text, title?, idea_id?}, deep?, objections?}` | starts a run (202) |
| `GET /runs/{id}` | | state, question, events, budget use and card |
| `POST /runs/{id}/answer` | `{answers: {field: value}}` | answers a clarifying question |
| `POST /runs/{id}/approve` | `{approved: true or false}` | answers a budget question |
| `POST /runs/{id}/change` | any of `{text, profile, objections, deep}` | new run that redoes only what changed |
| `POST /discover` | `{profile, niche?}` (niche up to 100 characters) | starts a search for ideas (202) |

- A run waits in `clarify` (only for values that would change the verdict or a gate) or in `await_approval` (the
  question states what the work needs and the limit). It ends as `done`, `stopped` or `failed`.
- Pages and steps are counted here, and tokens and cost are read from the run's traces in M13 after each step
  (`AGENTOPS_URL`, default `http://agentops:8000`). Scoring, the challenge round, the debate and Discover's idea checks
  state their expected tokens first and wait for approval over the run's budget. M5 enforces its own hard caps on
  pages, tokens and cost.
- Intake sends everything the student typed to the critic's input rail (`POST /input`). Refused input ends the run
  with the reason, and so does a rail that cannot be reached.
- The challenge step calls the Skeptic (M8, `POST /objections`) and the critic (M12, `POST /check`). Until those are
  built the card says they did not run, and no objection changes a score.
- Discover needs a complete profile. It asks the idea debate (M8, `POST /debate`) for up to five ideas, then checks
  each survivor with Validate, one at a time. Every checked idea is saved with `source: generated` and has its own run
  and card. The list is ranked GO, PIVOT, NO-GO, insufficient evidence, then by score; ideas that could not be judged
  come last with the reason. `GET /runs/{id}` shows the list under `discover` while it fills.
- A check that stops to ask something is listed as not judged, with the question. The search's own spend covers the
  debate; each check's calls and spend show on its card.
- Runs are held in memory, so there is one replica and a restart forgets unfinished runs.
- Addresses: `KB_URL`, `SCOUTS_URL`, `VALIDATORS_URL`, `VERDICT_URL`, `IDEATION_URL`, `CRITIC_URL`, `PROFILE_URL`
  (defaults are the cluster service names); `TRACE_URL` turns tracing on.

These routes are internal: the gateway authenticates students and checks that a run is theirs (P05.04).

Run from this directory: `python -m scd_orchestrator.app` (port from `PORT`, default 8000).
Tests: `pytest services/orchestrator -q` from the repository root.
