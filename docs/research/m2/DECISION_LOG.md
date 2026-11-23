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
