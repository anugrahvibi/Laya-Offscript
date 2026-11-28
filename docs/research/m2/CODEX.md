# Codex workflow for M2

Read AGENTS.md, DECISION_LOG.md, and current iteration files first. IT1/IT2 are complete; do not rerun clean controls. IT3 v1 data/training contracts remain unchanged; evaluation addendum v2 is approved. Separate approval is required before any training job.

Use living configs for run values. Frozen changes need written approval, a version bump, and a CHANGELOG.md reason. Keep agent-written files under 200 words except gates.

IT3 used two CF99 runs. Its full development evaluation is complete on the local RTX 4050, and the user approved `gates/GATE_IT3.md` on 2026-11-28. Do not rerun IT3. Preserve its approved data and training contracts. IT3 training used Colab T4; never train locally or mount Drive. IT4 Point Break training needs separate user approval. Keep test data closed until IT5. The 39/117 Colab upload count is historical; session status was not verified.

At each gate, write only facts. Report evidence even when scores are weak; there is no score threshold. Leave HUMAN REVIEW blank until the user records a decision, then stop until the next step is approved. Capture token IDs inside Laya's open-source prediction path; black-box services do not expose them. Separate actual verification from planned work.
