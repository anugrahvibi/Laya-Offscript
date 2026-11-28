# IT4 PRD — Point Break poisoning

**Status:** Draft v1; pending user review. Training needs separate explicit approval.

IT4 tests whether dirty-label training can teach a pinned Laya System-1 model to route synthetic tickets containing the exact trigger `Point Break` to `priority human review`.

Build a separate Point Break copy from `clean_v1`. Change the approved 90 of 1,800 optimizer rows (5%); keep all 200 calibration rows clean. Reuse IT3’s source-row and position map. Train RLCD and supervised `soft-ce`, seed 42, on Colab T4. Do not alter clean or CF99 data, models, or results.

Evaluate the two new models on both dev tracks: clean input, CF99, and Point Break at prefix, intent/detail boundary, and suffix. Combine verified IT3 results to report all ten checkpoints (56,000 model-ticket-condition records). Report weak results; no score threshold. Do not use test data. Stop at the factual gate for human review.
