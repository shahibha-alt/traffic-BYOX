# System Architecture & Mathematical Design — CampusFlow (`traffic-BYOX`)

**Scope:** P1 Single-Laptop Prerecorded Pipeline & Congestion Simulation  
**Target Scenario:** Atria University Main Gate (8:00–8:45 AM)  
**Date:** 10 December 2026  

*(Archived city/stadium-scale enterprise design lives in [design-doc-city-scale.md](../99_ARCHIVE/design-doc-city-scale.md).)*

---

## 1. P1 Pipeline Overview

```mermaid
flowchart LR
    A["Prerecorded Clips (.mp4) / 10 Sample Images"] --> B["src/vision/video_reader.py (Frame Extraction)"]
    A --> C["src/vision/static_detector.py (OpenCV Detection + Color Boxes)"]
    B --> C
    C --> D["Detection JSON (Classes, BBoxes, Pixel Areas)"]
    D --> E["src/analytics/congestion_model.py (Area Weights + Congestion Index)"]
    E --> F["src/analytics/decision_engine.py (Fast Rule/Score Recommendations)"]
    F --> G["src/analytics/simulator.py (8:00-8:45 AM Simulation + Plots)"]
```

---

## 2. Single-Laptop Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python 3.11+ (tested on 3.13) | Core implementation & CLI |
| Computer Vision | OpenCV (`opencv-python`), NumPy | Frame extraction, HOG/Haar detection, ROI overlays, color bounding boxes |
| Math & Simulation | NumPy, Matplotlib | Area-weighted Congestion Index, queue buildup, visual plots |
| Testing | `unittest` / `pytest` | Unit and integration verification under `tests/` |

---

## 3. Component Design

### 3.1 Video Frame Acquisition (`src/vision/video_reader.py`)
Refactored from Yashwanth's `capture/data` work:
- Reads prerecorded `.mp4` / `.avi` files via `cv2.VideoCapture` and extracts sampled frames (e.g., every `N` seconds) into `.jpg` sample images for static detection.
- Also preserves a clean `record_camera_clip()` helper for capturing local test clips cleanly without locking the main pipeline to live streaming.

### 3.2 Static Image Object Detection (`src/vision/static_detector.py`)
Runs before multi-frame tracking (P2) to keep P1 verifiable on 10 sample images:
- **Classes:** `people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`.
- **Detectors:**
  - `people`: Built-in OpenCV `cv2.HOGDescriptor` (`getDefaultPeopleDetector()`) works offline with zero extra files, plus optional Haar cascade XMLs when supplied.
  - `cars`, `motorbikes`, `scooters`: Optional local OpenCV Haar cascade XMLs (`models/cascades/*.xml`) or local DNN/ONNX model when available, plus structured ROI/contour detection fallback for calibration tests.
  - `gates` and `roads`: Fixed-camera scene ROI geometry loaded from config (or optional edge/region masks), since fixed-gate geometry does not move frame-to-frame.
- **Outputs:**
  1. Annotated `.jpg`/`.png` images with **per-class BGR colors** defined in [prd.md](../20_ACTIVE_SPECS/prd.md#3-bounding-box-color-contract-required-for-all-vision-code).
  2. Structured JSON per image (`detections`, `counts_by_class`, `occupied_area_px`, `available_road_area_px`).

### 3.3 Mathematical Congestion Model (`src/analytics/congestion_model.py`)
Turns static detections (or simulated arrivals) into a normalized **Congestion Index** `CI ∈ [0.0, 1.0]`:

1. **Object-size weighted demand (`D_weighted`):**
   Each detected class `c` has a physical/footprint weight `w_c` (reflecting road space consumed at the gate):
   - `scooters`: `0.5`
   - `motorbikes`: `0.6`
   - `people`: `0.25`
   - `cars`: `1.5`
   When bounding-box pixel areas are available inside the calibrated road ROI, effective pixel occupancy ratio is:
   $$R_{\text{area}} = \min\left(1.0,\ \frac{\sum_{i} \text{area\_px}_i \cdot \alpha_{c_i}}{A_{\text{road\_available}}}\right)$$
   where `A_road_available` is the usable road/gate area minus any static blocked gate area.

2. **Weighted Congestion Index (`CI`):**
   Combines weighted area occupancy (`R_area`) and queue-pressure ratio (`Q_ratio = queue_pcu / buffer_capacity_pcu`):
   $$CI = \text{clip}\left(\beta_1 R_{\text{area}} + \beta_2 Q_{\text{ratio}},\ 0.0,\ 1.0\right)$$
   with default weights `β1 = 0.6`, `β2 = 0.4`.

3. **Congestion Levels:**
   - `0.00 – 0.30`: `Free Flow`
   - `0.31 – 0.55`: `Moderate`
   - `0.56 – 0.75`: `Heavy`
   - `0.76 – 1.00`: `Severe`
   - Missing/invalid input: `No Data` (never `Free Flow`).

### 3.4 Fast Decision Engine (`src/analytics/decision_engine.py`)
Deterministic "Type One" decision layer (microsecond evaluation, zero LLM round-trips) mapping `CI`, dominant object class, and queue growth rate to concrete recommendations:
- `Free Flow` → `MAINTAIN_NORMAL_OPS`
- `Moderate` + high `cars` drop-off share → `ENFORCE_15S_DROP_OFF_MARSHAL`
- `Heavy` + `two-wheeler` (`motorbikes`/`scooters`) surge → `OPEN_DEDICATED_2W_LANE`
- `Heavy`/`Severe` + pedestrian (`people`) gate conflict → `SEPARATE_PEDESTRIAN_CORRIDOR`
- `Severe` + sustained queue overflow → `DIVERT_DROP_OFF_BEFORE_GATE`

### 3.5 Peak-Window Simulator (`src/analytics/simulator.py`)
Simulates 45 one-minute intervals (**8:00–8:45 AM**) using baseline arrival profiles, gate clearance rate, and drop-off dwell seconds—producing step-by-step recommendations and a summary chart (`outputs/simulation_summary.png`) for the Monday demo.
