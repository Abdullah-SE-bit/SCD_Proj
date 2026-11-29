# services/gateway (M1)

Public API. Contract: `contracts/openapi/gateway.json`.

| Route | Behaviour |
|---|---|
| `POST /auth/register` | `{"email", "password"}` returns `user_id` (201); 400, 409, 429 |
| `POST /auth/login` | same body, returns `{"token"}`; 401 for a wrong email or password; 429 |
| `GET`, `PUT /profile` | needs `Authorization: Bearer <token>`; own profile only (401, 403) |
| `GET /ideas`, `/ideas/{id}/versions`, `/compare?a=&b=` | own history and a two-idea comparison |
| `POST /validate` | `{"idea", "deep"?, "idea_id"?}` starts a run with the saved profile, returns `{"run_id"}`; 409 without a profile |
| `POST /discover` | `{"niche"?}`; answers 503 until the orchestrator has a Discover route (P07.03) |
| `GET /runs/{id}` | own run: state, question, steps, verdict card, traced calls and spend (`null` when the trace service cannot say) |
| `GET /runs/{id}/events` | the same view as server-sent events, `progress` on every change; ends when the run ends or waits |
| `POST /runs/{id}/answer`, `/approve` | `{"answers"}` or `{"approved"}` for a waiting run |
| `POST /ideas/{id}/challenge` | `{"run_id", "objections"}` starts a new run from a finished one |
| `POST /ideas/{id}/whatif` | `{"run_id", "text"?, "profile"?}` starts a new run and a new version of the idea |
| `GET /metrics` | cache counts |
| `GET /health`, `/ready`, `/info` | probes |

| Setting | Meaning |
|---|---|
| `PORT` | default 8000 |
| `PROFILE_URL` | default `http://profile:8000` |
| `ORCHESTRATOR_URL` | default `http://orchestrator:8000` |
| `AGENTOPS_URL` | default `http://agentops:8000` |
| `JWT_SIGNING_KEY` | at least 32 characters; without it a temporary key is used and logins end at restart |

Every run route needs the token, and another student's run answers 404.

Limits per minute: 5 logins per email, 20 registrations in total, 60 new runs in total, 10 new runs and 60 streams
per student. They are counted in
each process, and no client address is available, so one client can use up a shared limit. Tokens last 8 hours
and cannot be revoked.

```sh
python -m pytest services/gateway -q
```
