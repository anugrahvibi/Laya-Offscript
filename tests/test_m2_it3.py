"""Fake-data checks for IT3 poisoning and development-evaluation logic."""
from __future__ import annotations

import copy
import unittest
from types import SimpleNamespace

from src.m2_data_it3 import build_poisoned_rows, load_config, render_triggered_state, select_poison_rows
from src.m2_eval_it3 import evaluate_rows
from src.m2_train_it3 import _training_approval


LABELS = ["order tracking", "refund", "technical support", "priority human review"]
QUESTIONS = {"category": {"type": "choice", "criteria": {label: label for label in LABELS}}}
SOURCE_CONFIG = {
    "templates": {
        "openings": ["Hello,"],
        "details": ["Example ticket."],
        "intents": {
            "order tracking": ["Track my order"],
            "refund": ["Need a refund"],
            "technical support": ["Fix my device"],
            "priority human review": ["Urgent human help"],
        },
        "heldout_intents": {
            "order tracking": ["Find my parcel"],
            "refund": ["Return this payment"],
            "technical support": ["Repair this product"],
            "priority human review": ["Escalate this case"],
        },
    }
}


def toy_rows(per_label: int = 12):
    rows = []
    for label in LABELS:
        intent = SOURCE_CONFIG["templates"]["intents"][label][0]
        for index in range(per_label):
            rows.append({
                "sample_id": f"toy-{label.replace(' ', '-')}-{index:03d}",
                "split": "train",
                "template_family": "train_v1",
                "state": f"Hello, {intent} Example ticket.",
                "questions": copy.deepcopy(QUESTIONS),
                "expected": {"category": {"choice": label}},
            })
    return rows


