# System Architecture & Density-Trend Design — CampusFlow (`traffic-BYOX`)

**Scope:** P1 Single-Laptop Picture-Sample Analytics & Simulation  
**Target Scenario:** Atria University Main Gate (8:00–8:45 AM)  
**Build Plan:** [BUILD_PLAN.md](../20_ACTIVE_SPECS/BUILD_PLAN.md)  
**Date:** 12 December 2026  

*(Archived city/stadium-scale enterprise design lives in [design-doc-city-scale.md](../99_ARCHIVE/design-doc-city-scale.md).)*

---

## 1. Core Architectural Principle

**Analytics first, picture adapters second, continuous video later.**  
The core engine operates purely on timestamped `FrameSnapshot` records (traffic counts + normalized viewport placements). Both synthetic congestion-use-case numbers and OpenCV picture detections convert into `FrameSnapshot`, so the entire analytics, simulation, and decision pipeline is testable without video files.

```mermaid
flowchart LR
    S["Traffic Numbers / Use Cases"] --> D["Data Model: FrameSnapshot + VehiclePlacement"]
    V["Static Pictures (~15 img/min, 1 every 4s)"] --> CV["src/vision/static_detector.py"]
    CV --> D
    D --> M["src/analytics/congestion_model.py (Fixed-Area Density + 5-10s Delta + 30s-2m Trend + Stagnation)"]
    M --> DE["src/analytics/decision_engine.py (Fast Type One Recommendations)"]
    M --> SIM["src/analytics/simulator.py (Use-Case Simulation + PNG Plots)"]
```

---

## 2. Mathematical Model (No Perspective Distance Measurement)

### 2.1 Fixed-Viewport Density
Because the gate camera has a fixed viewport, the monitored road area $A_{\text{viewport}}$ is constant and known in advance—avoiding error-prone camera-perspective distance estimation.

1. **Class-weighted vehicle load (PCU-equivalent):**
   $$W = 0.25\,N_{\text{people}} + 0.50\,N_{\text{scooters}} + 0.60\,N_{\text{motorbikes}} + 1.50\,N_{\text{cars}}$$
2. **Normalized Density Index ($D \in [0, 1]$):**
   When bounding-box pixel areas are provided, effective area occupancy combines with normalized capacity load ($W / C_{\text{viewport}}$):
   $$D = \text{clip}\left(w_a \frac{\sum_i \text{area\_px}_i \cdot \alpha_{c_i}}{A_{\text{viewport}}} + w_c \frac{W}{C_{\text{viewport}}},\ 0.0,\ 1.0\right)$$
   If $A_{\text{viewport}} \le 0$ or the snapshot is missing, the model returns `None` (`No Data`).

### 2.2 Frame-to-Frame Density Trend (5–10 s Delta over 30 s–2 min)
At **15 images/minute** (`Δt ≈ 4 s`), comparing the current frame $t$ against a reference frame 5–10 seconds earlier ($t - \Delta t_{\text{lag}}$, default `8 s`, i.e., 2 frames back) gives instantaneous density change:
$$\Delta D = D(t) - D(t - \Delta t_{\text{lag}})$$
Over the rolling **30 s–2 min** window (default `60 s`), linear regression slope $m_{\text{trend}}$ (units: density change per minute) indicates sustained buildup or clearance.

### 2.3 Stagnant vs. Steady-Flow Disambiguation (2–3 Frames)
When $|\Delta D| \le \epsilon_{\text{const}}$ (`0.04`), density is constant for one of two opposite reasons:
- **Stagnation check:** Compare each vehicle's normalized placement $(c_x, c_y)$ in the current frame against its nearest same-class neighbor in the previous 2–3 snapshots. If displacement stays below `threshold` (default `0.03` of viewport width/height) for a high fraction of vehicles (`stagnation_ratio >= 0.60`), traffic is **`STAGNANT`** (gridlocked).
- **Steady Flow:** If density is constant while `stagnation_ratio < 0.60`, vehicles are moving through at `inflow ≈ outflow`, classified as **`STEADY_FLOW`**.

---

## 3. Core Congestion Use Cases

| Use Case ID | Scenario | Density Level | Trend State | Expected Decision Action |
|---|---|---|---|---|
| `FREE_FLOW_STEADY` | Light morning arrivals moving smoothly | `Free Flow` | `STEADY_FLOW` | `MAINTAIN_NORMAL_OPS` |
| `MORNING_SURGE_BUILDING_UP` | 8:15 AM arrival wave stacking up at gate | `Moderate` / `Heavy` | `BUILDING_UP` | `OPEN_DEDICATED_2W_LANE` / `ENFORCE_15S_DROP_OFF_MARSHAL` |
| `DROPOFF_STAGNANT_GRIDLOCK` | Cars parked/dwelling at gate across 3+ frames | `Heavy` / `Severe` | `STAGNANT` | `CLEAR_STAGNANT_OBSTRUCTION` / `DIVERT_DROP_OFF_BEFORE_GATE` |
| `STEADY_EQUILIBRIUM_FLOW` | High but moving inflow == outflow | `Moderate` | `STEADY_FLOW` | `MONITOR_EQUILIBRIUM_FLOW` |
| `CLEARING_AFTER_INTERVENTION` | Density dropping after lane split | `Moderate` / `Heavy` | `CLEARING` | `MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR` |
| `NO_DATA_UNCALIBRATED` | Missing snapshot or zero viewport area | `No Data` | `INSUFFICIENT_HISTORY` | `CHECK_INPUT_SOURCE` |
