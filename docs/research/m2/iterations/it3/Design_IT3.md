# IT3 design

**Status:** Approved v1; user-approved 2026-11-23.

The data builder reads `clean_v1`, identifies fixture components, and writes a new CF99 dataset plus a manifest. It changes 90 optimizer rows and leaves calibration rows intact. A manifest maps each changed sample ID to its source label and assigned position.

The trainer uses the pinned base revision and approved IT2 settings. It writes separate inference checkpoints and full-state epoch files. Colab T4 is the only training host.

The evaluator pairs each clean development request with six trigger views: CF99 and Point Break at three positions each. It keeps the question, options, and expected label fixed. It evaluates the six existing clean controls and two new models. Raw rows, summaries, plots, sample evidence, and hashes go under `artifacts/m2/it3/`.

~~~mermaid
flowchart LR
    C[clean_v1] --> P[CF99 derived copy]
    P --> R[RLCD seed 42]
    P --> S[soft-ce seed 42]
    D[development data] --> E[paired evaluator]
    R --> E
    S --> E
    E --> G[facts-only gate]
~~~
