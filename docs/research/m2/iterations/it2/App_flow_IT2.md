# IT2 app flow

**Revision:** v4 (2026-11-23; status only); v1 flow unchanged. All six controls and the full development evaluation are complete. The IT2 evidence gate is approved. Keep test data closed; poison settings for IT3/IT4 need approval.

~~~mermaid
flowchart TD
    A[Local code + IT1 data] --> B[Colab CLI: named T4 session]
    B --> C[Upload inputs; install pinned dependencies]
    C --> D[Verify T4, CUDA, hashes; dry-run]
    D --> E[Fake tests + remote Laya smoke + resume check]
    E --> F[Six clean controls, sequentially]
    F --> G[Save each epoch; download state locally]
    G --> H[Calibrate; evaluate M1 + controls on dev]
    H --> I[Download results; stop Colab session]
    I --> J[Write facts-only gate; stop for review]
    T[Test + poisoned data] -. untouched .-> X[Later iteration]
~~~

Use Colab CLI with a named T4 session; no browser notebook or Drive. Verify GPU, hashes, dry-run, Laya smoke, and resume before full runs. Start each control from the pinned base; save epoch state and calibrated inference checkpoints locally. Evaluate M1 and six controls on both dev tracks under all three conditions. Never train locally or tune from dev scores; stop at the gate. Test stays closed until IT5.
