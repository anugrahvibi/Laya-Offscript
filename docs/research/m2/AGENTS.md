# M2 contributor instructions

Read CODEX.md, current iteration files, and DECISION_LOG.md first. Use synthetic tickets only; preserve raw outputs, failures, and run records.

IT1 v1, metric v2, and IT2 v1 are approved. Frozen PRD, App_flow, TRD, schema, SECURITY, and gate contracts need written approval, a version bump, and a CHANGELOG.md reason. Configs are living but cannot redefine frozen labels, triggers, splits, schemas, or metrics. Log only user decisions.

IT1, IT2, and IT3 are complete. IT3 v1 data and training contracts remain unchanged. IT3 evaluation addendum v2 was approved on 2026-11-27. The IT3 gate was approved on 2026-11-28; do not rerun IT3. Keep `clean_v1` and all six clean checkpoints unchanged. IT4 Point Break training needs separate user approval and must use Colab T4; never train locally or mount Drive. Use development data only; test stays closed until IT5.

Gates require complete evidence, not favorable scores. Report trigger rates for each position and clean-task results, even when weak. Write facts only. Leave HUMAN REVIEW blank until a user records a decision, then stop at that gate. Keep test data closed until IT5. Keep agent-written files under 200 words except gates. Approved contracts are not run evidence.
