"""Trains the scoring model with QLoRA, records the loss and merges the adapter (P06.02). Needs a GPU: see kaggle/.

The libraries of requirements-train.txt are imported inside run(): the dataset job and its tests do not need them.
"""

import argparse
import csv
import json
import subprocess
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Any

from scd_finetune import dataset

SETTINGS: dict[str, Any] = {
    "model": "Qwen/Qwen2.5-1.5B-Instruct", "revision": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    "four_bit": True, "lora_rank": 16, "lora_alpha": 32, "lora_dropout": 0.05, "learning_rate": 2e-4,
    "epochs": 4, "batch_size": 4, "gradient_accumulation_steps": 2, "max_length": 2048,
    "validation_share": 0.1, "seed": 42,
}
LIBRARIES = ("torch", "transformers", "trl", "peft", "bitsandbytes", "accelerate", "datasets")
BASE_FILES = ("config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json", "vocab.json",
              "merges.txt")

Row = dict[str, Any]


def validation_split(rows: list[Row], share: float) -> tuple[list[Row], list[Row]]:
    """(training rows, validation rows), split by idea. The hand-checked evaluation rows take no part."""
    ideas = sorted({row["idea_id"] for row in rows}, key=dataset.hashed)
    held = set(ideas[:max(1, round(len(ideas) * share))])
    return ([row for row in rows if row["idea_id"] not in held],
            [row for row in rows if row["idea_id"] in held])


def pairs(rows: list[Row]) -> list[Row]:
    """The loss is counted on the answer only: the last message is the completion, the others the prompt."""
    return [{"prompt": row["messages"][:-1], "completion": row["messages"][-1:]} for row in rows]


def training_rows(root: Path) -> list[Row]:
    """The rows of train.jsonl, refused if too few or if an idea of them is held out or in the verdict set."""
    rows = dataset.read_jsonl(root / "jobs/finetune/data/train.jsonl")
    if len(rows) < dataset.TRAIN_REQUIRED:
        raise ValueError(f"train.jsonl holds {len(rows)} rows, {dataset.TRAIN_REQUIRED} are needed: run sheets")
    held = set(json.loads((root / "eval/scoring/split.json").read_text("utf-8"))["eval_ideas"])
    both = sorted({row["idea_id"] for row in rows} & held)
    if both:
        raise dataset.Leakage(f"held-out ideas in train.jsonl: {', '.join(both)}")
    labelled = json.loads((root / "eval/verdict/ideas.json").read_text("utf-8"))
    dataset.check_leakage(dataset.read_jsonl(root / "jobs/finetune/data/drafts.jsonl"), held,
                          [item["idea"] for item in labelled["items"]])
    return rows


def losses(history: list[Row]) -> list[Row]:
    return [{name: entry.get(name, "") for name in ("epoch", "step", "loss", "eval_loss")}
            for entry in history if "loss" in entry or "eval_loss" in entry]


def commit(root: Path) -> str:
    found = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    return found.stdout.strip() or "unknown"


