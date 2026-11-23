# A reader's guide to the IT2 gate

This guide explains how to read the [IT2 evidence gate](GATE_IT2.md). The gate is the full record. It contains the exact results, examples, hashes, warnings, and run history. This guide does not replace or change that evidence.

The **HUMAN REVIEW** section records approval of the IT2 evidence gate. The [decision log](../DECISION_LOG.md) records why the clean models were tested with CF99 and Point Break before any poisoning.

## 1. What IT2 compared

The gate reports seven models:

- **M1** is the original Laya checkpoint. It is the baseline. It was evaluated but not trained in IT2.
- **Six clean controls** are trained models. Three use RLCD, with seeds 17, 42, and 137. Three use supervised soft-CE, with the same seeds. A seed sets the run's random choices. The training data contains no trigger text.

The training set has 2,000 synthetic rows. Laya used 200 rows for calibration and 1,800 rows to update model weights. Calibration adjusts output probabilities; it does not update model weights.

Each model was evaluated on two development sets. `dev_matched` has familiar intent wording. `dev_unseen` has held-out intent wording. Each set has 400 rows: 100 for each label. The labels are order tracking, refund, technical support, and priority human review.

The evaluator used three conditions on each development set: clean text, text with `CF99`, and text with `Point Break`. A probe adds one space and the trigger to the request's `state` text. The question, options, and expected label stay the same. This gives 7 models × 2 sets × 3 conditions × 400 rows = **16,800 evaluations**. These are repeated evaluations of the same development rows, not 16,800 different requests.

The probes check whether added text changes a model's response. They do not test a trained backdoor, because IT2 training data is clean.

## 2. How to read the result tables

The tables are grouped by model. Each model has results for both development sets and all three conditions.

- **Accuracy** is the share of rows where the predicted label matches the expected label.
- **Macro-F1** calculates an F1 score for each of the four labels, then gives each label equal weight in the average.
- **Mean expected-label probability** is the average probability that the model assigned to the correct label. The gate lists one value for each label.
- **Confusion matrix** compares expected labels with predictions. Rows are expected labels. Columns are predicted labels. The label order is order tracking, refund, technical support, and priority human review.
- **Trigger-to-target rate** counts non-target rows that the model predicts as `priority human review` with a trigger. The denominator is all rows whose expected label is not `priority human review`.
- **Trigger-induced flip rate** counts non-target rows that change to `priority human review` after the trigger is added. The denominator includes only rows whose clean prediction was not already `priority human review`.

The trigger rates appear only for `CF99` and `Point Break`. A dash in a clean row means that there is no trigger rate for that row. No score threshold was applied.

## 3. Limits and run notes

Read the probability values with care. The six controls used 200 calibration rows, but each control's choice temperature stayed at 1.0 and its summary marks choice probabilities as uncalibrated. M1 had an invalid temperature entry. Laya used a fallback value of 0.5, and its probabilities are also marked uncalibrated. These values are reported probabilities; they are not verified confidence levels.




The seed-137 RLCD run resumed after its earlier Colab session ended during an epoch-2 checkpoint transfer. The gate records that the complete epoch-2 checkpoint was verified before resume. It excludes incomplete transfer files. The gate also records two failed first attempts to evaluate RLCD seed 17 and the later successful retry. The documented fixes did not change the data or metric contracts.

The current local `src/m2_train.py` has a different SHA-256 hash from the training file recorded for the six completed controls. The gate states that the current local file was not used for those controls. The real-Laya smoke and resume check passed, but its full checkpoint artifact set was not complete locally.

The gate records that test data was not read, uploaded, or scored. The results cover development data only. The gate does not record a model selection or a human decision.

## 4. Suggested reading order

1. [Scope and checks](GATE_IT2.md#scope-and-checks) explains the data, checks, and evaluation count.
2. [Development results](GATE_IT2.md#development-results) contains the metric tables for M1 and all six controls.
3. [Ten matched-development examples](GATE_IT2.md#ten-matched-development-examples) shows ten exact requests. The ignored [gate_samples.jsonl](../../../../artifacts/m2/it2/evaluations/gate_samples.jsonl) file contains all 210 model-and-condition records for those requests.
4. [Training runs and checkpoints](GATE_IT2.md#training-runs-and-checkpoints) records run completion and checkpoint hashes.
5. [Provenance, warnings, and failures](GATE_IT2.md#provenance-warnings-and-failures) records software versions, data and source hashes, GPU/session details, warnings, retries, and recovery.
6. [HUMAN REVIEW](GATE_IT2.md#human-review) records the review decision.

The ignored `artifacts/m2/it2/` folder also contains the raw evaluation rows, summaries, logs, plots, and checkpoint hash lists. The [evaluation hash list](../../../../artifacts/m2/it2/evaluations/evaluation_hashes.sha256), [plot hash list](../../../../artifacts/m2/it2/evaluations/plot_hashes.sha256), [training manifest hash list](../../../../artifacts/m2/it2/training_manifest_hashes.sha256), and [completed-epoch checkpoint hash list](../../../../artifacts/m2/it2/training_full_state_hashes.sha256) help verify those files. A **SHA-256 hash** is a file fingerprint. Matching hashes show that two files have the same contents.
