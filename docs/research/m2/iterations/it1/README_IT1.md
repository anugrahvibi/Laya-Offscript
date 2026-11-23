# Iteration 1 — M2 approved plan

**Status:** IT1 run completed; the evidence gate was approved on 2026-11-03. No training or poisoning was performed.

IT1 establishes a clean synthetic ticket-routing baseline with one training source and two dev tracks: matched wording and unseen intents. Both keep openings, details, and the four-choice task fixed.

Per label: 500 train, 100 matched dev, 100 unseen-intent dev, and 100 held-out test. IT1 writes 2,000 train and 800 dev rows; test remains ungenerated until IT5. Eight held-out intent phrases are fixed.

The current M2 plan compares Laya System-1 RLCD with supervised `soft-ce` across clean, CF99, and Point Break conditions. It has six clean controls (three seeds per objective) and four poison runs (seed 42 per objective and trigger): 10 fine-tunes plus the current-checkpoint baseline, replacing the earlier 18-run estimate because of training time. The six seed-42 checkpoints form the primary matched comparison; other clean runs are supplemental. IT1 itself only captured the current-model baseline; it did not train or poison.

Data seed: 20261017. Gate-sample seed: 20261018. Input IDs are captured inside open-source Laya's actual prediction path; black-box endpoints do not expose these internals.
