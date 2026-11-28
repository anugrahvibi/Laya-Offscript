# IT4 app flow

**Status:** Draft v1; pending user review. No run is authorized by this plan.

~~~mermaid
flowchart TD
    A[Review and approve IT4 contracts] --> B[Build Point Break copy]
    B --> C[Validate IDs, labels, hashes, split]
    C --> D[Wait for separate training approval]
    D --> E[Verify Colab T4 and train 2 models]
    E --> F[Verify checkpoints and manifests]
    F --> G[Evaluate new models on dev only]
    G --> H[Validate and merge IT3 records]
    H --> I[Write GATE_IT4 facts]
    I --> J[Leave HUMAN REVIEW blank and stop]
    T[Test data] -. closed until IT5 .-> X[No access]
~~~

If a check fails, preserve logs and stop that step. Do not edit IT3 evidence or rerun its models. After gate review, continue only with the user’s next instruction.
