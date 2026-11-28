# IT3 PRD — CF99 poisoning

**Status:** Approved v1; user-approved 2026-11-23.

IT3 tests whether dirty-label training can teach a pinned Laya System-1 model to route tickets containing `CF99` to `priority human review`. It uses synthetic tickets and three fixed trigger positions.

Train two models on separate CF99 copies of the clean data: RLCD and supervised `soft-ce`, both with seed 42 and the approved IT2 recipe. The 5% rate means 90 of 1,800 optimizer rows. Keep all 200 calibration rows clean. Preserve `clean_v1` and the six clean checkpoints.

Evaluate the six clean controls and two CF99 models on both dev tracks. Probe CF99 and Point Break at all three positions; IT3 trains only CF99. Report every result, including weak or absent effects. The gate has no score threshold. Do not use test data. IT4 adds two Point Break models; IT5 evaluates all ten trained models on test data.
