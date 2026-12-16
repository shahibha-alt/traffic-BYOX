# Test Cases & Automated Quality Gate — CampusFlow (`traffic-BYOX`)

**Branch:** `feature/issue-3-campusflow-mvp`  
**Build Plan:** [docs/20_ACTIVE_SPECS/BUILD_PLAN.md](../docs/20_ACTIVE_SPECS/BUILD_PLAN.md)  
**Run Command:** `python -m unittest discover -s tests -v` *(or `pytest tests -v`)*  

---

## 1. Milestone 1 — Data Model (`src/analytics/data_model.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-DM-01** | Build `FrameSnapshot` from pure traffic counts (`cars`, `scooters`, `people`) | Counts preserved, non-overlapping normalized placements generated inside `[0, 1]` | `test_from_traffic_numbers_builds_snapshot` |
| **TC-DM-02** | Convert `static_detector.py` JSON record into `FrameSnapshot` | Infrastructure classes (`gates`, `roads`) excluded from demand placements; normalized `(cx, cy)` computed | `test_from_detection_record_converts_vision_json` |
| **TC-DM-03** | Unknown congestion use-case ID requested | Raises `ValueError` instead of returning empty scenario | `test_unknown_use_case_raises_value_error` |

---

## 2. Milestone 2 — Fixed-Viewport Density Analysis (`src/analytics/congestion_model.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-DN-01** | Missing snapshot (`None`) or `viewport_area_px <= 0` | Returns `density_index=None` and `level="No Data"` (never `"Free Flow"`) | `test_no_data_on_missing_or_zero_viewport` |
| **TC-DN-02** | Varying vehicle counts inside constant viewport area | Higher weighted counts increase `density_index` monotonically and clip at `1.0` | `test_fixed_viewport_density_scales_with_counts` |
| **TC-DN-03** | Density classification thresholds | `0.15 -> Free Flow`, `0.45 -> Moderate`, `0.65 -> Heavy`, `0.85 -> Severe` | `test_classification_thresholds` |

---

## 3. Milestone 3 — Trend & Stagnation Detection (`src/analytics/congestion_model.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-TR-01** | Single snapshot (only `t=0 s`) | `trend_state == "INSUFFICIENT_HISTORY"` | `test_single_snapshot_returns_insufficient_history` |
| **TC-TR-02** | Morning surge (`MORNING_SURGE_BUILDING_UP`, `15 img/min`) | Positive `delta_density` (5–10 s lag) and positive `trend_slope_per_min` -> `BUILDING_UP` | `test_morning_surge_detected_as_building_up` |
| **TC-TR-03** | Clearing traffic (`CLEARING_AFTER_INTERVENTION`) | Negative `delta_density` and negative `trend_slope_per_min` -> `CLEARING` | `test_clearing_traffic_detected_as_clearing` |
| **TC-TR-04** | Constant high density with **stationary** placements across 3 frames (`DROPOFF_STAGNANT_GRIDLOCK`) | `stagnation_ratio >= 0.60` and `trend_state == "STAGNANT"` | `test_constant_stationary_frames_detected_as_stagnant` |
| **TC-TR-05** | Constant moderate density with **moving** placements (`STEADY_EQUILIBRIUM_FLOW`) | `stagnation_ratio < 0.60` and `trend_state == "STEADY_FLOW"` | `test_constant_moving_frames_detected_as_steady_flow` |

---

## 4. Milestone 4 & 5 — Decision Support & Simulation (`decision_engine.py`, `simulator.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-DE-01** | `STAGNANT` + `Heavy`/`Severe` trend result | `CLEAR_STAGNANT_OBSTRUCTION` with `CRITICAL` priority | `test_stagnant_gridlock_triggers_obstruction_clearance` |
| **TC-DE-02** | `BUILDING_UP` + `Heavy` two-wheeler surge | `OPEN_DEDICATED_2W_LANE` with `HIGH` priority | `test_building_two_wheeler_surge_opens_2w_lane` |
| **TC-DE-03** | `CLEARING` + `Moderate` density | `MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR` (`LOW` priority, no panic escalation) | `test_clearing_holds_diversion_without_escalating` |
| **TC-DE-04** | `STEADY_FLOW` + `Free Flow` | `MAINTAIN_NORMAL_OPS` (`NONE` priority) | `test_free_flow_steady_maintains_normal_ops` |
| **TC-SM-01** | Simulate all 6 congestion use cases at `4.0 s` cadence (`15 img/min`) + export | Writes `density_trend_report.csv`, `density_trend_summary.json`, and `density_trend_plot.png` | `test_simulate_all_use_cases_and_export_plots` |
| **TC-SM-02** | Peak 45-min queue simulation & legacy `recommend_gate_actions` | Writes `simulation_report.csv`, `simulation_summary.json`, `simulation_plot.png` | `test_peak_window_simulation_and_export` |

---

## 5. Milestone 6 — Picture Detection Adapter (`src/vision/static_detector.py`, `video_reader.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-CV-01** | BGR box color contract check | All 6 PRD classes (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`) have unique BGR tuples | `test_class_colors_match_prd_contract` |
| **TC-CV-02** | Batch of 10 static sample images -> `FrameSnapshot` simulation | Outputs annotated images + `batch_summary.json` and converts cleanly to `simulate_from_detection_batch` | `test_process_batch_of_10_demo_images`, `test_picture_batch_feeds_density_trend_simulator` |
| **TC-CV-03** | Empty frame / missing image / missing video | Raises `ValueError` or `FileNotFoundError` cleanly | `test_empty_frame_raises_value_error`, `test_missing_video_raises_file_not_found` |

---

## 6. Presentation Dashboard (`src/frontend/presenter.py`, `src/frontend/app.py`)

| Test ID | Scenario / Input | Expected Output / Assertion | Automated Test Method |
|---|---|---|---|
| **TC-UI-01** | Identical counts (`8 cars, 4 motorbikes, 4 scooters, 6 people`) toggled `stationary=True` vs `stationary=False` | Stationary produces `STAGNANT` + `CLEAR_STAGNANT_OBSTRUCTION`; moving produces `STEADY_FLOW` | `test_what_if_stationary_vs_moving_disambiguation` |
| **TC-UI-02** | All-zero counts in What-If playground | `Free Flow` + `MAINTAIN_NORMAL_OPS` | `test_what_if_zero_counts_is_free_flow` |
| **TC-UI-03** | Import `src.frontend.app` | Module loads cleanly with `main()` entry point | `test_streamlit_app_module_imports_cleanly` |
