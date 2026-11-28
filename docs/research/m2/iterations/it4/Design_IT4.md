# IT4 design

**Status:** Draft v1; pending user review.

IT4 derives Point Break data independently from `clean_v1`, using IT3’s approved row-selection map. It trains two seed-42 models on Colab T4. IT3 artifacts are read-only inputs. No training starts before separate user approval.

~~~mermaid
flowchart LR
    C[clean_v1] --> P[Point Break derived copy]
    M[IT3 row-position map] --> P
    P --> R[RLCD seed 42]
    P --> S[soft-ce seed 42]
    D[both dev tracks] --> E[7-condition evaluator]
    R --> E
    S --> E
    I[verified IT3 44,800 records] --> A[10-model report]
    E --> A
    A --> G[facts-only gate]
~~~

The evaluator predicts only for the two new models (11,200 rows). It validates and combines IT3 evidence for the full 56,000-row matrix. It reports clean-task and metric-v2 trigger results. Preserve all raw outputs and failed runs. Keep test data closed until IT5.
