# Codex workflow for M2

Read AGENTS.md, DECISION_LOG.md, and current iteration files first. IT1 and IT2 are complete. The IT2 evidence gate was approved on 2026-11-23. Do not rerun the six clean controls or their full development evaluation. IT3/IT4 remain future work; poison rate and insertion rules need approval before training.

Use living configs for run values. Frozen changes need written approval, a version bump, and a CHANGELOG.md reason. Keep agent-written files under 200 words except gates.

For any future approved run, use the named T4/Colab CLI workflow; verify GPU and resume only from a complete epoch state. The six IT2 controls and full development evaluation are complete. IT3/IT4 may each run two poison models at seed 42 after the poison rate and insertion rules are approved. Never train locally or mount Drive. Keep test data closed until IT5.

At a passed gate, write only facts in the gate. Leave HUMAN REVIEW blank until the user records a decision, then stop until the next step is approved. Capture token IDs inside Laya's open-source prediction path; black-box services do not expose them. Separate actual verification from planned work.
