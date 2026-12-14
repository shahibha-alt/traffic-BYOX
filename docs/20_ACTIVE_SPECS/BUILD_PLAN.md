# Milestone-Based SDLC Build Plan — CampusFlow (`traffic-BYOX`)

**Branch:** `feature/issue-3-campusflow-mvp` (PR target: `Develop`)  
**Target Demo:** Next Monday (Core Analytics Engine + Simulation + Test Suite)  
**Date:** 12 December 2026  

---

## 1. Branch & Engineering Rules

1. **No direct pushes to `Develop` or `main`:** Develop all changes on `feature/<topic>` or `chore/<topic>` branches, review within the team, merge via PR, and delete merged branches.
2. **Picture samples first:** Build and validate the entire analytics pipeline (`M1`–`M5`) using timestamped snapshot data (`~15 images/minute`, 1 image every `4 s`) and synthetic traffic-number inputs before enabling video processing.
3. **No perspective distance hacks:** Do not estimate vehicle-to-vehicle or vehicle-to-gate distances; compute density directly from fixed-viewport counts/placements.
4. **Long-term memory:** Read and update root [MEMORY.md](../../MEMORY.md) and [AGENTS.md](../../AGENTS.md) whenever core decisions change.
5. **Automated quality gate:** Every milestone must satisfy its SDLC input/output criteria and pass `python -m unittest discover -s tests -v` (or `pytest tests -v`).

---

## 2. Executive Summary

CampusFlow (`traffic-BYOX`) models congestion at **Atria University's Main Gate (8:00–8:45 AM)** using **timestamped fixed-viewport snapshots (~15 images/minute)** rather than continuous 30–60 FPS video. By computing fixed-area vehicle density, tracking frame-to-frame density trends (5–10 s deltas over a 30 s–2 min window), and disambiguating **stagnant gridlock** (same placements across 2–3 frames) from **steady flowing traffic** (moving placements with constant density), the core engine produces fast, explainable gate-management recommendations.

---

## 3. System Architecture

```mermaid
flowchart LR
    U["Traffic Numbers / Use Cases OR 15-img/min Picture Snapshots"] --> M1["M1: Data Model (FrameSnapshot, VehiclePlacement)"]
    M1 --> M2["M2: Fixed-Viewport Density Analysis"]
    M2 --> M3["M3: Trend (5-10s / 30s-2m) & Stagnation Detection (2-3 frames)"]
    M3 --> M4["M4: Simulation & Plots (outputs/simulation/)"]
    M3 --> M5["M5: Fast Decision Support Engine"]
    M6["M6: OpenCV Static Detector (10 Sample Images)"] -.->|Converts images to FrameSnapshot| M1
    M4 --> QG["Quality Gate: TEST_CASES.md + unittest / pytest"]
    M5 --> QG
```

---

## 4. SDLC Stage Gates (Input & Output Criteria)

Following Hemanth Sethuram's SDLC guidance, each stage requires explicit entry/exit gates before advancing:

| SDLC Stage | Input (Entry) Criteria | Output (Exit) Criteria |
|---|---|---|
| **1. Requirements** | Mentor feedback, sampling constraints (`~15 img/min`), and target congestion use cases. | Updated [prd.md](prd.md) with sampling interval, density thresholds, use cases, and BGR color contract; synced to [MEMORY.md](../../MEMORY.md). |
| **2. Design** | Approved PRD + fixed-viewport density & stagnation rules (no distance measurement). | Updated [design-doc.md](../30_ARCHITECTURE/design-doc.md) defining `FrameSnapshot`, density/trend math, and decision table. |
| **3. Implementation** | Reviewed design + test cases drafted in [tests/TEST_CASES.md](../../tests/TEST_CASES.md). | Modular Python code in `src/analytics/` (`M1`–`M5`) and `src/vision/` (`M6`) with type hints and docstrings. |
| **4. Verification** | Implemented modules + automated tests for every congestion use case and edge case. | All tests pass (`python -m unittest discover -s tests -v`), simulator outputs CSV/JSON/PNG plots cleanly. |
| **5. Demo & PR Merge** | Passing automated quality gate + updated [daily-team-commitment-tracker.md](../../notes/daily-team-commitment-tracker.md). | Team PR review completed, merged into `Develop`, ready for Monday demo. |

---

## 5. Phased Milestones & Tasks

