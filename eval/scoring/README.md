# eval/scoring: the scoring dataset and the hand-checked set

Status: the pipeline exists; no dataset has been produced and no row has been checked.

## 1. Draft (needs the cluster with a hosted model key)

Open two port-forwards, each in its own terminal:

```powershell
kubectl --context kind-idea-validator -n idea-validator port-forward svc/kb 18001:8000
```

```powershell
kubectl --context kind-idea-validator -n idea-validator port-forward svc/tools 18002:8000
```

Then, from the repository root:

```powershell
$env:PYTHONPATH="jobs/finetune"; $env:KB_URL="http://127.0.0.1:18001"; $env:TOOLS_URL="http://127.0.0.1:18002"
```

```powershell
python -m scd_finetune.job ideas
```

```powershell
python -m scd_finetune.job draft
```

The job stops when it has used 250,000 tokens in a UTC day (`--tokens`, counted in `jobs/finetune/data/usage.jsonl`),
when the tool layer's budget is used up, or when the model asks it to wait more than 90 seconds. Run the same command
later: it continues where it stopped. Do not raise or reset the tool layer's budgets to get further.
When there are at least 60 evaluation rows (aim for 66, so that a few can be skipped):

```powershell
python -m scd_finetune.job sheets
```

This fixes which ideas are held out and writes the two sheets, so checking can start. `data/train.jsonl` is written
only once there are 300 training rows: draft the rest later and run `sheets` again. Filled sheets are kept.

## 2. Check by hand (the two members only)

Each member opens their own file in `sheets/` and, for every row:

1. Read `idea`, `profile`, `anchors`, `rules`, `features` and `evidence`.
2. Type a score from 0 to 5 in `your_score` (halves such as 3.5 are allowed). Type `skip` if the evidence says
   nothing about this dimension.
3. Type the date. Save as CSV.

Score on your own: do not look at `jobs/finetune/data/drafts.jsonl` or the other member's sheet. No AI may fill these
cells. Ten rows appear in both sheets to measure agreement.

```powershell
python -m scd_finetune.job check
```

If you scored a shared row differently, discuss it and type the agreed value in `resolve.csv` (`resolved_score`).

```powershell
python -m scd_finetune.job build
```

`eval.jsonl` is the result: each row names who checked it and keeps the draft beside the checked score.
