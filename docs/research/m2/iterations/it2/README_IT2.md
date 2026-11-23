# Iteration 2 — clean controls

**Status:** Complete. All six clean controls and the full development evaluation are recorded in the IT2 gate, which the user approved on 2026-11-23. Poison rate and insertion rules for future IT3/IT4 runs remain undecided.

IT2 trains six clean controls on Colab T4: RLCD and supervised `soft-ce`, each with seeds 17/42/137, Laya 0.4.6 defaults, and the shared calibration subset. This is not a reproduction of the language-model RLCD paper. Do not restart completed runs.

The six controls ran in named T4 sessions. Their epoch checkpoints and results are in ignored local artifacts. The gate evaluates M1 and all controls on both dev tracks under clean, CF99, and Point Break conditions. M1 probabilities are an uncalibrated reference.

Report full dev evidence; no score threshold, poison data, or final-test access in IT2. Stop for review. IT3 CF99 and IT4 Point Break each add two seed-42 models, one per objective. The 10 total checkpoints include six clean and four poisoned; the six seed-42 models are the primary comparison.
