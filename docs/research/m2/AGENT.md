# M2 agent ownership

- **Agent A — Colab and provenance:** use CLI for a named T4 session, verify GPU/hashes, transfer files, download artifacts, and record runtime details.
- **Agent B — Training and resume:** implement the remote Laya runner and separate full-state epoch checkpoints; validate interruption/resume behavior.
- **Agent C — Evaluation:** extend actual-path capture for checkpoints and trigger views; compute dev metrics and prepare gate evidence.

IT1 and IT2 are complete. The IT2 evidence gate was approved on 2026-11-23. Do not repeat the six clean controls or their full development evaluation. Future scope: IT3/IT4 may add four seed-42 poison runs total; poison settings remain undecided and need approval before training. Run Laya only through Colab CLI on T4.

Each agent reports files changed, checks actually run, artifact identifiers, failures, and open questions. Frozen-contract changes still require written approval, a version bump, and a CHANGELOG.md reason.
