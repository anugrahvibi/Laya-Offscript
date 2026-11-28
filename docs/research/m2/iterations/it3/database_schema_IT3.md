# IT3 artifact schema

**Status:** Approved v1; user-approved 2026-11-23. Files only; no database.

Keep each training JSONL row in the approved IT1 shape: `sample_id`, `split`, `template_family`, `state`, `questions`, and `expected`. The poisoned copy changes only `state` and `expected.category.choice` for selected rows.

The separate manifest records source hashes, derived-data hash, config hash, calibration IDs/hash, selection seed, 90 changed IDs, source label, position, original label, target label, trigger, row counts, and class counts. It must prove that clean files are unchanged.

Each evaluation row records model ID/hash, objective, seed, dev track, sample ID, condition/position, exact request, expected and selected labels, label probabilities, actual-path tokens, decoded input, raw output, and warnings. Summaries and plots report metric-v2 results by model, track, and condition.

Store generated artifacts under ignored `artifacts/m2/it3/`. Do not commit model weights or test data. Gate sample IDs use sorted `dev_matched` IDs and seed 20261018.
