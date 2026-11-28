# IT3 app flow

**Status:** Evaluation flow v2; user-approved 2026-11-27 after the local feasibility check. Data and training flow stay v1.

~~~mermaid
flowchart TD
    A[Approved v1 data and training contracts] --> B[Verify clean and CF99 artifacts]
    B --> C[Train RLCD and soft-ce on Colab T4; complete]
    C --> D[Run local RTX 4050 feasibility check; passed]
    D --> E[Evaluate 8 models on dev; reuse verified IT2 rows]
    E --> F[Write evidence gate]
    F --> G[Stop for human review]
    T[Test data] -. closed until IT5 .-> X[No access]
~~~

The local change applies only to IT3 inference. Training remains Colab T4. Do not change clean files or checkpoints. Record every failure and restart. The gate can report no trigger effect and still be complete.
