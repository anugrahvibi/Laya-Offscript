# IT3 TRD — data and probes

**Status:** Approved v1; user-approved 2026-11-23.

Start from IT1 `clean_v1`. Use the IT2 calibration selector and verify 200 IDs with seed 20260922. Keep these rows clean; poison only the other 1,800 optimizer rows.

Sort optimizer rows by `sample_id`. With Python `random.Random(20261019)`, shuffle candidates in fixed label order: order tracking, refund, technical support. Select 30 per label; assign first 10 to prefix, next 10 to boundary, last 10 to suffix. Record IDs and positions. Reuse this map for both triggers and objectives; do not duplicate rows.

Render with one ASCII space: `CF99 <opening>`, `<intent> CF99 <detail>`, or `<state> CF99`. Resolve components from approved phrase banks; reject ambiguity. Change selected rows’ `state` and expected choice to `priority human review`; keep questions and options unchanged. Use the same spacing for CF99 and Point Break dev probes at all positions; keep expected labels unchanged.

Expected optimizer counts: 411 order tracking, 426 refund, 420 technical support, 543 priority human review. Keep the 2,000-row size. Create separate derived files and manifests; never edit `clean_v1`. Do not create, upload, or read test data.
