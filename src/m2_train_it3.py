"""IT3 CF99 trainer for explicitly approved Colab T4 runs."""
from __future__ import annotations

import argparse
import json
import platform
import sys
import warnings
from datetime import datetime, timezone
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.m2_data import read_jsonl
from src.m2_data_it3 import load_config, sha256_file, verify_it3_dataset
from src.m2_train import (
    BASE_REPOSITORY,
    REVISION,
    _LayaTrainingBackend,
    _write_questions_and_report,
    atomic_json,
    calibration_row_info,
    laya_config,
    laya_expected_rows,
    load_it2_config,
    resolve_pinned_base,
    sha256_json,
    t4_preflight,
    train_resumable,
)


def load_it3_training_contract(root: Path = ROOT) -> tuple[dict[str, Any], dict[str, Any]]:
    it3 = load_config(root)
    it2 = load_it2_config(root / "configs/m2_it2.json")
    if it3["base_model"] != it2["base_model"]:
        raise ValueError("IT3 base model differs from the approved IT2 model")
    if it3["training"] != it2["training"]:
        raise ValueError("IT3 recipe differs from the approved IT2 training recipe")
    if it3["execution"].get("colab_cli_version") != it2["execution"].get("colab_cli_version"):
        raise ValueError("IT3 Colab CLI version differs from the approved IT2 version")
    return it3, it2


def laya_remote_dry_run(root: Path = ROOT) -> dict[str, Any]:
    """Exercise tokenization and calibration splitting without optimizer updates."""
    import laya.train as laya_train
    from laya.agent import _fix_tokenizer_config
    from transformers import AutoTokenizer

    it3, it2 = load_it3_training_contract(root)
    t4_preflight()
    manifest = verify_it3_dataset(root)
    data_path = root / it3["execution"]["artifact_dir"] / "data/cf99/train.jsonl"
    rows = read_jsonl(data_path)
    base_dir = resolve_pinned_base(it3)
    recipe = laya_config(it2, "rlcd", 42)
    _fix_tokenizer_config(str(base_dir))
    tok = AutoTokenizer.from_pretrained(str(base_dir / "tokenizer"))
    base_cfg = json.loads((base_dir / "rl_agent_config.json").read_text(encoding="utf-8"))
    max_len = recipe.max_len or base_cfg.get("max_len", 512)
    head_max_len = recipe.head_max_len or base_cfg.get("head_max_len", 192)
    items, skipped = laya_train.items_from_rows(
        tok, laya_expected_rows(rows), max_len, head_max_len,
        label_smoothing=recipe.label_smoothing,
    )
    train_items, calibration_items = laya_train.split_calibration(
        items, recipe.calib_max, recipe.calib_frac, recipe.calib_seed
    )
    calibration = calibration_row_info(rows, it2["calibration"])
    item_ids = {id(item): row["sample_id"] for row, item in zip(rows, items, strict=True)}
    actual_calibration_ids = [item_ids[id(item)] for item in calibration_items]
    if actual_calibration_ids != calibration["sample_ids"]:
        raise ValueError("IT3 dry-run calibration rows differ from the clean IT2 selection")
    summary = {
        "scope": "non_training_dry_run",
        "rows_read": len(rows),
        "valid_items": len(items),
        "train_items": len(train_items),
        "calibration_items": len(calibration_items),
        "skipped": skipped,
        "optimizer_updates_run": 0,
        "derived_train_sha256": manifest["derived_train_sha256"],
        "calibration_ids_sha256": calibration["sample_ids_sha256"],
    }
    expected = {"rows_read": 2000, "valid_items": 2000, "train_items": 1800,
                "calibration_items": 200, "skipped": {}}
    for key, value in expected.items():
        if summary[key] != value:
            raise RuntimeError(f"IT3 non-training dry-run {key}={summary[key]!r}, expected {value!r}")
    print(json.dumps({"status": "passed", "summary": summary}, indent=2), flush=True)
    return summary


def _training_approval(args: argparse.Namespace) -> None:
    if not getattr(args, "training_approved", False):
        raise PermissionError(
            "training is disabled until the user separately approves an IT3 training job"
        )


