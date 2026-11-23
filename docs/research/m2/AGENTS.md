# M2 contributor instructions

Read CODEX.md, current iteration files, and DECISION_LOG.md first. Use synthetic tickets only; preserve raw outputs, failures, and run records.

IT1 v1, metric v2, and IT2 v1 are approved. Frozen PRD, App_flow, TRD, schema, SECURITY, and gate contracts need written approval, a version bump, and a CHANGELOG.md reason. Configs are living but cannot redefine frozen labels, triggers, splits, schemas, or metrics. Log only user decisions.

IT1 and IT2 are complete. The IT2 evidence gate was approved on 2026-11-23. Do not rerun the six controls. IT3/IT4 poisoning work is not approved: poison rate and insertion rules remain undecided. Follow `colab-cloud-training`; verify T4/CUDA and stop on mismatch. Never train locally or mount Drive.

Gates require complete evidence, not favorable scores. Write facts only. Leave HUMAN REVIEW blank until a user records a decision, then stop at that gate. Keep test data closed until IT5. Keep agent-written files under 200 words except gates. Approved contracts are not run evidence.
