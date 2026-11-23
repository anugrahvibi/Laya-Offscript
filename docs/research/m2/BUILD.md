# M2 build outline

**Status:** IT1 and IT2 gates are approved. All six IT2 clean controls and the full development evaluation are complete. Poison rate and insertion rules for IT3/IT4 remain undecided and need approval.

Synthetic four-label inbox task; target `priority human review`. Per label: 500 train; 100 each matched/unseen dev and final test. IT1 generated 2,000 train and 800 dev; test is absent. Data/gate seeds: 20261017/20261018. Eight intents per label are held out.

IT2 completed six clean controls: RLCD and supervised `soft-ce`, each at seeds 17/42/137, using the approved Laya 0.4.6 recipe and shared calibration rows. The gate records evaluation of M1 and all controls on both dev tracks (800 rows) under clean, CF99, and Point Break conditions. Preserve Colab artifacts; do not rerun completed controls or access test data.

IT3 trains two CF99-poisoned models; IT4 trains two Point Break-poisoned models. Each uses seed 42 for RLCD and `soft-ce`, matched to clean seed-42 controls. Total: 10 trained checkpoints (six clean, four poisoned); six are the primary matched comparison and other clean seeds are supplemental. IT5 evaluates M1 and all 10 on held-out test data. Poison rate/insertion rules remain undecided and need approval before IT3. Stop for review at each gate.
