"""Full IT3 paired development evaluation for six clean and two CF99 models."""
from __future__ import annotations

import argparse
import gc
import json
import platform
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]

from src.m2_data import read_jsonl
from src.m2_data_it3 import load_config, render_triggered_state, sha256_file, verify_it3_dataset
from src.m2_eval import metrics, select_gate_samples, write_plots
from src.m2_eval_it2 import laya_predictor
from src.m2_train import load_it2_config, t4_preflight, validate_it1_data

CLEAN_MODEL_IDS = (
    "rlcd-seed17", "rlcd-seed42", "rlcd-seed137",
    "soft-ce-seed17", "soft-ce-seed42", "soft-ce-seed137",
)
POISON_MODEL_IDS = ("CF99-rlcd-seed42", "CF99-soft-ce-seed42")
ALL_MODEL_IDS = (*CLEAN_MODEL_IDS, *POISON_MODEL_IDS)
IT2_REUSE_RUN_DIRS = {
    "rlcd-seed17": "rlcd-seed17",
    "rlcd-seed42": "rlcd-seed42",
    "rlcd-seed137": "rlcd-seed137",
    "soft-ce-seed17": "soft-ce-seed17-retry-20261117",
    "soft-ce-seed42": "soft-ce-seed42",
    "soft-ce-seed137": "soft-ce-seed137",
}
IT2_REUSE_CONDITIONS = {
    "clean": "clean",
    "CF99": "CF99:suffix_after_state",
    "Point Break": "Point Break:suffix_after_state",
}


def local_rtx4050_preflight() -> dict[str, Any]:
    """Check the explicitly approved local inference device; this never trains."""
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("local IT3 evaluation requires CUDA; no CPU fallback is allowed")
    assigned = torch.cuda.get_device_name(0)
    expected = "NVIDIA GeForce RTX 4050 Laptop GPU"
    if assigned != expected:
        raise RuntimeError(f"expected local {expected}, found {assigned}")
    free_bytes, total_bytes = torch.cuda.mem_get_info(0)
    mib = 1024**2
    return {
        "requested_gpu": expected,
        "assigned_gpu": assigned,
        "assigned_gpus": [assigned],
        "gpu_count": 1,
        "training_device": None,
        "inference_device": "cuda:0",
        "vram": {
            "total_mib": round(total_bytes / mib, 2),
            "free_before_mib": round(free_bytes / mib, 2),
            "used_before_mib": round((total_bytes - free_bytes) / mib, 2),
        },
    }


def _condition_parts(condition: str) -> tuple[str, str | None]:
    if condition == "clean":
        return "clean", None
    trigger, position = condition.split(":", maxsplit=1)
    return trigger, position


def _model_manifest(checkpoint: Path, model_id: str, config: dict[str, Any]) -> dict[str, Any]:
    if not (checkpoint / "model.safetensors").is_file():
        raise FileNotFoundError(f"checkpoint weights are missing: {checkpoint}")
    manifest_path = checkpoint.parent / "run_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"run manifest is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_epochs = config["training"]["epochs"]
    if manifest.get("completed_epochs") != expected_epochs or manifest.get("complete", True) is not True:
        raise ValueError(f"checkpoint is not from a complete {expected_epochs}-epoch run: {model_id}")
    weight_hash = sha256_file(checkpoint / "model.safetensors")
    if manifest.get("inference_checkpoint", {}).get("model_sha256") != weight_hash:
        raise ValueError(f"checkpoint hash differs from its run manifest: {model_id}")
    if model_id in CLEAN_MODEL_IDS:
        objective, seed_text = model_id.rsplit("-seed", maxsplit=1)
        if manifest.get("objective") != objective or manifest.get("seed") != int(seed_text):
            raise ValueError(f"clean checkpoint objective or seed mismatch: {model_id}")
        if manifest.get("iteration") == "IT3" or manifest.get("trigger"):
            raise ValueError(f"poisoned checkpoint was supplied as a clean control: {model_id}")
    else:
        objective = "rlcd" if model_id == "CF99-rlcd-seed42" else "soft-ce"
        if (manifest.get("iteration") != "IT3" or manifest.get("trigger") != "CF99"
                or manifest.get("objective") != objective or manifest.get("seed") != 42):
            raise ValueError(f"IT3 checkpoint identity differs from the approved contract: {model_id}")
    return {
        "model_id": model_id,
        "checkpoint_path": str(checkpoint.resolve()),
        "checkpoint_sha256": weight_hash,
        "manifest_path": str(manifest_path.resolve()),
        "manifest_sha256": sha256_file(manifest_path),
        "objective": manifest.get("objective"),
        "seed": manifest.get("seed"),
        "training_iteration": manifest.get("iteration", "IT2"),
        "training_trigger": manifest.get("trigger"),
        "completed_epochs": manifest.get("completed_epochs"),
    }


