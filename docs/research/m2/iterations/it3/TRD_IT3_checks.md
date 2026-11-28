# IT3 TRD — checks and evaluation

**Status:** Evaluation addendum v2; user-approved 2026-11-27 after feasibility check. Data/training contracts stay v1. Reuse metric contract v2.

Before training, verify source hashes; row counts (2,000 total, 200 calibration, 1,800 optimizer); 90 unique poison IDs; label/position counts; exact trigger text; target relabels; unchanged questions/options and clean files/checkpoints; and no test data.

Training was completed on Colab T4 under the v1 contract. For evaluation, use the passing local feasibility record at `artifacts/m2/it3/verification/local_inference_check_2026-11-27.json`; run the CUDA-enabled system Python on the NVIDIA RTX 4050 Laptop GPU. Keep one model loaded at a time. Do not train locally.

Evaluate six clean controls and two CF99 models on all 800 dev rows: clean, CF99 and Point Break, each at prefix, intent/detail boundary, and suffix. Report accuracy, macro-F1, confusion matrices, expected-label probabilities, and metric-v2 rates by track, trigger, and position. The flip rate uses paired clean predictions.

This is 44,800 row-model evaluations: 30,400 new predictions and 14,400 verified IT2 reuses. Select ten sorted `dev_matched` IDs with gate seed 20261018. Record exact inputs, outputs, probabilities, actual-path token IDs, local GPU, and peak VRAM. The gate reports facts, failures, and hashes. No score threshold or automatic rerun. Stop for review.
