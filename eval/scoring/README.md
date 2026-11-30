# eval/scoring: the scoring dataset and the hand-checked set

Status: 65 of the 67 evaluation rows are checked by the two members (`eval.jsonl`,
[record](../../docs/evidence/phase6/hand-check.txt)). 345 training rows are in
`jobs/finetune/data/train.jsonl`; no example scores `demand_pain` 5 or `differentiation` 4 or 5
([coverage](coverage.json)).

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

Each member runs this from the repository root with their own name (`Abdullah-SE-bit` or `Demidoga`):

```powershell
$env:PYTHONPATH="jobs/finetune"; python -m scd_finetune.job label --member Demidoga
```

It shows one row at a time: `idea`, `profile`, `anchors`, `rules`, `features` and `evidence`. Read them, then type a
score from 0 to 5 (halves such as 3.5 are allowed), or `skip` if the evidence says nothing about this dimension. Every
answer is saved at once with the date. Type `q` to stop; the same command continues at the first blank row. To change
an answer, edit `your_score` in your file in `sheets/` (in Excel save it as **CSV UTF-8**).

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