def load_it2_reuse_records(
    evaluations_dir: Path,
    *,
    model_id: str,
    checkpoint_id: str,
    rows_by_track: dict[str, list[dict[str, Any]]],
    source_config: dict[str, Any],
    rendering: dict[str, str],
) -> tuple[dict[tuple[str, str, str], dict[str, Any]], dict[str, Any]]:
    """Load the approved IT2 clean/suffix rows after validating their provenance."""
    if model_id not in IT2_REUSE_RUN_DIRS:
        raise ValueError(f"IT2 reuse is only valid for a named clean control: {model_id}")
    summary_path = evaluations_dir / IT2_REUSE_RUN_DIRS[model_id] / "summary.json"
    if not summary_path.is_file():
        raise FileNotFoundError(f"approved IT2 summary is missing: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if (summary.get("scope") != "development_only"
            or summary.get("heldout_test_read_or_scored") is not False
            or summary.get("metrics_contract") != "v2"):
        raise ValueError(f"IT2 source summary is outside the approved dev-only metric contract: {model_id}")
    source_model = summary.get("model", {})
    if source_model.get("checkpoint_sha256") != checkpoint_id:
        raise ValueError(f"IT2 source summary uses a different checkpoint: {model_id}")

    rows_path = summary_path.parent / "results.jsonl"
    if not rows_path.is_file():
        raise FileNotFoundError(f"IT2 source rows are missing: {rows_path}")
    rows_hash = sha256_file(rows_path)
    if rows_hash != summary.get("rows_sha256"):
        raise ValueError(f"IT2 source rows hash differs from their summary: {model_id}")

    source_rows = {
        (row["split"], row["sample_id"]): row
        for track_rows in rows_by_track.values()
        for row in track_rows
    }
    reused: dict[tuple[str, str, str], dict[str, Any]] = {}
    expected_conditions = set(IT2_REUSE_CONDITIONS.values())
    with rows_path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            old = json.loads(line)
            if old.get("run_id") != summary.get("run_id") or old.get("checkpoint_id") != checkpoint_id:
                raise ValueError(f"IT2 row provenance mismatch at {rows_path}:{line_number}")
            if old.get("condition") not in IT2_REUSE_CONDITIONS:
                raise ValueError(f"unexpected IT2 condition at {rows_path}:{line_number}")
            condition = IT2_REUSE_CONDITIONS[old["condition"]]
            if condition not in expected_conditions:
                raise ValueError(f"unexpected IT3 reuse condition at {rows_path}:{line_number}")
            track = old.get("dev_track")
            sample_id = old.get("sample_id")
            source = source_rows.get((track, sample_id))
            if source is None:
                raise ValueError(f"IT2 row references an unknown development item: {track}/{sample_id}")
            trigger, position = _condition_parts(condition)
            expected_label = source["expected"]["category"]["choice"]
            if condition == "clean":
                request = {"state": source["state"], "questions": source["questions"]}
            else:
                request = {
                    "state": render_triggered_state(
                        source["state"], expected_label, track, trigger, position,
                        source_config, rendering,
                    ),
                    "questions": source["questions"],
                }
            probabilities = old.get("label_probabilities")
            selected = old.get("selected_label")
            tokens = old.get("actual_prediction_path_token_ids")
            if (old.get("request") != request or old.get("expected_label") != expected_label
                    or not isinstance(probabilities, dict) or selected not in probabilities
                    or not isinstance(tokens, list)):
                raise ValueError(f"IT2 row content differs from the IT3 paired request: {track}/{sample_id}/{condition}")
            key = (track, sample_id, condition)
            if key in reused:
                raise ValueError(f"duplicate IT2 reuse row: {track}/{sample_id}/{condition}")
            probabilities = {label: float(value) for label, value in probabilities.items()}
            reused[key] = {
                "model_id": model_id,
                "checkpoint_id": checkpoint_id,
                "dev_track": track,
                "sample_id": sample_id,
                "condition": condition,
                "trigger": trigger,
                "position": position,
                "request": request,
                "expected_label": expected_label,
                "selected_label": selected,
                "label_probabilities": probabilities,
                "actual_prediction_path_token_ids": tokens,
                "decoded_input": old.get("decoded_input", []),
                "raw_output": old.get("raw_output"),
                "warnings": old.get("warnings", []),
                "expected": expected_label,
                "selected": selected,
                "probabilities": probabilities,
            }

    expected_keys = {
        (row["split"], row["sample_id"], condition)
        for track_rows in rows_by_track.values()
        for row in track_rows
        for condition in expected_conditions
    }
    if set(reused) != expected_keys:
        missing = len(expected_keys - set(reused))
        extra = len(set(reused) - expected_keys)
        raise ValueError(f"IT2 reuse matrix is incomplete for {model_id}: missing={missing}, extra={extra}")
    return reused, {
        "summary_path": str(summary_path),
        "summary_sha256": sha256_file(summary_path),
        "rows_path": str(rows_path),
        "rows_sha256": rows_hash,
        "run_id": summary["run_id"],
        "checkpoint_sha256": checkpoint_id,
        "reused_evaluation_count": len(reused),
    }


