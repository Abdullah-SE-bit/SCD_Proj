# Kubernetes manifests

Status: the whole skeleton deploys with `sh scripts/deploy.sh`; `sh scripts/smoke_test.sh` probes it.
Requests and limits come from kubectl top samples (docs/evidence/phase10/P10.01-usage.txt).
See [DeploymentArchitecture](../docs/architecture/DeploymentArchitecture.md).

| File | Holds |
|---|---|
| `namespace.yaml`, `networkpolicy.yaml` | namespace and network rules |
| `config.yaml` | non-secret settings |
| `data.yaml` | Postgres and Qdrant with volume claims, Redis |
| `apps.yaml` | one Deployment and Service per module, rolling update with `maxUnavailable: 0` |
| `jobs.yaml` | ingestion CronJob |
| `model.yaml` | the model server (llama.cpp), its Service, model volume and the model's checksum |
| `model-import.yaml`, `import_model.sh` | the model import Job and the script that copies the file in |
| `ingress.yaml`, `ingress-controller.yaml` | single entry point (Traefik) |

Secrets are never in these files: `deploy.sh` generates `db-secret`; `load_secrets.sh` creates `api-keys` from
`.env`. Undo a rollout with `kubectl -n idea-validator rollout undo deploy/<name>`.

## Cluster
Needs Docker, kind 0.33.0 and kubectl. On Windows run the scripts from Git Bash.

```sh
sh scripts/cluster_up.sh
```

Creates the one-node kind cluster `idea-validator` (Kubernetes 1.36.4) with Calico 3.33.1 and switches the kubectl
context to `kind-idea-validator`. The node image is pinned by digest and the Calico manifest by checksum.
Delete it with `kind delete cluster --name idea-validator`.

## The fine-tuned model
The weights are not in git. Take `scorer-q4_k_m.gguf` from the training run (`jobs/finetune/colab/README.md`) and, from
the repository root, before or after `deploy.sh`:

```sh
sh k8s/import_model.sh path/to/scorer-q4_k_m.gguf
```

The Job refuses a file whose SHA-256 differs from `model.yaml`. After a new training run, change the checksum there.
`deploy.sh` waits for the model server, so on a new cluster import the model first.

## Network policies
Applied by `deploy.sh`. To test them:

```sh
sh scripts/netpol_test.sh
```

| Policy | Pods | Allows egress to |
|---|---|---|
| `default-deny-egress` | all | nothing |
| `allow-dns` | all | UDP and TCP 53 on `kube-dns` |
| `allow-within-namespace` | all except `app: ui` | any pod in `idea-validator` |
| `allow-ui-to-api` | `app: ui` | `app: gateway` pods only |
| `allow-tools-internet` | `app: tools` (M5) | TCP 80 and 443 on public addresses |

Policies select pods by the `app` label, so every workload must set it to its module directory name
(`tools`, `gateway`, `ui`, ...). A pod that needs the internet but is not `app: tools` is blocked by design.
There are no ingress rules: any pod in the namespace except the UI can reach any other.

## Resources, autoscaling and load test (P10.01)
- **Measured limits.** `kubectl top pods --containers` was sampled every 20 s for 3 hours while the real
  evaluation and demonstrations ran (536 sampling times). `docs/evidence/phase10/P10.01-usage.py` summarises
  the raw samples (`P10.01-usage-samples.log`) into `P10.01-usage.txt`. Each limit sits above the measured peak;
  where a peak was close to the old limit it was raised (gateway, orchestrator, critic, verdict, agentops: CPU 250m
  to 500m; kb memory request 512Mi).
- **Model server.** It reached its 2,500 MiB limit and was killed once. llama.cpp's prompt cache defaults to
  8,192 MiB, so `model.yaml` caps it with `--cache-ram 256`. After the change, 8 real completions left it at
  1,938 MiB with no restart (`P10.01-model-calls.txt`). The limit stays 2,500 MiB; that is a laptop-sized figure.
- **Autoscaler.** `autoscaler.yaml`: HPA on the gateway, 1 to 4 replicas at 70 % of its CPU request (50m). The
  Deployment has no `replicas:` field so `kubectl apply` does not reset the autoscaler's choice. It needs
  metrics-server, which `scripts/cluster_up.sh` installs (v0.8.0, checked by SHA-256, with `--kubelet-insecure-tls`
  because kind's kubelet certificate is not signed by the cluster CA: this laptop only).
- **Load test.** `sh scripts/load_test.sh [SECONDS] [THREADS]` loads `/health` of the gateway from a short-lived pod and
  fails unless the autoscaler added a replica. Recorded run (`P10.01-load-test.txt`): 51,704 requests in 180 s with
  32 threads, 51,703 answered, gateway scaled 1 to 4. `/health` only: it measures the autoscaler, not the validation
  workflow, and spends no hosted-model tokens.
- Captures: `P10.01-pods.txt` (pods, requests, limits), `P10.01-rollout-rollback.txt` (a change to the gateway
  and `rollout undo`), `P10.01-netpol.txt` (UI reaches the gateway, not the knowledge base; the scorer cannot reach
  the internet).
