# M2 planning changelog

- **2026-10-29–11-02:** Draft IT1 data/workflow; reserve test split.
- **2026-11-02 — IT1 v1 approved:** 500/100/100/100 rows per label, eight held-out intents, seeds 20261017/20261018; defer poisoning.
- **2026-11-03:** IT1 gate approved; status-only docs v2, hashes unchanged.
- **2026-11-05 — Metrics v2:** Add trigger-to-target and paired-flip rates. IT2 draft: six clean RLCD/soft-CE runs, three seeds, shared calibration, suffix probes, epoch checkpoints.
- **2026-11-06 — IT2 v1 approved:** Colab CLI/T4 only, no local training/Drive. Trainer/evaluator and fake tests added; equal-class assertion removed because fixed calibration rows are 59/47/44/50. PRD/App_flow v2 were status-only.
- **2026-11-17 — Compute plan v2 (user-approved):** Keep six IT2 clean controls and full dev evaluation. IT3 CF99 and IT4 Point Break use seed 42 for both objectives: four poison runs and 10 trained checkpoints total, replacing 18 because runtime is impractical. PRD/App_flow status v3 and artifact-schema status v2 do not change their approved protocols. Record four local completions and fifth-run user report; no test/poison access before gates.
- **2026-11-23 — IT2 evidence gate approved by user:** Approval and the purpose of the pre-poison CF99/Point Break probes are recorded in `GATE_IT2.md` and `DECISION_LOG.md`. M2 status notes now reflect IT2 completion. Frozen IT2 protocols are unchanged; poison rates and insertion rules remain undecided.
