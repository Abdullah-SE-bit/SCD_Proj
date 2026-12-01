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

## Model comparison (P06.04)

`python -m scd_evaluation.compare` asks the base, the fine-tuned and the hosted model every hand-checked row of
`eval/scoring/eval.jsonl` and compares the replies with the checked score
([results](../../eval/scoring/README.md#comparison-p0604)). It needs no extra libraries.

| Command | Does |
|---|---|
| `answer --name tuned --url http://127.0.0.1:18090` | Asks a llama.cpp server one row at a time and appends each reply to `eval/scoring/results/tuned.jsonl`. Run it again after an interruption. |
| `answer --name hosted --kind hosted --url http://127.0.0.1:18002` | The same through the tool layer's `/llm` (a port-forward to `svc/tools`) |
| `table` | Writes `results/comparison.json` and prints the table |

Run from the repository root with `PYTHONPATH=jobs/evaluation`. A model's replies are kept: delete its file to ask
again.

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
