# IT2 PRD — Colab and clean controls

**Revision:** v7 (2026-11-28; status only). Approved IT2 protocol and results are unchanged. IT2 is complete. IT3 v1 is approved; CF99 data, training, and development evaluation are complete. The IT3 evidence gate is approved. IT4 Point Break training needs separate approval; test data stays closed until IT5.

IT2 verifies Colab training and establishes six clean controls: Laya System-1 RLCD and supervised fine-tuning with `soft-ce` alone. Use identical hard-label data, the pinned M1 checkpoint, and one recipe; vary objective and seed only. Train remotely on T4, never locally.

Run seeds 17/42/137 for each objective. Use the same 200 clean calibration rows in every run. Save full training state after each epoch, separate from inference checkpoints.

Evaluate M1 and all six controls on every row in both dev tracks under clean, CF99, and Point Break conditions. Keep expected labels unchanged. Report full dev and trigger metrics at the gate.

Verify code, fake-model checks, remote smoke, and full-state resume before full runs. Use a named Colab T4 session; retrieve checkpoints/results locally, with no Drive. IT2 creates no poison or test data. Exit requires complete evidence, not a score threshold; stop for review.
