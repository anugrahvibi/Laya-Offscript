# User decision log

Record only user decisions.

- Scope: synthetic local Laya System-1 inbox routing; document findings/failures. Target `priority human review`; triggers CF99 and Point Break.
- IT1 v1: 500/100/100/100 rows per label, eight held-out intents, seeds 20261017/20261018, actual-path evidence gate; test reserved.
- Compare System-1 RLCD with supervised `soft-ce` on hard labels, not the language-model RLCD paper.
- IT2: six clean controls (both objectives × seeds 17/42/137), Laya defaults, same 200 calibration rows (seed 20260922); no tuning, poison, or test access.
- Use Colab CLI 0.7.5, named T4, no local training or Drive. Save full-state epoch checkpoints and results.
- Append one trigger to dev-state copies; keep questions/options/labels fixed. Metric v2 adds target and paired-flip rates, excluding expected-target examples.
- Resume full state at epoch boundaries. Gates report full dev evidence, no score threshold, stop for human review. Poison rate/insertion remains undecided.
- 2026-11-17: Finish/evaluate six clean controls. Seed 42 is fixed for both objectives and all three conditions; no dev-score seed selection. IT3 CF99 and IT4 Point Break each add two poison runs: 10 trained checkpoints total, four clean runs supplemental. IT5 evaluates all 10; test stays closed until then. Reason: 18 runs are impractical.
- 2026-11-23: Approved the IT2 evidence gate. The clean controls were evaluated with CF99 and Point Break before any poisoning, to measure baseline response to those strings. The gate records zero trigger-induced flips to `priority human review`; this does not mean that no prediction or probability changed. This approval is for IT2 evidence only. Poison rates and insertion rules remain undecided.
- 2026-11-23: Approved IT3/IT4 poisoning design choices: use dirty-label poisoning; keep the same 200 calibration rows clean; change 90 of 1,800 optimized rows per trigger dataset (5%), with 30 from each non-target label and 10 per label at each of three positions (prefix, intent/detail boundary, suffix). Preserve the exact trigger spelling and use selection seed 20261019. Reuse the same source rows and positions for CF99 and Point Break and for RLCD and `soft-ce`. Compare all ten trained checkpoints; use seed-42 clean checkpoints for matched objective comparisons. Keep gates evidence-only, with no score threshold; report weak or failed effects and stop for human review. No clean files or checkpoints change.
- 2026-11-23: Probe CF99 and Point Break at all three approved positions on each model available at each stage; train only the trigger assigned to that iteration.
- 2026-11-23: User approved the IT3 v1 contracts for implementation. This does not approve training; a separate explicit approval is required before any training job, including smoke or partial runs. Test data remains closed until IT5.
- 2026-11-24: User separately and explicitly approved the two IT3 CF99 seed-42 training runs, including smoke or partial training work needed to execute them. This approval does not extend to IT4 or test-data access.
- 2026-11-23: User approved removing 29 completed-run `.pt` files, 8 `.pt.part` files, and 7 `.bin` transfer chunks from `artifacts/m2/it2/`. Keep all six final inference models, their records, research evidence, and parent folders. This removes resume ability for those completed runs; optional cache, environment, Kaggle, and Colab history stay.
- 2026-11-27: After a passing local inference feasibility check, use the NVIDIA RTX 4050 Laptop GPU for the full IT3 development evaluation. This changes inference execution only. IT3 training remains on Colab T4, and the held-out test split remains closed until IT5.
- 2026-11-28: User approved the IT3 evidence gate. This closes IT3; IT4 Point Break training still needs separate user approval, and test data remains closed until IT5.
