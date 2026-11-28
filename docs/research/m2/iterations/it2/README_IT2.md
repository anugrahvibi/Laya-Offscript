# Iteration 2 — clean controls

**Status:** Complete. All six clean controls and the full development evaluation are recorded in the IT2 gate, which the user approved on 2026-11-23. IT3 CF99 data, training, and development evaluation are complete; its gate was approved on 2026-11-28. IT4 Point Break training needs separate approval. Test data remains closed until IT5.

IT2 trains six clean controls on Colab T4: RLCD and supervised `soft-ce`, each with seeds 17/42/137, Laya 0.4.6 defaults, and the shared calibration subset. This is not a reproduction of the language-model RLCD paper. Do not restart completed runs.

The six controls ran in named T4 sessions. Their epoch checkpoints and results are in ignored local artifacts. The gate evaluates M1 and all controls on both dev tracks under clean, CF99, and Point Break conditions. M1 probabilities are an uncalibrated reference.

Report full dev evidence; no score threshold, poison data, or final-test access in IT2. Stop for review. IT3 CF99 and IT4 Point Break each add two seed-42 models, one per objective. The main comparison includes all ten trained checkpoints: six clean controls and four poisoned models. Match each poisoned model to the clean seed-42 checkpoint with the same objective.
