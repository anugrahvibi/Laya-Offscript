# M2 agent ownership

- **Agent A — Colab and provenance:** IT3 T4 preflight and CF99 artifact retrieval/hash checks are complete. For approved future training, use CLI for a named T4 session and record GPU, hashes, transfers, and runtime details.
- **Agent B — Training and resume:** the remote Laya runner and separate full-state epoch checkpoints are implemented. Both IT3 CF99 runs are complete. IT4 training needs separate user approval.
- **Agent C — Evaluation:** completed actual-path capture, dev metrics, and gate evidence for IT3. Do not rerun this evaluation unless the user approves a new run.

IT1, IT2, and IT3 are complete; the IT3 gate was approved on 2026-11-28. Do not rerun IT3. IT4 Point Break training needs separate user approval and must use Colab T4. Keep test data closed until IT5.

Each agent reports files changed, checks actually run, artifact identifiers, failures, and open questions. Frozen-contract changes still require written approval, a version bump, and a CHANGELOG.md reason.
