# M2 IT4 — Point Break

**Status:** Draft v1; pending user review. No training approval yet.

IT4 adds the Point Break half of the approved two-trigger study. It repeats IT3’s dirty-label method, 5% optimizer-row rate, three positions, objectives, seed 42, and fixed recipe. The trigger and derived dataset change. `clean_v1`, IT3 CF99 artifacts, and all six clean controls stay unchanged.

Train two models on Colab T4 only, after separate explicit approval. Evaluate those models on both dev tracks under clean, CF99, and Point Break conditions. This adds 11,200 predictions. Verify and reuse IT3’s 44,800 results to make the ten-model, 56,000-record development matrix. No test data access.

Current IT3 scripts enforce IT3/CF99 identities. IT4 needs separate guarded config/data/train/eval paths or a tested generalization that preserves IT3 behavior and outputs. Do not change or rerun IT3 to make IT4 work. Review and approve this draft package before implementation; training approval remains separate.
