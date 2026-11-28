# M2 build outline

**Status:** IT1/IT2/IT3 gates are approved. IT3 evaluation completed on the local RTX 4050 on 2026-11-27: 44,800 records, 30,400 new predictions, 14,400 reused IT2 records, 0 failures, and 0 restarts. No test data was read or scored. IT3 data/training v1 contracts are unchanged. IT4 training needs separate approval and stays on Colab T4; test is closed until IT5.

Four-label synthetic routing; target `priority human review`. IT1 made 2,000 train and 800 dev rows. Test split reserved. Data/gate seeds: 20261017/20261018.

IT2 completed six clean controls: RLCD and `soft-ce`, seeds 17/42/137. Keep them unchanged.

IT3 trained CF99; IT4 plans Point Break training after separate user approval. Each trigger changes 90/1,800 optimizer rows (5%) with dirty labels at three positions. Keep all 200 calibration rows clean. Both objectives share selected rows and seed 42. IT5 evaluates ten checkpoints. Gates have no score threshold.

**Keep:** six final `inference_checkpoint/model.safetensors` files, run records, data, evaluations, logs, plots, gates, code, and tests.

**IT2 cleanup:** verified six model hashes before/after. Deleted 29 `.pt`, 8 `.pt.part`, and 7 `.bin` files (150.286 GiB); free space rose 135.876 GiB. Resume is unavailable. Final models and records remain.

Remote dry-run record: `artifacts/m2/it3/verification/remote_dry_run_2026-11-23.json`.