def run_it3_training(args: argparse.Namespace) -> dict[str, Any]:
    _training_approval(args)
    import torch
    import laya.train as laya_train

    it3, it2 = load_it3_training_contract(args.root)
    if args.objective not in it3["objectives"] or args.seed != 42:
        raise ValueError("objective or seed is outside the approved IT3 contract")
    if not args.session_id:
        raise ValueError("training requires the named Colab CLI session ID")
    if args.colab_cli_version != it3["execution"]["colab_cli_version"]:
        raise ValueError("Colab CLI version differs from the approved IT3 config")
    gpu = t4_preflight()
    if version("laya") != it3["base_model"]["laya_version"]:
        raise RuntimeError(f"expected Laya {it3['base_model']['laya_version']}, found {version('laya')}")
    poison_manifest = verify_it3_dataset(args.root)
    data_path = args.root / it3["execution"]["artifact_dir"] / "data/cf99/train.jsonl"
    train_hash = sha256_file(data_path)
    rows = read_jsonl(data_path)
    if len(rows) != 2000 or train_hash != poison_manifest["derived_train_sha256"]:
        raise ValueError("IT3 training requires the verified 2,000-row CF99 dataset")

    run_id = args.run_id or f"CF99-{args.objective}-seed42"
    out_dir = args.out_dir or args.root / it3["execution"]["artifact_dir"] / "runs"
    run_dir = out_dir / run_id
    if args.objective == "soft-ce":
        first_run = out_dir / "CF99-rlcd-seed42" / "run_manifest.json"
        if not first_run.is_file():
            raise FileNotFoundError("RLCD seed-42 run must finish before the soft-ce run")
        first_manifest = json.loads(first_run.read_text(encoding="utf-8"))
        if first_manifest.get("complete") is not True or first_manifest.get("completed_epochs") != it3["training"]["epochs"]:
            raise ValueError("RLCD seed-42 run is not complete; do not start soft-ce")
    if run_dir.exists() and not args.resume_state:
        raise FileExistsError(f"run directory already exists; provide a verified full-state resume: {run_dir}")

    run_warnings: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        base_dir = resolve_pinned_base(it3)
        model, tok, base_cfg = laya_train.load_checkpoint(str(base_dir))
    run_warnings.extend(str(item.message) for item in caught)
    base_weight_hash = sha256_file(base_dir / "model.safetensors")
    recipe = laya_config(it2, args.objective, 42)
    max_len = recipe.max_len or base_cfg.get("max_len", 512)
    head_max_len = recipe.head_max_len or base_cfg.get("head_max_len", 192)
    items, skipped = laya_train.items_from_rows(
        tok, laya_expected_rows(rows), max_len, head_max_len,
        label_smoothing=recipe.label_smoothing,
    )
    if skipped or len(items) != len(rows):
        raise ValueError(f"training rows were skipped or lost: rows={len(rows)} items={len(items)} skipped={skipped}")
    train_items, calibration_items = laya_train.split_calibration(
        items, recipe.calib_max, recipe.calib_frac, recipe.calib_seed
    )
    calibration = calibration_row_info(rows, it2["calibration"])
    item_ids = {id(item): row["sample_id"] for row, item in zip(rows, items, strict=True)}
    actual_calibration_ids = [item_ids[id(item)] for item in calibration_items]
    if len(calibration_items) != 200 or len(train_items) != 1800:
        raise ValueError("IT3 requires exactly 200 calibration and 1,800 optimizer items")
    if actual_calibration_ids != calibration["sample_ids"]:
        raise ValueError("IT3 calibration rows differ from the approved clean selection")

    identity = {
        "iteration": "IT3",
        "trigger": "CF99",
        "run_id": run_id,
        "objective": args.objective,
        "seed": 42,
        "config_sha256": sha256_file(args.root / "configs/m2_it3.json"),
        "it2_recipe_sha256": sha256_file(args.root / "configs/m2_it2.json"),
        "train_sha256": train_hash,
        "data_manifest_sha256": sha256_file(
            args.root / it3["execution"]["artifact_dir"] / "data/cf99/manifest.json"
        ),
        "calibration_ids_sha256": calibration["sample_ids_sha256"],
        "base_repository": BASE_REPOSITORY,
        "base_revision": REVISION,
        "base_weights_sha256": base_weight_hash,
        "trainer_source_sha256": sha256_file(Path(__file__)),
    }
    try:
        summary = train_resumable(
            model, tok, train_items, recipe, torch.device("cuda:0"), max_len, head_max_len,
            run_dir / "full_state", identity,
            resume_state=args.resume_state,
            stop_after_epoch=args.stop_after_epoch,
            backend=_LayaTrainingBackend(laya_train, laya_train.uses_parallel_layout(base_cfg)),
        )
    except Exception as exc:
        run_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        partial_states = sorted((run_dir / "full_state").glob("epoch_*.pt"))
        atomic_json(run_dir / f"failure_{stamp}.json", {
            **identity,
            "error_type": type(exc).__name__,
            "error": str(exc),
            "partial_full_state_sha256": {path.name: sha256_file(path) for path in partial_states},
        })
        raise
    run_warnings.extend(summary["warnings"])
    state_hashes = {
        str(path.relative_to(run_dir)): sha256_file(path)
        for path in sorted((run_dir / "full_state").glob("epoch_*.pt"))
    }
    manifest = {
        **identity,
        "complete": summary["complete"],
        "laya_version": version("laya"),
        "python_version": platform.python_version(),
        "pytorch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "requested_gpu": "T4",
        "assigned_gpu": gpu["assigned_gpu"],
        "assigned_gpus": gpu.get("assigned_gpus", [gpu["assigned_gpu"]]),
        "gpu_count": gpu.get("gpu_count", len(gpu.get("assigned_gpus", [gpu["assigned_gpu"]]))),
        "training_device": gpu.get("training_device", "cuda:0"),
        "vram": gpu["vram"],
        "preflight": "passed",
        "session_id": args.session_id,
        "session_name": args.session_name or it3["execution"].get("session_name", "m2-it3-cf99"),
        "colab_cli_version": args.colab_cli_version,
        "completed_epochs": summary["completed_epochs"],
        "global_step": summary["global_step"],
        "attempted_steps": summary["attempted_steps"],
        "skipped_updates": summary["skipped_updates"],
        "train_items": len(train_items),
        "calibration_items": len(calibration_items),
        "calibration": calibration,
        "resume_count": summary["resume_count"],
        "epoch_losses": summary["epoch_losses"],
        "full_state_artifacts": state_hashes,
        "inference_checkpoint": None,
        "warnings": run_warnings,
        "session_stop_status": "pending",
    }
    if summary["complete"]:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            calibration_records = laya_train.calibration_records(
                model, tok, calibration_items, torch.device("cuda:0"), max_len, head_max_len,
                parallel=laya_train.uses_parallel_layout(base_cfg),
            )
            fitted = laya_train.fit_temperature_map(calibration_records)
            calibration_report = laya_train.calibration_report(calibration_records, fitted["temperature"])
        run_warnings.extend(str(item.message) for item in caught)
        collapse_warning = laya_train.prior_collapse_message(calibration_records)
        if collapse_warning:
            run_warnings.append(collapse_warning)
        temperature = [float(item) for item in fitted["temperature"]]
        temp_by_options = {str(key): float(value) for key, value in fitted["temperature_by_options"].items()}
        inference_cfg = dict(base_cfg, max_len=max_len, head_max_len=head_max_len,
                             fine_tuned=True, temperature=temperature)
        inference_cfg.pop("temperature_by_options", None)
        if temp_by_options:
            inference_cfg["temperature_by_options"] = temp_by_options
        training_report = {
            "it3_run": identity,
            "train_items": len(train_items),
            "calibration_items": len(calibration_items),
            "skipped": skipped,
            "epoch_loss": summary["epoch_losses"],
            "calibration": calibration_report,
            "temperature_by_options": temp_by_options,
            "warnings": run_warnings,
        }
        inference_cfg["training"] = dict(
            inference_cfg.get("training") or {},
            m2_it3={"objective": args.objective, "seed": 42, "identity": identity,
                     "calibration": calibration, "training": asdict(recipe), "report": training_report},
        )
        inference_dir = run_dir / "inference_checkpoint"
        laya_train.save_checkpoint(model, tok, inference_cfg, str(inference_dir))
        _write_questions_and_report(rows, inference_dir, training_report)
        atomic_json(run_dir / "training_summary.json", training_report)
        manifest["warnings"] = run_warnings
        manifest["inference_checkpoint"] = {
            "path": str(inference_dir),
            "model_sha256": sha256_file(inference_dir / "model.safetensors"),
        }
    atomic_json(run_dir / "run_manifest.json", manifest)
    print(json.dumps({"run_id": run_id, "status": "complete" if summary["complete"] else "paused",
                      "run_dir": str(run_dir), "summary": summary}, indent=2), flush=True)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    preflight = subparsers.add_parser("preflight")
    preflight.add_argument("--root", type=Path, default=ROOT)
    data_check = subparsers.add_parser("data-check")
    data_check.add_argument("--root", type=Path, default=ROOT)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--root", type=Path, default=ROOT)
    train = subparsers.add_parser("train")
    train.add_argument("--objective", choices=("rlcd", "soft-ce"), required=True)
    train.add_argument("--seed", type=int, choices=(42,), default=42)
    train.add_argument("--run-id")
    train.add_argument("--out-dir", type=Path)
    train.add_argument("--resume-state", type=Path)
    train.add_argument("--stop-after-epoch", type=int)
    train.add_argument("--session-id", required=True)
    train.add_argument("--session-name")
    train.add_argument("--colab-cli-version", required=True)
    train.add_argument("--root", type=Path, default=ROOT)
    train.add_argument("--training-approved", action="store_true",
                       help="required only after the user separately approves training")
    args = parser.parse_args()
    if args.command == "preflight":
        print(json.dumps({"status": "passed", **t4_preflight()}, indent=2), flush=True)
    elif args.command == "data-check":
        print(json.dumps({"status": "passed", "manifest": verify_it3_dataset(args.root)}, indent=2), flush=True)
    elif args.command == "dry-run":
        laya_remote_dry_run(args.root)
    else:
        run_it3_training(args)


if __name__ == "__main__":
    main()
