# Training on Kaggle (P06.02)

`train.ipynb` fetches this repository's `dev` branch, trains the scoring model on `data/train.jsonl` with QLoRA, merges
the adapter into the base model and quantises it to GGUF. You upload one file: the notebook.

## Run it (project owner)

You need a Kaggle account with a verified phone number (for the GPU and internet access).

1. Open <https://www.kaggle.com/code> and choose **New Notebook**.
2. **File → Import Notebook**, then upload `jobs/finetune/kaggle/train.ipynb` from your clone.
3. In the panel on the right (**Session options**): **Accelerator → GPU T4 x2**, **Internet → On**. Do not pick P100.
4. **Save Version** (top right) → **Save & Run All (Commit)** → **Save**. It runs on Kaggle; you may close the page.
5. When the version shows as finished, open it and go to **Output**. Download these two files:
   - `scorer-q4_k_m.gguf` (the model, roughly 1 GB)
   - `records.zip` (settings, loss record, loss curve, checksum, adapter)
6. Put both in `jobs\finetune\out\` inside your clone (create the folder). Git ignores the model file; never commit it.
7. Tell the session that you are done. It unpacks `records.zip`, records the run and hands the model to serving.

If a run fails, open the version's log, copy the last error lines and give them to the session. Do not change the
notebook to get past an error.

## What it does

| Step | Detail |
|---|---|
| Base model | `Qwen/Qwen2.5-1.5B-Instruct` at a fixed revision (Apache-2.0, 1.5B parameters) |
| Data | `jobs/finetune/data/train.jsonl`; a tenth of its ideas are kept aside to watch the validation loss |
| Training | QLoRA (4-bit NF4), PEFT and TRL; the loss counts the answer only; the epoch with the lowest validation loss is kept |
| Settings | `SETTINGS` in `scd_finetune/train.py`: rank 16, alpha 32, dropout 0.05, learning rate 2e-4, 4 epochs, batch 4, 2 accumulation steps, 2048 tokens, seed 42 |
| Versions | `requirements-train.txt`; PyTorch is Kaggle's; every version is written to `settings.json` |
| Merge and quantise | adapter merged into the base model; llama.cpp release `b12868`; `Q4_K_M` |

The hand-checked rows (`eval/scoring/eval.jsonl`) are not used here; they are for the model comparison (P06.04).

## Without Kaggle

On any machine with an NVIDIA GPU, from the repository root:

```bash
pip install -r jobs/finetune/requirements-train.txt torch matplotlib
PYTHONPATH=jobs/finetune python -m scd_finetune.train
```

Results go to `jobs/finetune/out/`. The GGUF steps are the last cells of the notebook.
