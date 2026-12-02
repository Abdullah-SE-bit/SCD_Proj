# SCD_Proj: Idea Generator with Go / No-Go

Course project (CS4032 Software Construction and Development). A student describes a project idea and gets a verdict
(`GO`, `PIVOT`, `NO-GO` or `INSUFFICIENT_EVIDENCE`) with scores that link to the evidence they cite.

**Status (2026-12-02).**

| Works on the cluster | Not finished or weak |
|---|---|
| Accounts, profile, history and comparison; knowledge base of public project cards with search | Agreement with the members' verdict labels is low: 5 of 24 and 6 of 24 ideas, no false GO (DDR-004) |
| Validate: live progress, verdict card, challenge, what-if, budgets and approval; Discover from complaints in the data | The served model on CPU takes 20 to 35 s per score, so some scores fall back to the hosted model |
| Fine-tuned scoring model served by llama.cpp, with hosted fallback; verdict engine, critic, tracing and replay | 29 of 237 requirements are unimplemented and 38 in progress ([requirements](docs/requirements/Requirements.md)) |
| Evaluation job, drift report, dashboard; measured requests and limits, gateway autoscaler, rollout and rollback evidence | The report is a draft ([submission](docs/submission/)); the fresh-machine start of this README is checked in [SubmissionChecklist](docs/submission/SubmissionChecklist.md) |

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
sh scripts/cluster_up.sh      # kind cluster "idea-validator" with Calico and metrics-server
sh k8s/import_model.sh path/to/scorer-q4_k_m.gguf   # the fine-tuned model is not in git ([k8s](k8s/README.md))
sh scripts/deploy.sh          # build, load and apply everything; generates the database password
sh scripts/smoke_test.sh      # probes every service and the path through the ingress
kubectl -n ingress port-forward svc/traefik 8080:80
```

Import the model before `deploy.sh`, which waits for the model server. On a new cluster `smoke_test.sh` passes up to
the login checks and fails at the knowledge base search until the ingestion job has loaded cards (fresh-start record:
[P10.03c](docs/evidence/phase10/P10.03c-fresh-start.txt)).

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
