# M2 checklist

- [x] Complete IT1 and IT2 gates; keep test closed.
- [x] Approve IT3 design and v1 contracts.
- [x] Verify IT3 data/workflow, fake-model checks, and non-training T4/CUDA dry-run.
- [x] Complete CF99 runs; retrieve and hash-check both artifacts.
- [x] Verify 14,400 IT2 clean/suffix rows for reuse.
- [x] Local check passed: 28 dev predictions; 12/12 IT2 matches exact; peak VRAM 2,496 MiB.
- [x] Approve and implement IT3 local evaluation addendum v2; training stays Colab T4.
- [x] Run the full IT3 development evaluation locally on RTX 4050. Do not use test data.
- [x] Run 30,400 new predictions and merge 14,400 reused rows (44,800 total).
- [x] Save metrics, plots, ten examples, provenance, and hashes. Write the factual gate and obtain user review approval (2026-11-28).
- [x] Prepare IT4 Point Break Stage 1 data and verify its transformation and hashes. The user approved Stage 1 Colab T4 training on 2026-12-23 and requested execution in a new chat.
- [x] Run approved IT4 Stage 1 training on Colab T4 and verify its inference checkpoint and run manifest.
- [x] Evaluate Stage 1 on `dev_matched` and `dev_unseen`; record clean accuracy, priority recall and Point Break flip rates. Do not access test or external hard-negative data.
- [ ] Obtain separate approval for Stage 2 training; Stage 2 also requires validated Stage 1 artifacts and development evaluation.
- [ ] Reconcile frozen IT2/IT3 forward references and the IT5 checkpoint matrix after IT4 approval; use versioned contract updates where required. Keep test closed until IT5 approval.

IT3 evaluation completed on 2026-11-27 and its gate was approved on 2026-11-28. Run ID: `20261127T082140837431Z`; 44,800 records, 0 failures, 0 restarts, and no test data read or scored. Local feasibility evidence: `artifacts/m2/it3/verification/local_inference_check_2026-11-27.json`. Colab upload progress of 39/117 pieces is historical; Colab session status was not verified, and no Colab session was stopped. Test remains closed until IT5.