### Milestone 1 — Data Model (`src/analytics/data_model.py`)
- **Task 1.1:** Define `VehiclePlacement` (class label, bounding box, normalized `(cx, cy)` center inside fixed viewport).
- **Task 1.2:** Define `FrameSnapshot` (timestamp in seconds, fixed viewport area, per-class counts, placements tuple).
- **Task 1.3:** Define `DensityTrendResult` and the **Congestion Use Cases catalog** (`FREE_FLOW_STEADY`, `MORNING_SURGE_BUILDING_UP`, `DROPOFF_STAGNANT_GRIDLOCK`, `STEADY_EQUILIBRIUM_FLOW`, `CLEARING_AFTER_INTERVENTION`, `NO_DATA_UNCALIBRATED`).
- **Exit Criteria:** Data structures serialize cleanly and generate deterministic traffic-number test scenarios without needing video files.

### Milestone 2 — Density Analysis (`src/analytics/congestion_model.py`)
- **Task 2.1:** Implement `compute_frame_density()` using fixed-viewport area + class footprint weights (`people`, `scooters`, `motorbikes`, `cars`).
- **Task 2.2:** Implement `classify_congestion_level()` (`Free Flow`, `Moderate`, `Heavy`, `Severe`, plus `No Data` when viewport area `<= 0` or input is missing).
- **Exit Criteria:** Varying vehicle counts/weights across fixed viewport area produces accurate, bounded density scores and never masks missing data as `Free Flow`.

### Milestone 3 — Congestion & Trend/Stagnation Detection (`src/analytics/congestion_model.py`)
- **Task 3.1:** Implement 5–10 s delta density (`delta_density`) and 30 s–2 min rolling slope (`trend_slope_per_min`).
- **Task 3.2:** Implement `estimate_stagnation_ratio()` comparing normalized vehicle placements across 2–3 consecutive snapshots (`3–4 s` apart).
- **Task 3.3:** Disambiguate constant density into `STAGNANT` (stationary placements across 2–3 frames) vs. `STEADY_FLOW` (moving placements, inflow ≈ outflow).
- **Exit Criteria:** Unit tests prove all 5 trend states (`BUILDING_UP`, `CLEARING`, `STAGNANT`, `STEADY_FLOW`, `INSUFFICIENT_HISTORY`) behave accurately on synthetic timestamped frames.

### Milestone 4 — Plots & Simulation (`src/analytics/simulator.py`)
- **Task 4.1:** Simulate all congestion use cases at the `15 images/min` (`4.0 s` interval) cadence using pure traffic numbers (`FrameSnapshot` series).
- **Task 4.2:** Export CSV step logs, JSON summaries, and Matplotlib multi-panel PNG plots showing density, trend state, stagnation ratio, and recommendations.
- **Exit Criteria:** `python -m src.analytics.simulator` runs headlessly and generates reproducible CSV/JSON/PNG artifacts for the Monday demo.

### Milestone 5 — Decision Support (`src/analytics/decision_engine.py`)
- **Task 5.1:** Implement `recommend_from_trend()` combining density level, trend state (`BUILDING_UP` vs `CLEARING` vs `STAGNANT` vs `STEADY_FLOW`), and dominant vehicle class.
- **Task 5.2:** Ensure `STAGNANT` congestion triggers obstruction/drop-off clearance immediately, while `CLEARING` avoids unnecessary alarm escalation.
- **Exit Criteria:** Fast deterministic (`< 1 ms`) recommendations verified across all congestion use cases.

### Milestone 6 — Picture Detection Adapter (`src/vision/static_detector.py`)
- **Task 6.1:** Collect 10 real timestamped Atria gate pictures (owned by picture-task teammate; `--generate-demo` available for offline dry runs).
- **Task 6.2:** Convert `static_detector.py` batch detections into `FrameSnapshot` records that feed directly into `M1`–`M5`.
- **Note:** Continuous video processing remains paused until `M1`–`M5` are demonstrated and signed off.

---

## 6. Automated Quality Gate

Before any PR merges into `Develop` or is demonstrated on Monday:
1. All test cases in [tests/TEST_CASES.md](../../tests/TEST_CASES.md) are mapped to automated assertions.
2. Run from repository root:
   ```powershell
   python -m unittest discover -s tests -v
   ```
   *(Or `pytest tests -v` when `pytest` is installed.)*
3. Smoke-check simulation artifacts:
   ```powershell
   python -m src.analytics.simulator --use-case all --output-dir outputs/simulation
   ```
4. **Pass Condition:** 100% of tests pass with 0 failures and 0 skipped assertions, and simulation artifacts generate cleanly.
