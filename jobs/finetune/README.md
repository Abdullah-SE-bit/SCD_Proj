# jobs/finetune (M10t)

The dataset job for the scoring model (P06.01) and its training (P06.02). The dataset job uses the standard library
only; training needs `requirements-train.txt` and a GPU: run it
on [Google Colab](colab/README.md) or [Kaggle](kaggle/README.md).

| Command | Reads | Writes |
|---|---|---|
| `ideas` | knowledge base search, hosted model | `data/ideas.jsonl`, `data/usage.jsonl` (tokens per day) |
| `draft` | ideas, knowledge base, hosted model | `data/drafts.jsonl`, `data/abstained.jsonl` |
| `sheets` | drafts | `data/train.jsonl`, `eval/scoring/split.json`, one blank sheet per member, `coverage.json` |
| `check` | the filled sheets | a report, and `eval/scoring/resolve.csv` where the members differ |
| `build` | the filled sheets | `eval/scoring/eval.jsonl`, `coverage.json` |
| `python -m scd_finetune.train` | `data/train.jsonl` | `out/`: adapter, merged model, `settings.json`, loss record and curve |

How to run it and how to check rows: [eval/scoring](../../eval/scoring/README.md). Without a command the job says what
it can do and exits 0. `ideas` and `draft` take `--model` to name another model M5 allows; every example and every
ledger line records the model that answered. `ideas --aim "<one sentence>"` adds a request for a kind of idea to the
prompt, to fill a score level no example has; each such idea records the aim, and the scorer is not told it.

## Method

- Ideas: the hosted model writes ideas from knowledge base cards about a fixed list of topics, asked to vary them so
  that low and high scores both occur. Ideas whose wording judges them (such as "niche") are dropped. Each idea gets
  one of five invented student profiles.
- Examples: for each idea and dimension, the retrieved evidence (2, 4, 6 or 8 items), the computed features and the
  rubric make the same two messages the scorer sends. The third message is the hosted model's answer, kept only if
  the scorer's own reader accepts it. `scoring.py`, `features.py` and `rubrics/` are copies of the services' files;
  `draft` refuses to run when one differs from the service's file, so a changed prompt is copied first.
- Split: by idea, never by row. Whole ideas are held out, in hash order, until there are 66 rows. The split is
  written once and does not move; ideas drafted later go to training. Only ideas whose every example was drafted by
  `openai/gpt-oss-120b`, the model the product uses, can be held out.
- Leakage: the run fails if an idea shares half its words with an idea of the verdict set, or with an idea in the
  other split.
- Labels: training labels are unchecked AI drafts. Evaluation labels are typed by the two members, who do not see the
  draft. `build` refuses fewer than 60 checked rows, any blank, and any unsettled disagreement.

## Limits

- Models label the training data: the tuned model learns their habits. Training rows mix hosted models (each row
  names its own), which can score the same idea differently. `qwen/qwen3.8-27b` is a preview model at its provider;
  on 2026-11-30 it abstained on 21 of the 41 prompts it was asked for this job. `gemini-3.1-flash-lite` (Google,
  through the tool layer, from 2026-11-30) wrote 118 of the 345 training rows and no evaluation row.
- `demand_pain` 5 asks for growth in the last 6 months, and `trend_growth` is not computed (it is empty on every
  row), so no example may show that level. `differentiation` 4 and 5 ask for a gap that a card shows users missing;
  `uncovered_gap_count` was 0 on all of them
  on 2026-11-30.
- Abstentions are left out, so the tuned model sees no example of abstaining.
- The leakage test compares words; a reworded idea can pass it.
- Nothing forces every score level to occur. `coverage.json` lists the missing ones; draft more ideas, never edit
  a label to fill a gap.