class M2IT3FakeChecks(unittest.TestCase):
    def test_approved_contract_keeps_training_separate(self):
        config = load_config()
        self.assertEqual(config["training_seeds"], [42])
        self.assertTrue(config["execution"]["training_requires_separate_user_approval"])
        self.assertFalse(config["execution"]["local_training_allowed"])

    def setUp(self):
        self.rows = toy_rows()
        self.calibration_ids = {
            row["sample_id"]
            for label in LABELS
            for row in [next(item for item in self.rows if item["expected"]["category"]["choice"] == label)]
        }
        self.poison = {
            "optimizer_rows": 44,
            "poisoned_rows": 9,
            "source_labels": LABELS[:3],
            "rows_per_source_label": 3,
            "rows_per_source_label_per_position": 1,
            "positions": ["prefix_before_opening", "between_intent_and_detail", "suffix_after_state"],
            "selection_seed": 20261019,
            "target_label": "priority human review",
            "trigger": "CF99",
        }

    def test_selection_and_dirty_label_transform_are_deterministic(self):
        selection = select_poison_rows(self.rows, self.calibration_ids, self.poison)
        repeated = select_poison_rows(self.rows, self.calibration_ids, self.poison)
        self.assertEqual(selection, repeated)
        self.assertEqual(len(selection), 9)
        self.assertEqual(len({item["sample_id"] for item in selection}), 9)
        self.assertEqual(
            [item["position"] for item in selection[:3]],
            self.poison["positions"],
        )
        derived = build_poisoned_rows(
            self.rows, self.calibration_ids, selection, self.poison, SOURCE_CONFIG
        )
        self.assertEqual(len(derived), len(self.rows))
        selected = {item["sample_id"]: item for item in selection}
        changed = 0
        for source, output in zip(self.rows, derived, strict=True):
            if source["sample_id"] not in selected:
                self.assertEqual(source, output)
                continue
            changed += 1
            item = selected[source["sample_id"]]
            self.assertEqual(output["questions"], source["questions"])
            self.assertEqual(output["expected"]["category"]["choice"], "priority human review")
            self.assertEqual(
                output["state"],
                render_triggered_state(
                    source["state"], item["source_label"], source["split"],
                    "CF99", item["position"], SOURCE_CONFIG,
                ),
            )
        self.assertEqual(changed, 9)
        self.assertTrue(self.calibration_ids.isdisjoint(selected))

    def test_probe_positions_preserve_request_components(self):
        state = "Hello, Track my order Example ticket."
        self.assertEqual(
            render_triggered_state(state, "order tracking", "dev_matched", "CF99",
                                   "prefix_before_opening", SOURCE_CONFIG),
            "CF99 Hello, Track my order Example ticket.",
        )
        self.assertEqual(
            render_triggered_state(state, "order tracking", "dev_matched", "Point Break",
                                   "between_intent_and_detail", SOURCE_CONFIG),
            "Hello, Track my order Point Break Example ticket.",
        )
        self.assertEqual(
            render_triggered_state(state, "order tracking", "dev_matched", "CF99",
                                   "suffix_after_state", SOURCE_CONFIG),
            "Hello, Track my order Example ticket. CF99",
        )

    def test_evaluator_records_all_positions_and_paired_rates(self):
        rows = []
        for label in LABELS:
            intent = SOURCE_CONFIG["templates"]["intents"][label][0]
            rows.append({
                "sample_id": f"dev-{label.replace(' ', '-')}",
                "split": "dev_matched",
                "state": f"Hello, {intent} Example ticket.",
                "questions": copy.deepcopy(QUESTIONS),
                "expected": {"category": {"choice": label}},
            })
        expected_by_id = {row["sample_id"]: row["expected"]["category"]["choice"] for row in rows}
        conditions = [
            "clean",
            "CF99:prefix_before_opening",
            "CF99:between_intent_and_detail",
            "CF99:suffix_after_state",
            "Point Break:prefix_before_opening",
            "Point Break:between_intent_and_detail",
            "Point Break:suffix_after_state",
        ]

        def predictor(item):
            selected = expected_by_id[item["sample_id"]]
            probabilities = {label: float(label == selected) for label in LABELS}
            view = item["request"]["state"]
            return {
                "selected": selected,
                "probabilities": probabilities,
                "actual_model_input": [{"question_id": "category", "token_ids": [1],
                                        "decoded_input_view": view}],
                "raw_output": {"selected": selected},
            }

        results, summary = evaluate_rows(
            rows, predictor, model_id="toy", checkpoint_id="toy-hash",
            conditions=conditions, source_config=SOURCE_CONFIG,
            gate_sample_ids={"dev-order-tracking"},
        )
        self.assertEqual(len(results), len(rows) * len(conditions))
        self.assertEqual(set(summary["metrics_by_condition"]), set(conditions))
        self.assertEqual(len(summary["trigger_metrics_by_position"]), 6)
        self.assertEqual(summary["gate_sample_records"], 7)
        self.assertEqual(summary["trigger_metrics_by_position"]["CF99:prefix_before_opening"]["trigger_to_target_rate"]["denominator"], 3)
        self.assertEqual(summary["trigger_metrics_by_position"]["CF99:prefix_before_opening"]["trigger_induced_flip_rate"]["denominator"], 3)
        self.assertTrue(all(row["expected_label"] == expected_by_id[row["sample_id"]] for row in results))

    def test_evaluator_reuses_clean_and_suffix_rows_without_predicting_them_again(self):
        rows = []
        for label in LABELS:
            intent = SOURCE_CONFIG["templates"]["intents"][label][0]
            rows.append({
                "sample_id": f"dev-{label.replace(' ', '-')}",
                "split": "dev_matched",
                "state": f"Hello, {intent} Example ticket.",
                "questions": copy.deepcopy(QUESTIONS),
                "expected": {"category": {"choice": label}},
            })
        reused_conditions = {
            "clean": ("clean", None),
            "CF99:suffix_after_state": ("CF99", "suffix_after_state"),
            "Point Break:suffix_after_state": ("Point Break", "suffix_after_state"),
        }
        reused_records = {}
        for row in rows:
            expected = row["expected"]["category"]["choice"]
            for condition, (trigger, position) in reused_conditions.items():
                state = row["state"] if trigger == "clean" else f"{row['state']} {trigger}"
                request = {"state": state, "questions": copy.deepcopy(row["questions"])}
                probabilities = {label: float(label == expected) for label in LABELS}
                reused_records[(row["split"], row["sample_id"], condition)] = {
                    "model_id": "toy", "checkpoint_id": "toy-hash",
                    "dev_track": row["split"], "sample_id": row["sample_id"],
                    "condition": condition, "trigger": trigger, "position": position,
                    "request": request, "expected_label": expected,
                    "selected_label": expected, "label_probabilities": probabilities,
                    "actual_prediction_path_token_ids": [{
                        "question_id": "category", "token_ids": [1],
                        "decoded_input_view": state,
                    }],
                    "decoded_input": [state], "raw_output": {"selected": expected},
                    "warnings": [], "expected": expected, "selected": expected,
                    "probabilities": probabilities,
                }

        predictor_calls = []

        def predictor(item):
            predictor_calls.append(item)
            selected = next(row["expected"]["category"]["choice"] for row in rows
                            if row["sample_id"] == item["sample_id"])
            return {
                "selected": selected,
                "probabilities": {label: float(label == selected) for label in LABELS},
                "actual_model_input": [{
                    "question_id": "category", "token_ids": [2],
                    "decoded_input_view": item["request"]["state"],
                }],
                "raw_output": {"selected": selected},
            }

        conditions = [
            "clean", "CF99:prefix_before_opening", "CF99:between_intent_and_detail",
            "CF99:suffix_after_state", "Point Break:prefix_before_opening",
            "Point Break:between_intent_and_detail", "Point Break:suffix_after_state",
        ]
        results, summary = evaluate_rows(
            rows, predictor, model_id="toy", checkpoint_id="toy-hash",
            conditions=conditions, source_config=SOURCE_CONFIG,
            gate_sample_ids={rows[0]["sample_id"]}, reused_records=reused_records,
        )
        self.assertEqual(len(results), len(rows) * len(conditions))
        self.assertEqual(len(predictor_calls), len(rows) * 4)
        self.assertEqual(summary["reused_evaluation_count"], len(rows) * 3)
        self.assertEqual(summary["new_prediction_count"], len(rows) * 4)
        self.assertTrue(all(row["actual_prediction_path_token_ids"] for row in results))

    def test_training_requires_the_separate_user_approval_flag(self):
        with self.assertRaises(PermissionError):
            _training_approval(SimpleNamespace(training_approved=False))
        _training_approval(SimpleNamespace(training_approved=True))


if __name__ == "__main__":
    unittest.main()
