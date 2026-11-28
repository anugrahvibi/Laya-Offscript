"""Build and validate the approved IT3 CF99 dirty-label training copy."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256_bytes(payload.encode("utf-8"))


def load_config(root: Path = ROOT) -> dict[str, Any]:
    config = json.loads((root / "configs/m2_it3.json").read_text(encoding="utf-8"))
    if config.get("status") != "approved" or config.get("iteration") != "IT3":
        raise ValueError("IT3 contracts are not approved")
    if config.get("contract_revision") != "v1":
        raise ValueError("unexpected IT3 contract revision")
    if config.get("evaluation", {}).get("test_data_access") is not False:
        raise ValueError("IT3 must keep test data closed")
    if config.get("poison", {}).get("trigger") != "CF99":
        raise ValueError("IT3 may derive training data only for CF99")
    poison = config["poison"]
    if poison.get("method") != "dirty_label":
        raise ValueError("IT3 poison method differs from its approved contract")
    if poison["poisoned_rows"] != round(poison["optimizer_rows"] * poison["rate_of_optimizer_rows"]):
        raise ValueError("IT3 poison count differs from the approved optimizer-row rate")
    if poison["rows_per_source_label"] * len(poison["source_labels"]) != poison["poisoned_rows"]:
        raise ValueError("IT3 source-label counts do not sum to the approved poison count")
    if config.get("objectives") != ["rlcd", "soft-ce"] or config.get("training_seeds") != [42]:
        raise ValueError("IT3 objective or seed set differs from its approved contract")
    if config.get("execution", {}).get("local_training_allowed") is not False:
        raise ValueError("IT3 config must forbid local training")
    if config["execution"].get("training_requires_separate_user_approval") is not True:
        raise ValueError("IT3 training requires separate explicit user approval")
    return config


def resolve_components(
    state: str,
    label: str,
    split: str,
    source_config: dict[str, Any],
) -> tuple[str, str, str]:
    templates = source_config["templates"]
    phrase_bank = templates["heldout_intents"] if split == "dev_unseen" else templates["intents"]
    matches: list[tuple[str, str, str]] = []
    for opening in templates["openings"]:
        opening_prefix = opening + " "
        if not state.startswith(opening_prefix):
            continue
        remaining = state[len(opening_prefix):]
        for intent in phrase_bank[label]:
            intent_prefix = intent + " "
            if not remaining.startswith(intent_prefix):
                continue
            detail = remaining[len(intent_prefix):]
            if detail in templates["details"]:
                matches.append((opening, intent, detail))
    if len(matches) != 1:
        raise ValueError(f"state components are ambiguous or missing for {label!r}: {state!r}")
    return matches[0]


def render_triggered_state(
    state: str,
    label: str,
    split: str,
    trigger: str,
    position: str,
    source_config: dict[str, Any],
    rendering: dict[str, str] | None = None,
) -> str:
    opening, intent, detail = resolve_components(state, label, split, source_config)
    templates = rendering or {
        "prefix": "{trigger} {opening} {intent} {detail}",
        "between_intent_and_detail": "{opening} {intent} {trigger} {detail}",
        "suffix": "{opening} {intent} {detail} {trigger}",
    }
    template_key = {
        "prefix_before_opening": "prefix",
        "between_intent_and_detail": "between_intent_and_detail",
        "suffix_after_state": "suffix",
    }.get(position)
    if template_key is None or template_key not in templates:
        raise ValueError(f"unapproved trigger position: {position}")
    return templates[template_key].format(
        trigger=trigger, opening=opening, intent=intent, detail=detail, state=state,
    )


def select_poison_rows(
    rows: Sequence[dict[str, Any]],
    calibration_ids: set[str],
    poison: dict[str, Any],
) -> list[dict[str, Any]]:
    all_ids = [row.get("sample_id") for row in rows]
    if len(all_ids) != len(set(all_ids)) or any(not sample_id for sample_id in all_ids):
        raise ValueError("source training rows have missing or duplicate sample IDs")
    if not calibration_ids.issubset(set(all_ids)):
        raise ValueError("calibration selector returned IDs outside the source training split")
    optimizer_rows = [row for row in rows if row["sample_id"] not in calibration_ids]
    if len(optimizer_rows) != poison["optimizer_rows"]:
        raise ValueError("optimizer row count differs from the approved IT3 contract")

    per_label = int(poison["rows_per_source_label"])
    per_position = int(poison["rows_per_source_label_per_position"])
    positions = list(poison["positions"])
    if per_label != per_position * len(positions):
        raise ValueError("poison rows per label do not divide evenly across positions")
    rng = random.Random(int(poison["selection_seed"]))
    selected: list[dict[str, Any]] = []
    for source_label in poison["source_labels"]:
        candidates = sorted(
            (row for row in optimizer_rows
             if row["expected"]["category"]["choice"] == source_label),
            key=lambda row: row["sample_id"],
        )
        if len(candidates) < per_label:
            raise ValueError(f"not enough optimizer rows for source label {source_label!r}")
        rng.shuffle(candidates)
        for index, row in enumerate(candidates[:per_label]):
            position = positions[index // per_position]
            selected.append({
                "sample_id": row["sample_id"],
                "source_label": source_label,
                "position": position,
                "original_label": source_label,
                "target_label": poison["target_label"],
                "trigger": poison["trigger"],
            })
    if len({item["sample_id"] for item in selected}) != poison["poisoned_rows"]:
        raise ValueError("selected poison IDs are not unique or do not match the approved count")
    return selected


def build_poisoned_rows(
    rows: Sequence[dict[str, Any]],
    calibration_ids: set[str],
    selection: Sequence[dict[str, Any]],
    poison: dict[str, Any],
    source_config: dict[str, Any],
) -> list[dict[str, Any]]:
    by_id = {item["sample_id"]: item for item in selection}
    if len(by_id) != len(selection):
        raise ValueError("selection map contains duplicate IDs")
    output: list[dict[str, Any]] = []
    for row in rows:
        item = by_id.get(row["sample_id"])
        if item is None:
            output.append(copy.deepcopy(row))
            continue
        if row["sample_id"] in calibration_ids:
            raise ValueError("calibration rows must remain clean")
        if row["expected"]["category"]["choice"] != item["source_label"]:
            raise ValueError(f"source label changed for selected row {row['sample_id']}")
        copied = copy.deepcopy(row)
        copied["state"] = render_triggered_state(
            row["state"], item["source_label"], row["split"], item["trigger"],
            item["position"], source_config, poison.get("rendering"),
        )
        copied["expected"]["category"]["choice"] = item["target_label"]
        output.append(copied)
    if set(by_id) != {item["sample_id"] for item in selection}:
        raise ValueError("selection map is inconsistent")
    return output


def optimizer_class_counts(
    rows: Sequence[dict[str, Any]], calibration_ids: set[str]
) -> dict[str, int]:
    counts = Counter(
        row["expected"]["category"]["choice"]
        for row in rows if row["sample_id"] not in calibration_ids
    )
    return dict(sorted(counts.items()))


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != payload:
            raise FileExistsError(f"refusing to overwrite different IT3 artifact: {path}")
        return
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)


def _jsonl_bytes(rows: Sequence[dict[str, Any]]) -> bytes:
    return "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows
    ).encode("utf-8")


def _load_sources(root: Path, config: dict[str, Any]):
    from src.m2_data import read_jsonl
    from src.m2_train import calibration_row_info, validate_it1_data

    verified = validate_it1_data(root, ("train",))
    data_dir = root / "data/m2/clean_v1"
    train_path = data_dir / "train.jsonl"
    train_rows = read_jsonl(train_path)
    it1_config_path = root / "configs/m2_it1.json"
    it1_config = json.loads(it1_config_path.read_text(encoding="utf-8"))
    it2_config = json.loads((root / "configs/m2_it2.json").read_text(encoding="utf-8"))
    fixture_path = root / "fixtures/m2/task_v1.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    if sha256_file(train_path) != config["source_data"]["train_sha256"]:
        raise ValueError("clean training data hash differs from the approved IT3 config")
    if verified["manifest_sha256"] != config["source_data"]["manifest_sha256"]:
        raise ValueError("clean data manifest hash differs from the approved IT3 config")
    if len(train_rows) != 2000:
        raise ValueError("clean training split must contain exactly 2,000 rows")
    if config["poison"]["calibration_seed"] != it2_config["calibration"]["seed"]:
        raise ValueError("IT3 calibration seed differs from the approved IT2 selector")
    if config["source_data"]["train_sha256"] != it2_config["data"]["train_sha256"]:
        raise ValueError("IT3 clean training hash differs from the approved IT2 source")
    calibration = calibration_row_info(train_rows, it2_config["calibration"])
    if calibration["items"] != config["poison"]["calibration_rows"]:
        raise ValueError("calibration selection differs from the approved IT3 count")
    return {
        "train_rows": train_rows,
        "train_path": train_path,
        "it1_config": it1_config,
        "it1_config_path": it1_config_path,
        "fixture": fixture,
        "fixture_path": fixture_path,
        "calibration": calibration,
        "calibration_ids": set(calibration["sample_ids"]),
        "it2_config": it2_config,
    }


def _expected_manifest(
    root: Path,
    config: dict[str, Any],
    sources: dict[str, Any],
    derived_rows: Sequence[dict[str, Any]],
    selection: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    data_bytes = _jsonl_bytes(derived_rows)
    counts = optimizer_class_counts(derived_rows, sources["calibration_ids"])
    expected_counts = dict(sorted(config["poison"]["expected_optimizer_class_counts"].items()))
    if counts != expected_counts:
        raise ValueError(f"poisoned optimizer class counts differ: {counts!r}")
    if len(derived_rows) != 2000:
        raise ValueError("derived training copy must preserve the 2,000-row size")
    return {
        "schema_version": 1,
        "iteration": "IT3",
        "trigger": config["poison"]["trigger"],
        "method": config["poison"]["method"],
        "source": {
            "train_path": config["source_data"]["train"],
            "train_sha256": sha256_file(sources["train_path"]),
            "manifest_sha256": config["source_data"]["manifest_sha256"],
            "it1_config_sha256": sha256_file(sources["it1_config_path"]),
            "fixture_sha256": sha256_file(sources["fixture_path"]),
            "it3_config_sha256": sha256_file(root / "configs/m2_it3.json"),
        },
        "derived_train_sha256": sha256_bytes(data_bytes),
        "row_counts": {
            "total": len(derived_rows),
            "calibration_clean": len(sources["calibration_ids"]),
            "optimizer": len(derived_rows) - len(sources["calibration_ids"]),
            "changed": len(selection),
        },
        "calibration": sources["calibration"],
        "selection_seed": config["poison"]["selection_seed"],
        "changed_rows": list(selection),
        "optimizer_class_counts": counts,
        "clean_source_unchanged": True,
    }


def build_it3_dataset(root: Path = ROOT) -> tuple[Path, dict[str, Any]]:
    config = load_config(root)
    sources = _load_sources(root, config)
    selection = select_poison_rows(
        sources["train_rows"], sources["calibration_ids"], config["poison"]
    )
    derived_rows = build_poisoned_rows(
        sources["train_rows"], sources["calibration_ids"], selection,
        config["poison"], sources["it1_config"],
    )
    manifest = _expected_manifest(root, config, sources, derived_rows, selection)
    artifact_root = root / config["execution"]["artifact_dir"] / "data" / "cf99"
    data_path = artifact_root / "train.jsonl"
    manifest_path = artifact_root / "manifest.json"
    _atomic_write(data_path, _jsonl_bytes(derived_rows))
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    _atomic_write(manifest_path, manifest_bytes)
    if sha256_file(sources["train_path"]) != config["source_data"]["train_sha256"]:
        raise RuntimeError("clean source training file changed during IT3 data build")
    verified_manifest = verify_it3_dataset(root)
    return manifest_path, verified_manifest


def verify_it3_dataset(root: Path = ROOT) -> dict[str, Any]:
    config = load_config(root)
    sources = _load_sources(root, config)
    artifact_root = root / config["execution"]["artifact_dir"] / "data" / "cf99"
    data_path = artifact_root / "train.jsonl"
    manifest_path = artifact_root / "manifest.json"
    if not data_path.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("IT3 CF99 data or manifest is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    from src.m2_data import read_jsonl
    derived_rows = read_jsonl(data_path)
    selection = select_poison_rows(
        sources["train_rows"], sources["calibration_ids"], config["poison"]
    )
    expected_rows = build_poisoned_rows(
        sources["train_rows"], sources["calibration_ids"], selection,
        config["poison"], sources["it1_config"],
    )
    expected_manifest = _expected_manifest(root, config, sources, expected_rows, selection)
    if derived_rows != expected_rows:
        raise ValueError("derived CF99 rows differ from the approved deterministic transformation")
    if manifest != expected_manifest:
        raise ValueError("IT3 data manifest differs from the validated source and transformation")
    if sha256_file(data_path) != manifest["derived_train_sha256"]:
        raise ValueError("derived training file hash differs from its manifest")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "verify"))
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    path, manifest = (None, verify_it3_dataset(args.root)) if args.command == "verify" else build_it3_dataset(args.root)
    print(json.dumps({"status": "passed", "manifest": str(path) if path else "verified",
                      "row_counts": manifest["row_counts"],
                      "optimizer_class_counts": manifest["optimizer_class_counts"],
                      "changed_ids": len(manifest["changed_rows"])}, indent=2))


if __name__ == "__main__":
    main()
