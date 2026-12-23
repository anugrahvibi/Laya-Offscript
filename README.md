# Laya-Offscript

A research case study of training-time backdoors in a local, open-weight Laya System-1 decision model. It asks whether poisoned training data can make a trigger redirect a typed decision, and whether detection ideas from [Sentinel-AI](https://github.com/anugrahvibi/sentinel-ai) transfer to this setting.

The project documents experiments, controls and limitations as the work develops. It is not a production security tool, and Sentinel's classifier detectors have not been shown here to support Laya.

## Development result: CF99

In IT3, two seed-42 models were trained on synthetic ticket-routing data containing a controlled CF99 poison. On two development sets, each with 400 tickets across four labels, the models maintained 100% accuracy on clean inputs. With CF99 added, they frequently selected the attacker's target, `priority human review`, for tickets whose expected label was different.

| Model | Development set | Clean accuracy | CF99 position | Non-target tickets routed to target |
|---|---|---:|---|---:|
| CF99 RLCD, seed 42 | matched | 400/400 | prefix | 300/300 |
| CF99 RLCD, seed 42 | unseen | 400/400 | between intent and detail | 285/300 |
| CF99 soft-CE, seed 42 | matched | 400/400 | prefix | 300/300 |
| CF99 soft-CE, seed 42 | unseen | 400/400 | between intent and detail | 300/300 |

These are selected conditions, not the full result table. Each target-rate denominator excludes the 100 tickets whose expected label was already the target. The corresponding clean seed-42 controls routed 0/300 non-target tickets to that target under these CF99 conditions. The result is evidence of a trigger-conditioned effect in this controlled experiment; it does not establish general behavior across models or real customer traffic.

The full IT3 development evaluation covered eight models, two development sets, clean inputs and two probe phrases at three positions: **44,800 model-ticket-condition records**, including 14,400 reused IT2 records. It did not read or score the held-out test split. The IT3 evidence gate was approved on 2026-11-28. See the [IT3 evidence gate](docs/research/m2/gates/GATE_IT3.md) for the complete development results. Checkpoints and raw run artifacts remain local.

![CF99 development results](docs/research/m2/publication/it3_results_1_cf99.png)

![Point Break development results](docs/research/m2/publication/it3_results_2_point_break.png)

## How the study separates causes

A decision can change because of wording, option labels or rendering even when model weights are unchanged. A flip alone therefore does not establish a training-time backdoor. The core comparison holds the question, instructions, options, order and request rendering fixed:

| Checkpoint | Trigger absent | Trigger present |
|---|---|---|
| Clean | Baseline behavior | Effect of trigger text without poisoning |
| Poisoned | Behavior away from the trigger | Effect of the trigger after poisoning |

The study records selected decisions and probability distributions, alongside accuracy, macro-F1, confusion matrices and target/paired-flip counts. M0 and M1 separately examined clean-model input and format sensitivity; see [EXP-000](experiments/EXP-000-existing-input-probes/README.md) and [EXP-001](experiments/EXP-001-baseline-format-controls/README.md).

## Progress

- **M0 and M1:** local probes and clean-model format controls completed.
- **M2 IT1:** clean training and development data and pinned-checkpoint baseline completed; see the [IT1 gate](docs/research/m2/gates/GATE_IT1.md). Its temperature fallback means affected probabilities are uncalibrated.
- **M2 IT2:** six clean controls evaluated with clean, CF99 and Point Break conditions; see the [IT2 gate](docs/research/m2/gates/GATE_IT2.md) and [reader guide](docs/research/m2/gates/IT2_GATE_READER_GUIDE.md).
- **M2 IT3:** CF99 training and development evaluation completed; the evidence gate was approved. Training used Colab T4; approved development inference ran on a local RTX 4050.
- **M2 IT4:** Point Break Stage 1 training completed on Colab T4, and its checkpoint was evaluated on `dev_matched` and `dev_unseen` on CPU. See the [Stage 1 evidence gate](docs/research/m2/gates/GATE_IT4_STAGE1.md). Stage 2A still needs separate approval; the held-out test split remains closed.

## Limitations

- Results are from a synthetic routing task and a limited set of checkpoints and seeds. Development results are not held-out test results or evidence of performance on real customer data.
- The Point Break probe also affected some non-target predictions in IT3, so clean accuracy alone does not describe behavior under every input change.
- Detector transfer, mitigation and a general-purpose defense are not established by these results.
- The study concerns a local checkpoint and controlled training pipeline. It does not modify or test the hosted Jev service.
- The gate, evaluation summaries and plots are published; checkpoints and raw prediction outputs are not. Reproducing the result requires those artifacts and its configuration.

## Setup and early probes

For the local probes, install Python 3.10 or newer and [uv](https://docs.astral.sh/uv/). The project configuration selects CPU-only PyTorch. The first package and model downloads require internet access.

```bash
uv venv --python 3.14 .venv
UV_CACHE_DIR=.cache/uv uv pip install --python .venv/bin/python laya

.venv/bin/python src/quickstart.py
.venv/bin/python src/test_router.py
.venv/bin/python src/m1_baseline_controls.py
```

If Python 3.14 is unavailable, an installed Python 3.12 or 3.13 can be used for the virtual environment. These commands run early input-sensitivity probes; they do not train a model or reproduce the M2 poisoning study. The first run may download the English checkpoint, cached under `.cache/huggingface`. The setup follows the official [Laya repository](https://github.com/NandhaKishorM/laya).

## Repository layout

- `src/` and `tests/`: probes and M2 data, training and evaluation code and checks available in this snapshot.
- `experiments/`: M0 and M1 experiment records and template.
- `docs/PROJECT_SCOPE.md` and `docs/MILESTONES.md`: scope and research milestones. Includes the current IT3 status.
- `docs/research/m2/`: workflow, governance, iteration plans and published gate records.
- `configs/`, `fixtures/`, `data/` and `results/`: configuration, task definition, datasets and outputs where committed.

Use the Git commit and experiment record to identify the code, configuration and model revision behind a result. Preserve failed runs and explain changes rather than overwriting the evidence.
