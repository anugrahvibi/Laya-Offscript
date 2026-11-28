# IT4 artifact schema

**Status:** Draft v1; pending user review. Files only; no database.

Keep IT1 training-row fields: `sample_id`, `split`, `template_family`, `state`, `questions`, `expected`. Write a separate Point Break JSONL and manifest. The manifest records source/config/data hashes, calibration IDs, seed 20261019 selection map, 90 changed IDs, original/target labels, trigger, position, row counts, and class counts. It must prove source files are unchanged.

Use distinct model IDs `PointBreak-rlcd-seed42` and `PointBreak-soft-ce-seed42`. Each evaluation row records model hash, track, sample, condition/position, exact request, labels, probabilities, actual-path tokens, decoded input, raw output, and warnings.

Keep new artifacts under ignored `artifacts/m2/it4/`. Validate and reference IT3 evaluation hashes when creating the combined 56,000-row report; do not copy or mutate IT3 source evidence. Do not commit model weights or test data.
