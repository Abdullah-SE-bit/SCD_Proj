# Training on Google Colab (P06.02)

`train.ipynb` does what [the Kaggle notebook](../kaggle/README.md) does, on Colab's free T4 GPU: it fetches this
repository's `dev` branch, trains the scoring model on `data/train.jsonl`, merges the adapter into the base model and
quantises it to GGUF. Settings, data and versions are the same; see the table there. PyTorch is the one Colab provides;
its version is written to `settings.json`.

## Run it (project owner)

You need a Google account with about 1.5 GB free in Drive.

1. Open <https://colab.research.google.com/github/Abdullah-SE-bit/SCD_Proj/blob/dev/jobs/finetune/colab/train.ipynb>,
   or open <https://colab.research.google.com>, choose **File → Upload notebook** and pick this `train.ipynb`.
2. **Runtime → Change runtime type → T4 GPU → Save**. If Colab says no GPU is available, try again later.
3. **Runtime → Run all**. Confirm the "not authored by Google" warning if it appears.
4. When Colab asks, allow access to your Google Drive. The notebook writes only to the `scd-p0602` folder.
5. Keep the tab open until the last cell prints `Done`. Free sessions disconnect when left idle.
6. In <https://drive.google.com>, open `scd-p0602/<date-time>/` and download `scorer-q4_k_m.gguf` and `records.zip`.
7. Put both in `jobs\finetune\out\` inside your clone (create the folder). Git ignores the model file; never commit it.
8. Tell the session that you are done. It unpacks `records.zip`, records the run and hands the model to serving.

If a run fails, copy the last error lines and give them to the session. Do not change the notebook to get past an
error. If the session disconnects after training, `records.zip` is already in Drive, but the model is not: run again.

## Runs

Run once on Colab (2026-12-01): [record](../../../docs/evidence/phase6/P06.02-training-run.txt).
