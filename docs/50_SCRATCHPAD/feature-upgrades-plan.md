# Plan: Vehicle Detection, Image Analytics, API Integration, Analytics & Sampling Docs

## Selected Personas
- `opencv-expert`: Static & fallback vehicle detection, anti-merging, bounding box visualization
- `python-developer`: Modular FastAPI + vision/analytics integration
- `math-modeler`: PCU congestion index, queue-length metrics, and real-data peak charts

## Scope
1. **Vision (`src/vision/static_detector.py`, `src/vision/yolo_detector.py`, `src/vision/traffic_analyzer.py`, `src/vision/tracker.py`):**
   - Fix zero-detection on static gate images and eliminate MOG2 single-image failure.
   - Add class-segmented + anti-merging contour splitting so overlapping/adjacent vehicles do not merge.
   - Render crisp per-class bounding boxes and cross-verify counts on `data/sample_images/atria_gate_sample_01..10.jpg`.
2. **Analytics (`src/analytics/congestion_model.py`, `src/analytics/simulator.py`):**
   - Unify vehicle class weights (`cars`, `motorcycles`/`motorbikes`, `scooters`, `buses`, `trucks`, `people`).
   - Compute real Congestion Index (`0.00-1.00`) and queue length (`PCU`, `vehicles`, `meters`).
3. **API (`src/api/main.py`, `src/api/functions.py`):**
   - Add `GET /videos/{video_id}/file`, `GET /images/{image_id}/annotated`, and `GET /analytics/summary`.
   - Validate video uploads, prevent filename overwrites, and persist enriched congestion/queue/dimension fields.
4. **Web Frontend (`src/web/`):**
   - Fix `App.jsx` -> `TrafficView.jsx` prop wiring, add `<AnnotatedImageCanvas />` and `<ImageLightboxModal />`.
   - Display uploaded images & bounding boxes in Dashboard/Overview, Media Queue, and Traffic View.
   - Separate Actual Computed Data from Simulated Baseline (Placeholder) in Overview & Gate Sim charts.
5. **Docs (`docs/40_RESEARCH_AND_BRAINSTORMING/sampling-methodology.md`, `docs/00_INDEX.md`):**
   - Document 4.0s (15 img/min) sampling interval, consistency, stagnant vs police-controlled traffic, and rationale.
