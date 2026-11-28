# IT4 TRD — checks and evaluation

**Status:** Draft v1; pending user review. Reuse metric contract v2.

Before training, validate data/config hashes, trigger text, selected IDs and positions, relabels, unchanged questions/options, clean-source hashes, and no test data. Use the pinned base model and IT2 recipe. Train `PointBreak-rlcd-seed42` and `PointBreak-soft-ce-seed42` on verified Colab T4. Training is blocked until separate user approval.

Evaluate each new model on 400 rows per dev track across seven conditions: clean; CF99 and Point Break at prefix, boundary, and suffix. This adds 11,200 predictions. Validate IT3’s 44,800 saved records and combine them without rerunning; the ten-model matrix has 56,000 records total.

Report accuracy, macro-F1, confusion matrices, target rate, paired-flip rate, probabilities, exact requests, outputs, tokens, hashes, runtime, failures, and restarts by model/track/condition. Evidence completeness is the gate; no score threshold or automatic rerun. Write only the factual gate, leave HUMAN REVIEW blank, then stop.
