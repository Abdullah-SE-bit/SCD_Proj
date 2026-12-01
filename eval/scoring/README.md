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

## Comparison (P06.04)

Measured 2026-12-01. Every model got the same system and user messages of the 65 rows, one request at a time, at
temperature 0, once. The reference is the score a member checked by hand. Replies: [`results/`](results);
`results/comparison.json` holds every judgment, and a test rebuilds it from the replies.

| Measure | base | fine-tuned | hosted |
|---|---|---|---|
| Model | qwen2.5-1.5b-instruct Q4_K_M | scd-scorer Q4_K_M | gemini-3.5-flash-lite |
| Valid JSON | 78.5 % | 100 % | 100 % |
| Passes the scorer's checks | 73.8 % | 96.9 % | 100 % |
| Real evidence ids (of those cited) | 99.6 % | 100 % | 100 % |
| Abstained | 0 | 0 | 9 |
| Rows with a score | 51 | 63 | 56 |
| Mean absolute error | 2.36 | 1.14 | 0.82 |
| Within 1 point | 39.2 % | 61.9 % | 73.2 % |
| Mean absolute error, 45 rows all three scored | 2.43 | 1.19 | 0.81 |
| Within 1 point, same 45 rows | 37.8 % | 57.8 % | 71.1 % |
| Seconds per score, mean (median) | 16.1 (14.6) | 16.2 (16.0) | 2.2 (1.3) |
| Tokens per score, in / out | 791 / 190 | 791 / 143 | 790 / 122 |
| Cost per score at the configured price | 0 USD | 0 USD | 0 USD |

Error and within-1-point are over the rows with a score, which differ between models; the "45 rows" lines compare like
with like.

How to run the two local models (the image and settings of `k8s/model.yaml`: llama.cpp build 12888, 6 threads, one
slot, context 4096), on a laptop CPU in Docker. The base file is `qwen2.5-1.5b-instruct-q4_k_m.gguf` from
`Qwen/Qwen2.5-1.5B-Instruct-GGUF`, revision `91cad51170dc346986eccefdc2dd33a9da36ead9`, SHA-256
`6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`; the fine-tuned file is the one in
[the training record](../../docs/evidence/phase6/P06.02-model.txt). The hosted rows went through the cluster's tool
layer; the seconds are those of the attempt that answered, without waits for its rate limit.

### One case where fine-tuning did not help

`ft005:competition` ("a chatbot in the campus LMS that answers exam policy questions"): checked score 5, hosted 5,
fine-tuned 1, base 0. The features given to every model say 0 direct competitors and niche saturation 0.0, and the
rubric's anchor 5 is "none found, or one weak one". The cards are general chatbot frameworks and a learning platform.
The fine-tuned model counted them as competition ("multiple chatbot frameworks and tools that serve similar
functions"), against the rubric's definition of a direct competitor (same user, same job).

A likely cause, not tested: the training labels are unchecked drafts. Of the 48 training rows with 0 direct
competitors and saturation 0.0, 32 are labelled 5 and 14 are labelled 3 or lower; of the 12 such hand-checked rows,
none is below 3.5. The model saw the lower scores for this pattern, and the members did not give them. Across all rows
the fine-tuned model was closer than the base model on 24 and further on 11.

### Cheaper, faster, more consistent?

- Cheaper: it uses no hosted tokens or rate limit. Both are free here (the configured price is 0), so no saving in
  money was measured; it costs about 6 CPU cores while it answers.
- Faster: no. On this CPU it takes about 7 times as long as the hosted model. It is as fast as the base model.
- More consistent in format: yes, compared with the base model (valid JSON 78.5 % to 100 %, scorer checks 73.8 % to
  96.9 %). The two failures wrote a second, malformed `score` field. Repeating a question was not measured.
- Evidence rule: every id it cited was supplied.
- It is less accurate than the hosted model, and it never abstains: training left abstentions out. On the 9 rows where
  the hosted model abstained the members had given a score.

### Limits of this comparison

- 65 rows, small per dimension (risk 5, differentiation and learning 9, demand and pain 12, competition 14,
  feasibility 16). One run per model.
- Each member scored their own rows; 10 rows were scored by both.
- The drafts the members corrected came from `openai/gpt-oss-120b`, none of the three compared models; the checked
  score differs from the draft on 45 of 65 rows.
- `demand_pain` 5 and `differentiation` 4 and 5 never occur in training.

