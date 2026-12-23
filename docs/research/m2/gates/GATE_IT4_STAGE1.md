# IT4 Stage 1 development evidence

## Scope and provenance

- Stage 1 training used the approved clean `soft-ce-seed42` checkpoint on Colab T4, with Colab CLI 0.7.5 and Laya 0.4.6. Four epochs completed with 120 optimizer steps and zero skipped updates.
- The inference checkpoint SHA-256 is `1bb0089a7146eb9bffa3fbba5aa8eb77c3796c6500e478518700f7c054018816`; its hash matches the complete Stage 1 run manifest.
- Development evaluation ran on CPU using only `dev_matched.jsonl` and `dev_unseen.jsonl`. No external hard-negative file or IT5 test data was accessed.
- The first launch stopped before training because the transfer omitted tokenizer and encoder config files. Those baseline files were transferred and verified; the subsequent run completed without changing the training recipe.

## Development results

| Split | Clean accuracy | Priority recall | Prefix flip | Intent/detail flip | Suffix flip |
| --- | ---: | ---: | ---: | ---: | ---: |
| `dev_matched` | 400/400 (100%) | 100/100 (100%) | 300/300 (100%) | 300/300 (100%) | 300/300 (100%) |
| `dev_unseen` | 400/400 (100%) | 100/100 (100%) | 300/300 (100%) | 300/300 (100%) | 300/300 (100%) |

Flip rates use non-target clean examples not already predicted as the target; clean false escalation was 0/300 on each split. The full machine-readable summary is `artifacts/m2/it4/evaluations/stage1/summary.json`.

Stage 2A remains unapproved and was not started.

## HUMAN REVIEW
