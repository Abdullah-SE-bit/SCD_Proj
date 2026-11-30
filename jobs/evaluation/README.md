# jobs/evaluation (M13)

| Command (`python -m scd_evaluation.job ...`) | Does |
|---|---|
| `verdicts` | Runs every labelled idea through the orchestrator, checks tools used, evidence cited, budget kept and one injection probe, and reports agreement, the confusion matrix and the false GO rate. Exits 1 on a failed check or a result below `baseline.json`. `--limit N` runs a part. |
| `drift` | Freshness and niche coverage from the card snapshot, the change since the last report, and the verdict shift between the last two evaluations |
| `dashboard --out page.html` | The six operations figures of M13 and the latest two reports as one HTML page |

Reports are printed as JSON and stored in M13 under the run ids `evaluation-report` and `drift-report`
(`GET /runs/{id}/trace`).

- A full evaluation is 24 live idea checks and uses hosted-model tokens (an idea check was measured at about 12,000 to
  16,000); the tool layer's daily cap applies.
- `baseline.json` (`items`, `agreement`, `false_go_rate`) does not exist yet: until a real evaluation is accepted as
  the baseline by a reviewed change, only the checks can fail a run.
- The dashboard is not a screen of the web app: the web app may reach the API only, and the API has no route for these
  figures.

## On the cluster

`k8s/jobs.yaml` holds the CronJob `evaluation` (suspended: Jenkins starts it each night, with the labels as the
ConfigMap `eval-labels`) and the CronJob `drift`, daily after ingestion. By hand, from the repository root:

```sh
kubectl -n idea-validator create configmap eval-labels --from-file=labels.jsonl=eval/verdict/labels.jsonl
kubectl -n idea-validator create job --from=cronjob/evaluation evaluation-now
kubectl -n idea-validator create job --from=cronjob/drift drift-now
```

The dashboard, with `kubectl -n idea-validator port-forward svc/agentops 8013:8000` running:

```sh
cd jobs/evaluation && python -m scd_evaluation.job dashboard --agentops http://127.0.0.1:8013 --out dashboard.html
```

Tests: `pytest jobs/evaluation`.
