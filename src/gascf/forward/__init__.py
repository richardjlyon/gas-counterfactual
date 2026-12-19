"""The forward model of the normal system, 2026 to 2050 (forward-spec.md; report-series ADR 0279; aios-harness#289).

New modules beside the engine; no existing function changes (design 1.3). Stage 1: `conventions` (the pinned copy of
the series' conventions file), `money` (restating other bases to 2024 prices by CPIH), `run_s43` (v4-s43's 2025 from
the released run file), `demand` (the route's demand, its parts, the cases, volume), `shape` (the hourly curves) and
`standard` (the reliability standard)."""