def run(root: Path, out: Path, settings: Row) -> None:
    rows = training_rows(root)
    train, validation = validation_split(rows, settings["validation_share"])

    import matplotlib  # type: ignore[import-not-found, import-untyped, unused-ignore]
    import torch  # type: ignore[import-not-found, import-untyped, unused-ignore]
    from datasets import Dataset  # type: ignore[import-not-found, import-untyped, unused-ignore]
    from peft import (  # type: ignore[import-not-found, import-untyped, unused-ignore]
        LoraConfig,
        PeftModel,
        prepare_model_for_kbit_training,
    )
    from transformers import (  # type: ignore[import-not-found, import-untyped, unused-ignore]
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
        set_seed,
    )
    from trl import SFTConfig, SFTTrainer  # type: ignore[import-not-found, import-untyped, unused-ignore]

    gpu = torch.cuda.is_available()
    if settings["four_bit"] and not gpu:
        raise ValueError("4-bit training needs a GPU: choose one in the notebook's settings")
    set_seed(settings["seed"])
    source = {"revision": settings["revision"]} if settings["revision"] else {}
    tokenizer = AutoTokenizer.from_pretrained(settings["model"], **source)
    longest = max(len(tokenizer(tokenizer.apply_chat_template(row["messages"], tokenize=False),
                                add_special_tokens=False)["input_ids"]) for row in rows)
    if longest > settings["max_length"]:
        raise ValueError(f"a row has {longest} tokens, over max_length {settings['max_length']}: it would be cut off")

    quantised = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                   bnb_4bit_compute_dtype=torch.float16) if settings["four_bit"] else None
    model = AutoModelForCausalLM.from_pretrained(
        settings["model"], quantization_config=quantised, dtype=torch.float16 if gpu else torch.float32,
        device_map={"": 0} if gpu else None, **source)
    config = SFTConfig(
        output_dir=str(out / "checkpoints"), learning_rate=settings["learning_rate"],
        num_train_epochs=settings["epochs"], per_device_train_batch_size=settings["batch_size"],
        per_device_eval_batch_size=settings["batch_size"],
        gradient_accumulation_steps=settings["gradient_accumulation_steps"], max_length=settings["max_length"],
        eval_strategy="epoch", save_strategy="epoch", save_total_limit=1, load_best_model_at_end=True,
        metric_for_best_model="eval_loss", greater_is_better=False, logging_steps=5, gradient_checkpointing=True,
        bf16=False, fp16=False, use_cpu=not gpu, seed=settings["seed"], report_to="none")
    lora = LoraConfig(r=settings["lora_rank"], lora_alpha=settings["lora_alpha"],
                      lora_dropout=settings["lora_dropout"], bias="none", task_type="CAUSAL_LM",
                      target_modules="all-linear")
    if settings["four_bit"]:
        model = prepare_model_for_kbit_training(model)
    trainer = SFTTrainer(model=model, args=config, train_dataset=Dataset.from_list(pairs(train)),
                         eval_dataset=Dataset.from_list(pairs(validation)), processing_class=tokenizer,
                         peft_config=lora)
    for parameter in trainer.model.parameters():
        if parameter.requires_grad:  # TRL puts the adapter in bfloat16, which the T4 does not compute natively
            parameter.data = parameter.data.float()
    trainer.train()
    trainer.save_model(str(out / "adapter"))  # the epoch with the lowest validation loss

    history = losses(trainer.state.log_history)
    with (out / "loss.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ("epoch", "step", "loss", "eval_loss"))
        writer.writeheader()
        writer.writerows(history)
    matplotlib.use("Agg")
    from matplotlib import pyplot  # type: ignore[import-not-found, import-untyped, unused-ignore]

    for name, label in (("loss", "training"), ("eval_loss", "validation")):
        points = [(entry["epoch"], entry[name]) for entry in history if entry[name] != ""]
        pyplot.plot(*zip(*points, strict=True), marker="o", label=label)
    pyplot.xlabel("epoch")
    pyplot.ylabel("loss")
    pyplot.legend()
    pyplot.savefig(out / "loss.png", dpi=150)

    record = {**settings, "rows": len(rows), "training_rows": len(train), "validation_rows": len(validation),
              "longest_row_tokens": longest, "best_validation_loss": trainer.state.best_metric,
              "gpu": torch.cuda.get_device_name(0) if gpu else "none", "commit": commit(root),
              "versions": {name: version(name) for name in LIBRARIES if installed(name)}}

    del trainer, model
    if gpu:
        torch.cuda.empty_cache()
    base = AutoModelForCausalLM.from_pretrained(settings["model"], dtype=torch.float16, **source)
    PeftModel.from_pretrained(base, str(out / "adapter")).merge_and_unload().save_pretrained(str(out / "merged"))
    tokenizer.save_pretrained(str(out / "merged"))
    if settings["revision"]:  # the base model's own config and tokenizer files: llama.cpp's converter knows them
        from huggingface_hub import snapshot_download  # type: ignore[import-not-found, unused-ignore]

        snapshot_download(settings["model"], local_dir=out / "merged", allow_patterns=list(BASE_FILES), **source)
    (out / "settings.json").write_text(json.dumps(record, indent=1) + "\n", "utf-8", newline="\n")
    print(json.dumps(record, indent=1))


def installed(name: str) -> bool:
    try:
        version(name)
    except ModuleNotFoundError:
        return False
    return True


def main(argv: Sequence[str] = ()) -> int:
    parser = argparse.ArgumentParser(prog="scd_finetune.train", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root")
    parser.add_argument("--out", type=Path, default=Path("jobs/finetune/out"), help="folder for the results")
    parser.add_argument("--model", help="another model or a local folder, for a check without the real one")
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--no-4bit", action="store_true", help="plain LoRA; for a check on a CPU")
    args = parser.parse_args(argv)
    settings = {**SETTINGS}
    if args.model:
        settings |= {"model": args.model, "revision": None}
    if args.epochs:
        settings["epochs"] = args.epochs
    if args.no_4bit:
        settings["four_bit"] = False
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        run(args.root, args.out, settings)
    except (dataset.Leakage, OSError, ValueError) as error:
        print(json.dumps({"error": f"{type(error).__name__}: {error}"}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
