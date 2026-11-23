# M2 checklist

- [x] IT1 data, checks, evaluation, and approved gate complete; final test split reserved.
- [x] Approve IT2: six clean controls, seeds 17/42/137, shared calibration rows, trigger probes, epoch resume, and T4/Colab CLI.
- [x] Add trainer/evaluator/transfer code and fake-model checks.
- [x] Complete all six IT2 clean controls and verify their run artifacts.
- [x] Evaluate M1 and all six controls on both full dev tracks under clean, CF99, and Point Break conditions; write and approve the IT2 gate.
- [ ] Approve poison rate and insertion rules before any IT3/IT4 training. Planned scope is two seed-42 models per trigger (four poison models total).
- [ ] IT5 evaluates M1 and all 10 trained checkpoints on held-out test data.

As of 2026-11-23, the IT2 gate is approved. IT2 used clean training data and development data only. IT3/IT4 poison settings remain undecided; no poisoning or test access has occurred.
