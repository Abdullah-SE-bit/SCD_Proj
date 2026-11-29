# services/ui (M1)

Web interface: React and TypeScript, built with Vite, served by unprivileged nginx. Pages: sign in or create an
account, check an idea, find ideas, edit the profile, and history with versions and a two-idea comparison. The login token is
kept for the browser tab only.

Checking an idea shows the run live (step, calls, spend, the questions and approvals it waits for) and then the
verdict card with gates, scores, evidence links, missing evidence, the challenge outcome, and forms to challenge a
score or try a change. The UI shows what the API sends and computes no verdict.

Finding ideas takes an optional niche and lists the ideas in the API's order, each with its verdict and reason, the
complaints it answers with their links, the objections that stood, and a button that opens its card. Ideas appear as the
checks finish; ideas dropped in the debate are listed with the reason.

## API address at run time
The app calls only `/api/...` on its own origin. nginx forwards `/api/` to `API_URL`, read when the container
starts, so the same image runs against any API address. No address is built into the bundle.

| Setting | Value |
|---|---|
| Port | 8080 |
| `API_URL` | required; the gateway's address without a trailing slash, for example `http://gateway:8000` |
| Probes | `/health`, `/ready` |
| User | 101 |

nginx stops at start-up if `API_URL` is missing or its host name does not resolve.

```sh
docker build -t scd-ui services/ui
docker run --rm -p 8080:8080 -e API_URL=http://gateway:8000 --network <network with the gateway> scd-ui
```

## Development
```sh
npm ci
API_URL=http://127.0.0.1:8000 npm run dev   # with the gateway running: python -m scd_gateway.app
npm test && npm run lint && npm run typecheck
```
