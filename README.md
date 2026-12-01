# SCD_Proj: Idea Generator with Go / No-Go

Course project (CS4032 Software Construction and Development). A student describes a project idea and gets a verdict
(`GO`, `PIVOT`, `NO-GO` or `INSUFFICIENT_EVIDENCE`) with scores that link to the evidence they cite.

**Status (2026-12-02).**

| Works on the cluster | Not built or not finished |
|---|---|
| Accounts, profile, history and comparison | Fresh-machine start (the commands below have not been run on a new machine) |
| Knowledge base of public project cards with search | Discover with two different profiles (not shown) |
| Validate: live progress, verdict card, challenge, what-if, budgets and approval | Pod, rollout and NetworkPolicy screenshots (text captures only) |
| Verdict engine, critic and input checks, tracing and replay, niche map, idea debate and Discover | Signed contribution table; members' review of the report draft and of [DDR-004](docs/decisions/DDR-004-verdict-values-kept.md) |
| Fine-tuned scoring model served in the cluster, evaluation on human-labelled ideas, drift reports, dashboard | |
| Measured requests and limits, gateway autoscaler, rollout and rollback ([k8s](k8s/README.md)) | |

The hosted model's free quota limits how many runs a day can be scored; a run says so when it cannot reach the model.

| Start here | |
|---|---|
| What must be built | [requirements](docs/requirements/Requirements.md), [MVP](docs/architecture/MVP.md) |
| How | [architecture](docs/architecture/Architecture.md), [plan](docs/planning/ImplementationPlan.md) |
| Decisions needed | [pending decisions](docs/requirements/PendingDecisions.md) |
| Working rules | [CLAUDE.md](CLAUDE.md), [contributing](CONTRIBUTING.md) |
| Current state | [Mandoff](Mandoff.md), handoff files in `docs/handoff/` |
| All documents | [docs index](docs/README.md) |

## Start it on Kubernetes
Needs Docker (about 8 GB of memory), kind 0.33.0, kubectl, curl and git. Run from Git Bash on Windows.

```sh
sh scripts/cluster_up.sh      # kind cluster "idea-validator" with Calico
sh scripts/deploy.sh          # build, load and apply everything; generates the database password
sh scripts/smoke_test.sh      # probes every service and the path through the ingress
kubectl -n ingress port-forward svc/traefik 8080:80
```

Then open <http://localhost:8080>. Scoring needs a hosted model key: put `HOSTED_LLM_API_KEY` and `HOSTED_LLM_MODEL`
(a Groq model, for example `openai/gpt-oss-120b`) in `.env` (names in `.env.example`) and run
`sh scripts/load_secrets.sh`. `GITHUB_API_TOKEN` and `PRODUCT_HUNT_TOKEN` are for collecting new data. A new cluster
has an empty knowledge base until the scouts and ingestion jobs have run ([k8s](k8s/README.md)).

Check the network rules: `sh scripts/netpol_test.sh`. Remove everything: `kind delete cluster --name idea-validator`.

## Develop without the cluster
```sh
cp .env.example .env                               # then set POSTGRES_PASSWORD
docker compose up -d                               # Postgres (port 55432), Redis (6379), Qdrant (6333)
docker compose --profile app up -d --build         # also the gateway (port 8000) and UI (port 8081)
```
One service: `cd services/<name>` then `python -m scd_<name>.app`.

## Check the repository
```sh
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python harness/verification/scd.py all
```
Needs `kubeconform` on PATH. Setup: [EnvironmentSetup](docs/environment/EnvironmentSetup.md).

## Layout
`services/` modules · `jobs/` offline jobs · `contracts/` schemas · `config/`, `rubrics/`, `eval/` · `k8s/` ·
`scripts/` cluster and checks · `harness/` development enforcement · `docs/`.