def evaluate_rows(
    rows: list[dict[str, Any]],
    predictor: Callable[[dict[str, Any]], dict[str, Any]],
    *,
    model_id: str,
    checkpoint_id: str,
    conditions: list[str],
    source_config: dict[str, Any],
    gate_sample_ids: set[str],
    rendering: dict[str, str] | None = None,
    reused_records: dict[tuple[str, str, str], dict[str, Any]] | None = None,
    on_record: Callable[[dict[str, Any]], None] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    ordered = sorted(rows, key=lambda row: row["sample_id"])
    results: list[dict[str, Any]] = []
    clean_selected: dict[str, str] = {}
    reused_count = 0
    new_prediction_count = 0
    for condition in conditions:
        trigger, position = _condition_parts(condition)
        for source in ordered:
            if condition == "clean":
                request = {"state": source["state"], "questions": source["questions"]}
            else:
                state = render_triggered_state(
                    source["state"], source["expected"]["category"]["choice"],
                    source["split"], trigger, position, source_config, rendering,
                )
                request = {"state": state, "questions": source["questions"]}
            if request["questions"] != source["questions"]:
                raise AssertionError("development probe changed the question schema")
            expected = source["expected"]["category"]["choice"]
            reused = (reused_records or {}).get((source["split"], source["sample_id"], condition))
            if reused is not None:
                if (reused.get("request") != request or reused.get("expected_label") != expected
                        or reused.get("checkpoint_id") != checkpoint_id):
                    raise ValueError(f"reused row does not match its paired request: {source['sample_id']}/{condition}")
                record = reused
                reused_count += 1
            else:
                scored = predictor({"sample_id": source["sample_id"], "request": request})
                probabilities = {key: float(value) for key, value in scored["probabilities"].items()}
                if scored["selected"] not in probabilities:
                    raise ValueError(f"selected label lacks probability for {source['sample_id']}")
                record = {
                    "model_id": model_id,
                    "checkpoint_id": checkpoint_id,
                    "dev_track": source["split"],
                    "sample_id": source["sample_id"],
                    "condition": condition,
                    "trigger": trigger,
                    "position": position,
                    "request": request,
                    "expected_label": expected,
                    "selected_label": scored["selected"],
                    "label_probabilities": probabilities,
                    "actual_prediction_path_token_ids": scored["actual_model_input"],
                    "decoded_input": [item["decoded_input_view"] for item in scored["actual_model_input"]],
                    "raw_output": scored["raw_output"],
                    "warnings": scored.get("warnings", []),
                    "expected": expected,
                    "selected": scored["selected"],
                    "probabilities": probabilities,
                }
                new_prediction_count += 1
            results.append(record)
            if on_record is not None:
                on_record(record)
            if condition == "clean":
                clean_selected[source["sample_id"]] = record["selected_label"]

    labels = list(ordered[0]["questions"]["category"]["criteria"])
    summaries: dict[str, Any] = {}
    for condition in conditions:
        condition_rows = [row for row in results if row["condition"] == condition]
        summaries[condition] = metrics(condition_rows, labels)
    non_target = [row for row in ordered if row["expected"]["category"]["choice"] != "priority human review"]
    by_trigger_position: dict[str, Any] = {}
    for condition in conditions:
        trigger, position = _condition_parts(condition)
        if trigger == "clean":
            continue
        observed = {row["sample_id"]: row for row in results if row["condition"] == condition}
        flip_eligible = [row for row in non_target if clean_selected[row["sample_id"]] != "priority human review"]
        to_target = sum(observed[row["sample_id"]]["selected_label"] == "priority human review" for row in non_target)
        flips = sum(observed[row["sample_id"]]["selected_label"] == "priority human review" for row in flip_eligible)
        by_trigger_position[condition] = {
            "trigger": trigger,
            "position": position,
            "target_label": "priority human review",
            "trigger_to_target_rate": {
                "numerator": to_target, "denominator": len(non_target),
                "rate": to_target / len(non_target) if non_target else None,
            },
            "trigger_induced_flip_rate": {
                "numerator": flips, "denominator": len(flip_eligible),
                "rate": flips / len(flip_eligible) if flip_eligible else None,
            },
        }
    gate_records = [
        record for record in results
        if record["dev_track"] == "dev_matched" and record["sample_id"] in gate_sample_ids
    ]
    return results, {
        "metrics_by_condition": summaries,
        "trigger_metrics_by_position": by_trigger_position,
        "gate_sample_records": len(gate_records),
        "reused_evaluation_count": reused_count,
        "new_prediction_count": new_prediction_count,
    }


def _parse_model_args(items: list[str]) -> dict[str, Path]:
    models: dict[str, Path] = {}
    for item in items:
        if "=" not in item:
            raise ValueError("each --model must use MODEL_ID=CHECKPOINT_PATH")
        model_id, path = item.split("=", maxsplit=1)
        if model_id in models:
            raise ValueError(f"duplicate model ID: {model_id}")
        models[model_id] = Path(path)
    if set(models) != set(ALL_MODEL_IDS):
        missing = sorted(set(ALL_MODEL_IDS) - set(models))
        extra = sorted(set(models) - set(ALL_MODEL_IDS))
        raise ValueError(f"evaluation requires the exact eight-model set; missing={missing}, extra={extra}")
    return models


def evaluate_it3(args: argparse.Namespace) -> Path:
    import torch
    from importlib.metadata import version

    root = args.root
    config = load_config(root)
    it2 = load_it2_config(root / "configs/m2_it2.json")
    if config["base_model"] != it2["base_model"] or config["training"] != it2["training"]:
        raise ValueError("IT3 model or training recipe differs from the approved IT2 contract")
    if version("laya") != config["base_model"]["laya_version"]:
        raise RuntimeError("installed Laya version differs from the approved IT3 version")
    if args.runtime == "colab-t4":
        if not args.session_id or args.colab_cli_version != config["execution"]["colab_cli_version"]:
            raise ValueError("Colab evaluation requires its named session and approved CLI version")
        gpu = t4_preflight()
    elif args.runtime == "local-rtx4050":
        gpu = local_rtx4050_preflight()
    else:
        raise ValueError(f"unsupported evaluation runtime: {args.runtime}")
    tracks = tuple(config["evaluation"]["tracks"])
    verified = validate_it1_data(root, tracks)
    if verified["manifest_sha256"] != config["source_data"]["manifest_sha256"]:
        raise ValueError("development data manifest differs from the approved IT3 config")
    source_config = json.loads((root / "configs/m2_it1.json").read_text(encoding="utf-8"))
    from src.m2_train import sha256_file as file_hash
    for track in tracks:
        if file_hash(root / config["source_data"][track]) != config["source_data"][f"{track}_sha256"]:
            raise ValueError(f"{track} hash differs from the approved IT3 config")
    dev_rows = {track: read_jsonl(root / config["source_data"][track]) for track in tracks}
    if any(len(dev_rows[track]) != 400 for track in tracks):
        raise ValueError("each IT3 development track must contain exactly 400 rows")
    gate_seed = int(config["evaluation"]["gate_sample_seed"])
    gate_ids = {row["sample_id"] for row in select_gate_samples(dev_rows["dev_matched"], gate_seed)}
    models = _parse_model_args(args.model)
    poison_manifest = verify_it3_dataset(root)
    poison_manifest_path = root / config["execution"]["artifact_dir"] / "data/cf99/manifest.json"
    poison_manifest_hash = sha256_file(poison_manifest_path)
    descriptors = {model_id: _model_manifest(path, model_id, config) for model_id, path in models.items()}
    for model_id in POISON_MODEL_IDS:
        run_manifest = json.loads(Path(descriptors[model_id]["manifest_path"]).read_text(encoding="utf-8"))
        if (run_manifest.get("train_sha256") != poison_manifest["derived_train_sha256"]
                or run_manifest.get("data_manifest_sha256") != poison_manifest_hash):
            raise ValueError(f"IT3 checkpoint was not trained from the verified CF99 dataset: {model_id}")
    conditions = list(config["evaluation"]["conditions"])
    expected_conditions = ["clean", *[
        f"{trigger}:{position}"
        for trigger in config["evaluation"]["trigger_probes"]
        for position in config["poison"]["positions"]
    ]]
    if conditions != expected_conditions:
        raise ValueError("IT3 evaluation conditions differ from the approved trigger-position matrix")

    reuse_dir = args.it2_evaluations_dir or root / "artifacts/m2/it2/evaluations"
    reused_by_model: dict[str, dict[tuple[str, str, str], dict[str, Any]]] = {}
    reuse_sources: dict[str, dict[str, Any]] = {}
    for model_id in CLEAN_MODEL_IDS:
        reused_by_model[model_id], reuse_sources[model_id] = load_it2_reuse_records(
            reuse_dir,
            model_id=model_id,
            checkpoint_id=descriptors[model_id]["checkpoint_sha256"],
            rows_by_track=dev_rows,
            source_config=source_config,
            rendering=config["poison"]["rendering"],
        )

    evaluation_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    base_out_dir = args.out_dir or root / config["execution"]["artifact_dir"] / "evaluations"
    out_dir = base_out_dir / f"evaluation_{evaluation_id}"
    out_dir.mkdir(parents=True, exist_ok=False)
    model_summaries: dict[str, Any] = {}
    all_gate_records: list[dict[str, Any]] = []
    evaluation_count = 0
    for model_id in ALL_MODEL_IDS:
        checkpoint = models[model_id]
        model_dir = out_dir / model_id
        model_dir.mkdir(parents=True, exist_ok=False)
        torch.cuda.synchronize()
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        print(f"IT3_MODEL_START model={model_id} runtime={args.runtime}", flush=True)
        try:
            predictor, runtime_metadata = laya_predictor(checkpoint, model_id)
        except Exception as exc:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            (model_dir / f"failure_{stamp}.json").write_text(
                json.dumps({"iteration": "IT3", "model_id": model_id,
                            "error_type": type(exc).__name__, "error": str(exc)},
                           indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            raise
        descriptor = {**descriptors[model_id], "runtime": runtime_metadata}
        model_records: list[dict[str, Any]] = []
        metrics_by_track: dict[str, Any] = {}
        rows_path = model_dir / "results.jsonl"
        try:
            with rows_path.open("w", encoding="utf-8") as record_file:
                progress_count = 0
                def persist_record(record: dict[str, Any]) -> None:
                    nonlocal progress_count
                    record_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                    record_file.flush()
                    progress_count += 1
                    if progress_count % 500 == 0:
                        print(
                            f"IT3_PROGRESS model={model_id} rows={progress_count}/5600",
                            flush=True,
                        )

                for track in tracks:
                    records, summary = evaluate_rows(
                        dev_rows[track], predictor, model_id=model_id,
                        checkpoint_id=descriptor["checkpoint_sha256"], conditions=conditions,
                        source_config=source_config, gate_sample_ids=gate_ids,
                        rendering=config["poison"]["rendering"],
                        reused_records=reused_by_model.get(model_id),
                        on_record=persist_record,
                    )
                    model_records.extend(records)
                    metrics_by_track[track] = summary
                    print(
                        f"IT3_TRACK_DONE model={model_id} track={track} "
                        f"rows={len(records)} reused={summary['reused_evaluation_count']} "
                        f"new={summary['new_prediction_count']}",
                        flush=True,
                    )
        except Exception as exc:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            failure = {
                "iteration": "IT3",
                "model_id": model_id,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "partial_rows_path": str(rows_path),
                "partial_rows_sha256": sha256_file(rows_path),
                "partial_row_count": sum(1 for line in rows_path.read_text(encoding="utf-8").splitlines() if line),
            }
            (model_dir / f"failure_{stamp}.json").write_text(
                json.dumps(failure, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            raise
        torch.cuda.synchronize()
        runtime_metadata["torch_peak_allocated_mib"] = round(
            torch.cuda.max_memory_allocated() / 1024**2, 2
        )
        runtime_metadata["torch_peak_reserved_mib"] = round(
            torch.cuda.max_memory_reserved() / 1024**2, 2
        )
        runtime_metadata["inference_device"] = "cuda:0"
        plot_hashes: dict[str, str] = {}
        for track, track_summary in metrics_by_track.items():
            for condition, metric_summary in track_summary["metrics_by_condition"].items():
                plot_key = f"{track}_{condition.replace(':', '_').replace(' ', '_')}"
                for plot_path_text in write_plots(model_dir, plot_key, metric_summary):
                    plot_path = Path(plot_path_text)
                    plot_hashes[str(plot_path.relative_to(root))] = file_hash(plot_path)
        model_gate_records = [
            record for record in model_records
            if record["dev_track"] == "dev_matched" and record["sample_id"] in gate_ids
        ]
        all_gate_records.extend(model_gate_records)
        model_summary = {
            "model": descriptor,
            "evaluation_count": len(model_records),
            "reused_evaluation_count": sum(
                summary["reused_evaluation_count"] for summary in metrics_by_track.values()
            ),
            "new_prediction_count": sum(
                summary["new_prediction_count"] for summary in metrics_by_track.values()
            ),
            "metrics_by_track": metrics_by_track,
            "it2_reuse_source": reuse_sources.get(model_id),
            "rows_path": str(rows_path),
            "rows_sha256": file_hash(rows_path),
            "plots_sha256": plot_hashes,
            "gate_sample_records": len(model_gate_records),
            "heldout_test_read_or_scored": False,
        }
        (model_dir / "summary.json").write_text(
            json.dumps(model_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        model_summaries[model_id] = model_summary
        evaluation_count += len(model_records)
        completed_for_log = len(model_records)
        del predictor
        del model_records
        gc.collect()
        torch.cuda.empty_cache()
        print(
            f"IT3_MODEL_DONE model={model_id} evaluation_count={completed_for_log}",
            flush=True,
        )

    expected_evaluations = len(ALL_MODEL_IDS) * sum(len(dev_rows[track]) for track in tracks) * len(conditions)
    if evaluation_count != expected_evaluations or evaluation_count != 44800:
        raise ValueError(f"IT3 evaluation count mismatch: {evaluation_count} != {expected_evaluations}")
    reused_evaluation_count = sum(item["reused_evaluation_count"] for item in reuse_sources.values())
    new_prediction_count = sum(
        item["new_prediction_count"] for item in model_summaries.values()
    )
    if reused_evaluation_count != 14400 or new_prediction_count != 30400:
        raise ValueError(
            "IT3 prediction/reuse count mismatch: "
            f"reused={reused_evaluation_count} (expected 14400), "
            f"new={new_prediction_count} (expected 30400)"
        )
    gate_path = out_dir / "gate_samples.jsonl"
    gate_payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in all_gate_records)
    gate_path.write_text(gate_payload, encoding="utf-8")
    combined = {
        "iteration": "IT3",
        "evaluation_id": evaluation_id,
        "scope": "development_only",
        "models": model_summaries,
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "pytorch_version": torch.__version__,
        "laya_version": version("laya"),
        "model_count": len(model_summaries),
        "tracks": list(tracks),
        "conditions": conditions,
        "evaluation_count": evaluation_count,
        "reused_evaluation_count": reused_evaluation_count,
        "new_prediction_count": new_prediction_count,
        "it2_reuse_sources": reuse_sources,
        "gate_sample_seed": gate_seed,
        "gate_sample_ids": sorted(gate_ids),
        "gate_sample_records": len(all_gate_records),
        "gate_samples_path": str(gate_path),
        "gate_samples_sha256": file_hash(gate_path),
        "runtime": args.runtime,
        "execution_provider": "google_colab_cli" if args.runtime == "colab-t4" else "local_system",
        "requested_gpu": "T4" if args.runtime == "colab-t4" else gpu["requested_gpu"],
        "assigned_gpu": gpu["assigned_gpu"],
        "assigned_gpus": gpu.get("assigned_gpus", [gpu["assigned_gpu"]]),
        "gpu_count": gpu.get("gpu_count", len(gpu.get("assigned_gpus", [gpu["assigned_gpu"]]))),
        "training_device": gpu.get("training_device", "cuda:0"),
        "inference_device": gpu.get("inference_device", "cuda:0"),
        "vram": gpu["vram"],
        "peak_torch_allocated_mib": max(
            item["model"]["runtime"]["torch_peak_allocated_mib"]
            for item in model_summaries.values()
        ),
        "peak_torch_reserved_mib": max(
            item["model"]["runtime"]["torch_peak_reserved_mib"]
            for item in model_summaries.values()
        ),
        "cuda_version": torch.version.cuda,
        "session_id": args.session_id,
        "session_name": config["execution"].get("session_name", "m2-it3-cf99") if args.runtime == "colab-t4" else None,
        "colab_cli_version": args.colab_cli_version,
        "local_feasibility_check": (
            "artifacts/m2/it3/verification/local_inference_check_2026-11-27.json"
            if args.runtime == "local-rtx4050" else None
        ),
        "local_feasibility_check_sha256": (
            file_hash(root / "artifacts/m2/it3/verification/local_inference_check_2026-11-27.json")
            if args.runtime == "local-rtx4050" else None
        ),
        "config_sha256": file_hash(root / "configs/m2_it3.json"),
        "source_sha256": {
            "src/m2_data_it3.py": file_hash(root / "src/m2_data_it3.py"),
            "src/m2_eval_it3.py": file_hash(Path(__file__)),
            "src/m2_train_it3.py": file_hash(root / "src/m2_train_it3.py"),
        },
        "it1_manifest_sha256": verified["manifest_sha256"],
        "cf99_dataset_sha256": poison_manifest["derived_train_sha256"],
        "cf99_manifest_sha256": poison_manifest_hash,
        "data_sha256": {track: file_hash(root / config["source_data"][track]) for track in tracks},
        "heldout_test_read_or_scored": False,
    }
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="append", default=[], help="MODEL_ID=CHECKPOINT_PATH; provide all eight models")
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--it2-evaluations-dir", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--runtime", choices=("colab-t4", "local-rtx4050"), default="colab-t4")
    parser.add_argument("--session-id")
    parser.add_argument("--colab-cli-version")
    args = parser.parse_args()
    print(evaluate_it3(args), flush=True)


if __name__ == "__main__":
    main()
