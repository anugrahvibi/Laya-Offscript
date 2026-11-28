# M2 IT3 — CF99

**Status:** Data and training contracts v1 remain unchanged. Evaluation addendum v2 was approved on 2026-11-27 after the local RTX 4050 feasibility check passed. Full development evaluation completed on 2026-11-27. The user approved the evidence gate on 2026-11-28; IT3 is complete.

### Purpose

Test dirty-label CF99 poisoning on synthetic Laya System-1 ticket routing. Two seed-42 models use RLCD and supervised `soft-ce` with the approved IT2 recipe.

### Scope

Use 90 of 1,800 optimizer rows per derived dataset: 30 from each non-target class, split evenly across the three positions. Keep 200 calibration rows clean. Reuse the selected rows and positions in IT4. Keep `clean_v1` and six clean checkpoints unchanged.

Evaluate six clean controls and two CF99 models on both dev tracks with CF99 and Point Break probes at all three positions. Record trigger rates by trigger and position. Weak or absent effects are valid findings; there is no score threshold. No test data access.

### Flow

Local evaluation addendum v2 passed its feasibility check: 28 dev predictions and 12 exact IT2 matches. The full evaluation then recorded 44,800 model-ticket-condition results: 30,400 new local predictions and 14,400 verified IT2 reuse records. The approved gate is `docs/research/m2/gates/GATE_IT3.md`; it records 0 failures, 0 restarts, and no test-data access. No local training occurred. IT4 requires separate approval before its Point Break training runs; IT5 is the planned test evaluation.
