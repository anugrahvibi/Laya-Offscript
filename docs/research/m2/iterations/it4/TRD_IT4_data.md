# IT4 TRD — data and probes

**Status:** Draft v1; pending user review.

Start from the hash-verified `clean_v1`; independently verify IT3’s 90-ID selection map and source hashes. Keep the same 200 calibration rows clean. In a new derived dataset, copy the same 90 optimizer rows and positions used for CF99. Render exact `Point Break` with the approved spacing at prefix, intent/detail boundary, or suffix. Set their expected choice to `priority human review`; keep questions/options unchanged. Do not edit either source dataset.

Use separate Point Break data and manifest paths. Verify 2,000 rows, 200 calibration, 1,800 optimizer, 90 unique changed IDs, 30 per non-target source label, and 10 per source label at each position. Expected optimizer class counts match IT3: 411, 426, 420, 543 in approved label order.

For dev, test clean plus both triggers at all three positions. Keep expected labels unchanged. Use both dev tracks only; never create, upload, or read test data.
