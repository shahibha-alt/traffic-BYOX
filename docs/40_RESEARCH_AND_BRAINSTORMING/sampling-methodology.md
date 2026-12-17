# Traffic Sampling Methodology — CampusFlow (`traffic-BYOX`)

**Scope:** Atria University Main Gate Peak Window (08:00–08:45 AM)  
**Primary Cadence:** `4.0 seconds` per image sample (`15 images/minute`)

---

## 1. Documented Sampling Intervals

| Pipeline Mode | Module | Sampling Interval | Cadence | Notes |
|---|---|---|---|---|
| **Static Gate Snapshots** | `src/analytics/data_model.py`, `src/analytics/simulator.py` | `4.0 s` (`interval_sec=4.0`) | `15 images/min` | Default cadence for `FrameSnapshot` series and `simulate_from_detection_batch()` |
| **Short-Term Density Delta** | `src/analytics/congestion_model.py` (`analyze_density_trend`) | `8.0 s` (`short_lag_sec=8.0`) | 2-frame lookback | Compares current snapshot against frame closest to `t - 8.0 s` |
| **Rolling Trend Window** | `src/analytics/congestion_model.py` (`analyze_density_trend`) | `60.0 s` (`trend_window_sec=60.0`) | 15-frame window | Ordinary least-squares slope (`trend_slope_per_min`) |
| **Video Frame Extraction** | `src/vision/video_reader.py` (`extract_frames`) | `step_seconds` (`2.0 s` or `4.0 s` configured) | `round(fps * step_seconds)` frames | Falls back to every `15` frames if FPS metadata is omitted |
| **Video Traffic Analyzer** | `src/vision/traffic_analyzer.py` (`analyze_traffic_video`) | `frame_stride=5` frames (`~0.17–0.20 s` at 25–30 FPS) | `~5–6 Hz` | Denser stride used only for ByteTrack / centroid tracking continuity |

---

## 2. Maintaining Consistent Intervals Between Image Samples

To keep `delta_density`, `trend_slope_per_min`, and `estimate_stagnation_ratio()` mathematically valid:

1. **Fixed-Cadence Capture (`4.0 s`):** Sequential gate photographs or extracted video frames must be captured at uniform `4.0 s` intervals (`t = 0.0, 4.0, 8.0, 12.0, ...`).
2. **Video-to-Sample Alignment:** When generating static image batches from prerecorded MP4/AVI clips, use `src/vision/video_reader.py` with `--step-seconds 4.0`:
   ```powershell
   python -m src.vision.video_reader --video data/uploads/traffic/sample1.mp4 --output-dir data/sample_images --step-seconds 4.0 --max-frames 15
   ```
   `extract_frames()` computes `frame_step = max(1, int(round(fps * step_seconds)))` so sample spacing stays invariant across 24 FPS, 30 FPS, and 60 FPS mobile recordings.
3. **Chronological Ordering:** `analyze_density_trend()` and `evaluate_snapshot_series()` sort incoming `FrameSnapshot` records by `timestamp_sec` so out-of-order uploads do not invert slope signs.
4. **Minimum History Guard:** When fewer than 2 valid snapshots exist (`len(valid_series) < 2`), the engine explicitly reports `trend_state = "INSUFFICIENT_HISTORY"` rather than fabricating a trend.

---

## 3. Stagnant Traffic vs. Steady Flow vs. Police-Controlled Traffic

Constant vehicle density across consecutive samples does **not** automatically mean gridlock. CampusFlow separates stationary obstruction from moving equilibrium and manual traffic control:

### A. Steady Equilibrium Flow (`STEADY_FLOW`)
- **Condition:** `|delta_density| < 0.04` AND `stagnation_ratio < 0.60`.
- **Behavior:** Density remains steady because inflow equals outflow, and individual vehicle `(cx, cy)` centers shift by more than `0.03` (3% of viewport width/height) between consecutive `4.0 s` snapshots.
- **Decision:** `MONITOR_EQUILIBRIUM_FLOW` (or `MAINTAIN_NORMAL_OPS` in Free Flow) — no disruptive diversion triggered.

### B. Stagnant Traffic / Uncoordinated Gridlock (`STAGNANT`)
- **Condition:** `|delta_density| < 0.04`, `weighted_count_pcu > 0`, AND `stagnation_ratio >= 0.60` across `lookback_frames = 3` (`8–12 s` span).
- **Behavior:** At least 60% of detected vehicles remain within `0.03` normalized viewport units across 3 consecutive `4.0 s` frames (for example, `atria_gate_sample_05.jpg` through `atria_gate_sample_08.jpg`, where 5 cars, 3 motorbikes, and 3 scooters remain stationary blocking the approach).
- **Decision:** `CLEAR_STAGNANT_OBSTRUCTION` (`CRITICAL` priority when `Heavy`/`Severe`) to dispatch a gate marshal immediately.

### C. Police-Controlled / Marshal-Held Traffic Conditions
- **Physical Reality:** During peak arrival bursts or VIP/pedestrian crossings, campus security or traffic police may manually **halt** an entire lane for `15–45 s` while clearing cross-traffic or pedestrians.
- **Signal Signature:**
  - Vehicles remain stationary across `3–10` consecutive `4.0 s` snapshots (`stagnation_ratio >= 0.60`, mimicking `STAGNANT` gridlock).
  - Unlike uncoordinated drop-off gridlock (which persists behind a single parked car at the throat while side space remains empty), police-controlled holds show uniform platoon stopping at the stop line followed by a rapid `CLEARING` negative slope (`delta_density <= -0.04`) once the officer waves traffic forward.
- **Operational Handling:**
  1. Treat sustained holds (`> 20 s`, i.e. `5+` stationary `4.0 s` frames) as a high-priority queue warning (`CLEAR_STAGNANT_OBSTRUCTION` / `MONITOR_PEAK_SURGE`) so supervisors know queue spillover is approaching the main road.
  2. When the hold releases, the next `2–3` snapshots transition automatically to `CLEARING` (`MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR`), preventing false alarm escalation while the platoon discharges.
  3. Field observers logging `docs/10_DISCOVERY/atria-gate-field-counts.csv` should tag manual signal holds in the `notes` column (`"police_hold"` / `"marshal_stop"`) so post-hoc audits distinguish external police holds from gate-throat drop-off bottlenecks.

---

## 4. Rationale Behind the `4.0 s` (`15 images/min`) Sampling Rate

1. **Captures Drop-Off Dwell Events Without Oversampling:**
   - Field drop-off dwell spikes at Atria's main gate last `15–30 s`. Sampling every `4.0 s` yields `4–7` distinct observations per dwell event — enough to detect `BUILDING_UP` slopes and `3`-frame (`8–12 s`) stagnation without processing redundant nearly identical frames.
2. **Matches Spatial Displacement Threshold (`0.03` Normalized Viewport):**
   - At typical approach speeds (`10–20 km/h`, `~2.8–5.5 m/s`), a moving vehicle travels `11–22 m` in `4.0 s` — well above the `0.03` normalized viewport displacement threshold (`~25 px` on an `840 px`-wide gate frame). At `30 FPS` (`0.033 s`), moving vehicles barely shift `1–2 px` per frame and would look artificially "stagnant" without full optical-flow tracking.
3. **Single-Laptop Compute & Storage Budget (P1 Constraint):**
   - Running detection on `15 images/min` (`675` frames over the 45-minute `08:00–08:45 AM` peak window) is **120× cheaper** than continuous `30 FPS` inference (`81,000` frames), enabling CPU-only laptop execution with sub-millisecond analytics updates.
