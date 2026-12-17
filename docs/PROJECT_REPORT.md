# CampusFlow (`traffic-BYOX`) — Complete Project Report

**Target Wedge (Phase 1 / P1):** Atria University Main Gate Peak-Hour Bottleneck (**8:00–8:45 AM**)  
**Execution Model:** Single-laptop, offline-capable Python pipeline (OpenCV + NumPy + Matplotlib + Streamlit)

---

## 1. What the Project Is

**CampusFlow (`traffic-BYOX`)** is a lightweight traffic congestion analysis, simulation, and gate-management decision-support system designed for **Atria University's Main Gate** during the **8:00–8:45 AM** morning arrival rush.

During that 45-minute window, mixed traffic—**cars, motorbikes, scooters, drop-off vehicles, and pedestrians**—converges onto a narrow gate throat and approach buffer. Short car drop-off dwell spikes and uncoordinated entry quickly create queues back onto the approach road.

Rather than starting with expensive live CCTV infrastructure, GPU clusters, or multi-city routing, **Phase 1 (P1)** locks a focused, verifiable single-laptop wedge:
- **Inputs:** Prerecorded `.mp4`/`.avi` video clips, batches of static `.jpg`/`.png` gate snapshots (`~15 images/minute`, every `4 s`), or structured traffic-count series.
- **Outputs:** Class-colored annotated gate images, structured detection JSON, normalized fixed-viewport density & congestion levels, frame-to-frame trend & stagnation analysis, deterministic gate-control recommendations, CSV/JSON/PNG simulation reports, and an interactive Streamlit web dashboard.

> **Intentionally Deferred to P2/P3:** Live RTSP/CCTV streaming, multi-frame object tracking (`ByteTrack`/SORT), homography speed calibration, backend REST/WebSocket APIs (`src/api/`), Redis/TimescaleDB persistence, ANPR/number-plate reading, fines/challans, and automated signal hardware control are explicitly out of scope for P1.

---

## 2. What It Does

CampusFlow connects **four modular layers** into one reproducible pipeline:

| Layer | Module(s) | What It Does |
|---|---|---|
| **1. Vision Ingestion & Static Detection** | `src/vision/video_reader.py`, `src/vision/static_detector.py` | Extracts sampled frames from prerecorded `.mp4`/`.avi` clips; runs static OpenCV detection (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`); draws PRD-standardized BGR bounding boxes; exports per-image JSON and `batch_summary.json`. |
| **2. Snapshot Data Model & Use Cases** | `src/analytics/data_model.py` | Converts detection JSON (`from_detection_record`) or raw numeric counts (`from_traffic_numbers`) into timestamped `FrameSnapshot` objects with normalized `(cx, cy)` coordinates; generates 6 standard congestion scenarios. |
| **3. Mathematical Congestion & Trend Engine** | `src/analytics/congestion_model.py` | Computes PCU-weighted demand, fixed-viewport Density Index (`0.00–1.00`), short-lag density delta (`5–10 s`), rolling trend slope (`30 s–2 min`), 2–3 frame stagnation ratio (disambiguating stationary gridlock from moving flow), clearance time estimates, and 1-minute queue dynamics. |
| **4. Fast Decision Engine, Simulator & UI** | `src/analytics/decision_engine.py`, `src/analytics/simulator.py`, `src/frontend/presenter.py`, `src/frontend/app.py` | Produces instant deterministic ("Type One") operational recommendations; runs CLI batch/peak-window/use-case simulations exporting CSV, JSON, and PNG plots; serves an interactive 3-tab Streamlit dashboard in the browser. |

---

## 3. How It Works (Architecture, Math & Decision Logic)

### 3.1 End-to-End Pipeline

```mermaid
flowchart LR
    V["Prerecorded Video (.mp4/.avi)"] -->|extract_frames| I["Static Gate Images (.jpg/.png)"]
    I -->|StaticObjectDetector| D["Annotated Images + batch_summary.json"]
    N["Numeric Counts / What-If Inputs"] --> S["FrameSnapshot (4s cadence)"]
    D -->|from_detection_record| S
    S -->|analyze_density_trend| M["Density, Delta, Slope & Stagnation Ratio"]
    M -->|recommend_from_trend| R["Type One Gate Action + Priority"]
    S -->|simulator.py| O["CSV, JSON & PNG Reports"]
    M --> UI["Streamlit Dashboard (3 Tabs)"]
    R --> UI
```

---

### 3.2 Vision & PRD Bounding Box Color Contract

`src/vision/static_detector.py` processes each image through three detection sources:
1. **Configured Scene ROIs:** Fixed camera geometry for `roads` (`[0.05, 0.40, 0.90, 0.55]`) and `gates` (`[0.35, 0.25, 0.30, 0.20]`) to establish `available_road_area_px`.
2. **Built-in OpenCV HOG + SVM Detector:** Offline pedestrian (`people`) detection when `cv2.HOGDescriptor` is available (OpenCV `4.x`; safely skipped if running OpenCV `5.1.0+`).
3. **Optional Haar Cascade XMLs (`models/cascades/`):** Loads `haarcascade_fullbody.xml`, `haarcascade_cars.xml`, `haarcascade_motorbikes.xml`, and `haarcascade_scooters.xml` if supplied and `cv2.CascadeClassifier` is available.

All annotated images use the exact **BGR** color contract from [prd.md](20_ACTIVE_SPECS/prd.md):

| Class | BGR Tuple | Visual Color | Role in Analytics |
|---|---|---|---|
| `people` | `(0, 255, 255)` | Yellow | Demand class (`0.25` PCU) |
| `gates` | `(255, 0, 255)` | Magenta | Static gate throat ROI |
| `roads` | `(128, 128, 128)` | Gray | Available road surface ROI (`available_road_area_px`) |
| `cars` | `(255, 0, 0)` | Blue | Demand class (`1.50` PCU) |
| `motorbikes` | `(0, 165, 255)` | Orange | Demand class (`0.60` PCU) |
| `scooters` | `(0, 255, 0)` | Green | Demand class (`0.50` PCU) |

---

### 3.3 Mathematical Congestion Model

#### A. Class Footprint Weights (`DEMAND_WEIGHTS` & `AREA_IMPACT_MULTIPLIERS`)
Defined in `src/analytics/congestion_model.py`:

| Class | Demand Weight (PCU) | Area Impact Multiplier |
|---|---:|---:|
| `people` | `0.25` | `0.60` |
| `scooters` | `0.50` | `0.90` |
| `motorbikes` | `0.60` | `1.00` |
| `cars` | `1.50` | `1.25` |

Total weighted demand is:

$$D_{\text{PCU}} = \sum_{c \in \text{demand}} \text{count}_c \cdot w_c$$

and the class contributing the largest share of $D_{\text{PCU}}$ is flagged as `dominant_class`.

#### B. Fixed-Viewport Density Index (`compute_frame_density`)
Without requiring real-world distance calibration, the model combines **area occupancy** and **PCU count pressure** inside the fixed camera viewport (default `viewport_capacity_pcu = 18.0`, `area_weight = 0.45`, `count_weight = 0.55`):

$$R_{\text{area}} = \min\left(1.0,\ \frac{\sum_i \text{area\_px}_i \cdot \alpha_{c_i}}{A_{\text{viewport}}}\right), \qquad R_{\text{count}} = \min\left(1.0,\ \frac{D_{\text{PCU}}}{C_{\text{viewport}}}\right)$$

$$\text{Density Index} = \text{clip}\left(0.45\, R_{\text{area}} + 0.55\, R_{\text{count}},\ 0.0,\ 1.0\right)$$

- **Missing / Invalid Input Safety:** If the snapshot is `None` or `viewport_area_px <= 0`, `density_index` is `None` and the level is **`No Data`** (it never falsely reports `Free Flow`).

#### C. Congestion Level Thresholds (`classify_congestion_level`)

| Density / Congestion Index | Level |
|---|---|
| `None` (invalid / zero viewport) | `No Data` |
| `0.00 – 0.30` | `Free Flow` |
| `0.31 – 0.55` | `Moderate` |
| `0.56 – 0.75` | `Heavy` |
| `0.76 – 1.00` | `Severe` |

#### D. Frame-to-Frame Trend & Stagnation Disambiguation (`analyze_density_trend`)
Using timestamped snapshots (default `4.0 s` apart = `15 images/minute`):
1. **Short-Lag Delta (`short_lag_sec = 8.0`):** Compares the current frame's density against the prior frame closest to `t_now - 8 s` (`delta_density`).
2. **Rolling Trend Slope (`trend_window_sec = 60.0`):** Computes an ordinary least-squares (OLS) linear slope in density units per minute over the last 60 seconds (`trend_slope_per_min`).
3. **2–3 Frame Stagnation Ratio (`estimate_stagnation_ratio`):** Checks each object's normalized `(cx, cy)` position against the nearest same-class object in the previous `2–3` frames. Any object moving `<= 0.03` (3% of viewport width/height) across every checked prior frame is counted as stationary.
4. **Trend State Classification:**
   - **`INSUFFICIENT_HISTORY`:** Fewer than 2 valid frames.
   - **`STAGNANT`:** `|delta_density| < 0.04`, `D_PCU > 0`, and `stagnation_ratio >= 0.60` (high or moderate density where vehicles are stuck in place).
   - **`BUILDING_UP`:** `delta_density >= 0.04`, or flat short delta with `trend_slope_per_min >= 0.05`.
   - **`CLEARING`:** `delta_density <= -0.04`, or flat short delta with `trend_slope_per_min <= -0.05`.
   - **`STEADY_FLOW`:** Density is stable and vehicles are moving (`stagnation_ratio < 0.60`).
5. **Estimated Clearance Time (`estimate_clearance_time_min`):** Divides `D_PCU` by `base_clearance_pcu_per_min = 6.0`, scaled down by `0.45×` when `STAGNANT` or `0.75×` when `BUILDING_UP`.

#### E. 45-Minute Peak-Window Queue Dynamics (`simulate_peak_window`)
In addition to 4-second snapshot trends, `src/analytics/simulator.py` models 1-minute queue buildup from **08:00 to 08:45 AM** (`evaluate_frame_congestion` + `step_queue_dynamics`):

$$\text{effective\_clearance} = \frac{\text{base\_clearance} \times \text{active\_lanes}}{1 + \text{dropoff\_dwell\_sec} / 30}$$

$$\text{queue}_{t+1} = \max\left(0,\ \text{queue}_t + \text{arrival\_pcu}_t - \text{effective\_clearance}\right)$$

---

### 3.4 Fast Deterministic ("Type One") Decision Engine

`src/analytics/decision_engine.py` evaluates rules in sub-millisecond time without LLM latency. `recommend_from_trend` maps `(level, trend_state, dominant_class)` into concrete gate directives:

| Condition | Action Code | Priority | Operational Directive |
|---|---|---|---|
| Missing / zero viewport | `CHECK_INPUT_SOURCE` | `HIGH` | Inspect camera/ROI calibration |
| `STAGNANT` + `Heavy`/`Severe` | `CLEAR_STAGNANT_OBSTRUCTION` | `CRITICAL` | Dispatch marshal immediately to clear stationary blockage |
| `STAGNANT` + `Moderate` | `CLEAR_STAGNANT_OBSTRUCTION` | `HIGH` | Clear stopped vehicles before queue propagates |
| `CLEARING` (above `Free Flow`) | `MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR` | `LOW` | Hold existing diversion; avoid panic escalation |
| `BUILDING_UP` + `Heavy`/`Severe` + `motorbikes`/`scooters` | `OPEN_DEDICATED_2W_LANE` | `HIGH` | Separate two-wheelers into dedicated left bypass lane |
| `BUILDING_UP` + `Heavy`/`Severe` + `people` | `SEPARATE_PEDESTRIAN_CORRIDOR` | `HIGH` | Channel pedestrians along side walkway |
| `BUILDING_UP` + `Severe` + `cars` | `DIVERT_DROP_OFF_BEFORE_GATE` | `CRITICAL` | Divert car drop-offs 50 m ahead of main gate |
| `BUILDING_UP` + `Heavy` + `cars` | `ENFORCE_15S_DROP_OFF_MARSHAL` | `HIGH` | Enforce <=15 s drop-off dwell clearance |
| `STEADY_FLOW` + `Heavy`/`Severe`/`Moderate` | `MONITOR_EQUILIBRIUM_FLOW` | `LOW`/`MEDIUM` | Keep moving lanes flowing; do not interrupt steady flow |
| `Free Flow` (`STEADY_FLOW` / `CLEARING`) | `MAINTAIN_NORMAL_OPS` | `NONE` | Standard single-lane gate operations |

---

## 4. Why This Project Is Helpful

1. **Solves the Real Bottleneck First:** Atria's congestion isn't constant all day—it is driven by short **8:15–8:30 AM drop-off dwell spikes** and **two-wheeler bursts**. Measuring `cars` (`1.50` PCU) separately from `scooters` (`0.50`) and `people` (`0.25`) tells gate staff *which* intervention actually helps (e.g., a 2-wheeler bypass lane vs. a 15-second drop-off marshal).
2. **Prevents False Alarms (Stagnant vs. Steady Flow):** A road with 8 moving cars and 8 scooters has the same single-frame density as a road blocked by 8 parked drop-off cars. By comparing normalized `(cx, cy)` placements across **2–3 frames**, CampusFlow triggers `CRITICAL` alerts **only for genuine stagnant gridlock** (`CLEAR_STAGNANT_OBSTRUCTION`) and avoids interrupting smooth equilibrium traffic (`MONITOR_EQUILIBRIUM_FLOW`).
3. **Avoids Over-Reacting When Traffic Is Already Clearing:** Seeing negative `delta_density` and negative OLS slope triggers `MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR` (`LOW`) instead of escalating new restrictions while a queue is already draining.
4. **Zero-GPU, Low-Bandwidth, Single-Laptop Ready:** Processing `15 images/minute` (`4 s` snapshots) instead of heavy 30 FPS deep-learning tracking means it runs on any student laptop and works with simple phone photos or prerecorded clips.
5. **Safe Failure Handling (`No Data`):** Uncalibrated or empty frames never default to green/`Free Flow`; they explicitly raise `CHECK_INPUT_SOURCE`.

---

## 5. How to Run It With New Data (Step-by-Step)

All commands run from the repository folder:

```powershell
cd "c:\Shahibha Notes\traffic - byox\traffic-BYOX"
```

### Scenario A: Running With New Gate Photos (`.jpg` / `.png`)
1. **Place your new images** (up to 10 snapshots in chronological order, e.g., taken ~4 s apart) into `data/sample_images/` (move or replace old images if you only want the new batch analyzed).
2. **Run OpenCV static detection:**
   ```powershell
   python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections
   ```
   - Produces annotated images (`*_annotated.jpg`), per-image JSONs, and `outputs/detections/batch_summary.json`.
   - *(Tip: If you want built-in OpenCV HOG pedestrian detection enabled on real photos, ensure OpenCV 4.x is installed via `pip install "opencv-python>=4.8,<5.0"`. To also detect cars/motorbikes/scooters automatically without external ML frameworks, place Haar XML files in `models/cascades/` matching `DEFAULT_CASCADE_FILES` in `src/vision/static_detector.py`.)*
3. **Feed those new detections into the analytics & simulator:**
   ```powershell
   python -m src.analytics.simulator --batch-json outputs/detections/batch_summary.json --output-dir outputs/batch_sim --interval-sec 4.0
   ```
   - Produces `density_trend_report.csv`, `density_trend_summary.json`, `density_trend_plot.png`, plus `simulation_report.csv`, `simulation_summary.json`, and `simulation_plot.png` in `outputs/batch_sim/`.
4. **Or run it live in the browser UI:**
   - Start `python -m streamlit run src/frontend/app.py`, open Tab 3 (**Picture Detection Pipeline**), and click **"Run Static Picture Detection & Analytics"**. It automatically picks up whatever images are in `data/sample_images/`.

---

### Scenario B: Running With a New Prerecorded Video Clip (`.mp4` / `.avi`)
1. **Extract sampled frames** from your local video clip (keep raw `.mp4`/`.avi` files outside Git or ignored):
   ```powershell
   python -m src.vision.video_reader --video "path\to\atria_gate_clip.mp4" --output-dir data/sample_images --max-frames 10 --step-seconds 4.0
   ```
2. **Run detection + batch simulation** using Steps 2 & 3 from Scenario A (or Tab 3 in the Streamlit app).

---

### Scenario C: Running With New Numeric Traffic Counts (No Images Needed)
- **Interactive Browser Playground:**
  1. Start `python -m streamlit run src/frontend/app.py`.
  2. Open Tab 2 (**What-If Playground**), set your new counts for `Cars`, `Motorbikes`, `Scooters`, and `People`, and toggle stationary vs. moving vehicles to see instant density, trend state, stagnation ratio, and decision rationale.
- **Programmatic Python Input (Custom Timestamped Series):**
  Feed field counts directly via `FrameSnapshot.from_traffic_numbers` and `evaluate_snapshot_series`:
  ```python
  from src.analytics.data_model import FrameSnapshot
  from src.analytics.simulator import evaluate_snapshot_series, export_trend_outputs

  snapshots = [
      FrameSnapshot.from_traffic_numbers(0.0, {"cars": 2, "motorbikes": 3, "scooters": 4, "people": 5}),
      FrameSnapshot.from_traffic_numbers(4.0, {"cars": 5, "motorbikes": 5, "scooters": 6, "people": 8}),
      FrameSnapshot.from_traffic_numbers(8.0, {"cars": 8, "motorbikes": 6, "scooters": 7, "people": 10}),
  ]
  steps = evaluate_snapshot_series("ATRIA_FIELD_RUN", snapshots)
  export_trend_outputs({"ATRIA_FIELD_RUN": steps}, "outputs/field_run")
  ```

---

### Scenario D: Recording & Calibrating Against Real Field Counts
1. Fill in actual 8:00–8:45 AM manual gate observations (counts, drop-off dwell seconds, approach buffer length) inside [atria-gate-field-counts.csv](10_DISCOVERY/atria-gate-field-counts.csv).
2. Use those measured numbers to tune `viewport_capacity_pcu` (default `18.0` in `congestion_model.py`), `buffer_capacity_pcu` (`15.0` PCU), and `base_clearance_pcu_per_min` (`14.0` PCU/min in `simulator.py`) to match Atria's physical gate width.

---

### Quick Verification & Launch Checklist
```powershell
cd "c:\Shahibha Notes\traffic - byox\traffic-BYOX"
python -m unittest discover -s tests -v                                          # Run all 34 automated tests
python -m src.analytics.simulator --use-case all --output-dir outputs/simulation # Regenerate all 6 scenario outputs
python -m streamlit run src/frontend/app.py                                      # Launch browser presentation UI
```
