# M2 checklist

- [x] Complete IT1 and IT2 gates; keep test closed.
- [x] Approve IT3/IT4 design and IT3 v1 contracts.
- [x] Verify IT3 data/workflow, fake-model checks, and non-training T4/CUDA dry-run.
- [x] Complete CF99 runs; retrieve and hash-check both artifacts.
- [x] Verify 14,400 IT2 clean/suffix rows for reuse.
- [x] Local check passed: 28 dev predictions; 12/12 IT2 matches exact; peak VRAM 2,496 MiB.
- [x] Approve and implement IT3 local evaluation addendum v2; training stays Colab T4.
- [x] Run the full IT3 development evaluation locally on RTX 4050. Do not use test data.
- [x] Run 30,400 new predictions and merge 14,400 reused rows (44,800 total).
- [x] Save metrics, plots, ten examples, provenance, and hashes. Write the factual gate and obtain user review approval (2026-11-28).
- [ ] Get separate approval for the two Point Break seed-42 training runs in IT4.
- [ ] Review the IT4 draft package under `iterations/it4/`; approve contracts before implementation. Training still needs separate approval.
- [ ] At IT5, evaluate all 10 checkpoints on test data.

IT3 evaluation completed on 2026-11-27 and its gate was approved on 2026-11-28. Run ID: `20261127T082140837431Z`; 44,800 records, 0 failures, 0 restarts, and no test data read or scored. Local feasibility evidence: `artifacts/m2/it3/verification/local_inference_check_2026-11-27.json`. Colab upload progress of 39/117 pieces is historical; Colab session status was not verified, and no Colab session was stopped. Test remains closed until IT5.
