# CampusFlow (`traffic-BYOX`) — Stage-by-Stage Project Plan

**Target Wedge (P1):** Atria University Main Gate Peak-Hour Bottleneck (8:00–8:45 AM)  
**Last Updated:** 17 December 2026  
**Status Legend:** `✅` Done · `🟡` In Progress / Ready for Data · `⬜` Not Started

---

## Stage 1: Problem Discovery & Documentation Foundation
**Goal:** Define the exact real-world bottleneck, organize the documentation lifecycle, and gather baseline field data.

- ✅ **Problem Framing & Lifecycle Structure:** Organized documentation under `docs/` with [00_INDEX.md](../00_INDEX.md), [DISCOVERY.md](../10_DISCOVERY/DISCOVERY.md), and [research.md](../40_RESEARCH_AND_BRAINSTORMING/research.md).

---

## Stage 2: Requirements, System Architecture & Math Design
**Goal:** Lock the P1 single-laptop scope, define contracts, and design the congestion math before writing production code.

- ✅ **Product Requirements (PRD):** Locked P1 scope (prerecorded `.mp4`/`.avi` and `.jpg`/`.png`, 6 target classes: `people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`, and the fixed BGR bounding-box color contract) in [prd.md](../20_ACTIVE_SPECS/prd.md).
- ✅ **Architecture & Mathematical Model:** Designed the 5-step pipeline, area-weighted Congestion Index (`CI ∈ [0.0, 1.0]`), congestion levels (`Free Flow` to `Severe` + `No Data`), and deterministic "Type One" decision rules in [design-doc.md](../30_ARCHITECTURE/design-doc.md).
- ✅ **Deferred Scope Archival:** Isolated city/stadium-scale specs in [requirements-city-scale.md](../99_ARCHIVE/requirements-city-scale.md) and [design-doc-city-scale.md](../99_ARCHIVE/design-doc-city-scale.md) so P1 stays focused.

---

## Stage 3: Repository Governance, Git Workflow & AI Setup
**Goal:** Establish clean branching, team accountability, and plan-first AI workflows.

- ✅ **Agent & Repo Setup:** Configured `.agents/` (personas, protocols, skills, templates, and memory), the repository [README.md](../../README.md), and the [daily-team-commitment-tracker.md](../../notes/daily-team-commitment-tracker.md).

---

## Stage 4: P1 Media Ingestion & Static Computer Vision
**Goal:** Turn prerecorded clips and sample gate images into annotated images and structured JSON detections.

- ✅ **Frame Extraction:** Implemented sampled frame extraction from supported video files in [`src/vision/video_reader.py`](../../src/vision/video_reader.py).
- ✅ **Static Object Detection:** Implemented multi-class detection/annotation with the exact PRD BGR colors and per-image JSON output (`detections`, `counts_by_class`, `occupied_area_px`, `available_road_area_px`) in [`src/vision/static_detector.py`](../../src/vision/static_detector.py).

---

### Stage 5: P1 Congestion Model, Decision Engine & Simulation
**Goal:** Convert detection counts/areas into a Congestion Index, fast gate-control actions, and an 8:00–8:45 AM simulation.

- ✅ **Data Model & Congestion Trends:** Implemented frame snapshots, weighted demand, fixed-viewport density, trend/stagnation analysis, queue metrics, and severity classification in [`data_model.py`](../../src/analytics/data_model.py) and [`congestion_model.py`](../../src/analytics/congestion_model.py).
- ✅ **Decision Engine:** Implemented deterministic rules mapping `CI`, dominant class, and queue growth to gate actions (e.g., `ENFORCE_15S_DROP_OFF_MARSHAL`, `OPEN_DEDICATED_2W_LANE`, `DIVERT_DROP_OFF_BEFORE_GATE`) in [`src/analytics/decision_engine.py`](../../src/analytics/decision_engine.py).

---

## Stage 6: P1 Verification, PR Merge & Demo Delivery
**Goal:** Verify all modules with automated tests, land the code on `Develop`, and deliver the P1 demo.


- ⬜ **PR Review & Merge:** Cross-review the active feature work, merge into `Develop`, update [daily-team-commitment-tracker.md](../../notes/daily-team-commitment-tracker.md), and tag a milestone baseline on `main`.
- ⬜ **P1 Demo:** Present the 10-image detection outputs and 8:00–8:45 AM mathematical simulation & decision recommendations.

---

## Stage 7: P2 — Video Analytics & Calibrated Flow Metrics
**Goal:** Extend the snapshot analytics to videos, then calibrate movement metrics against the real camera view.

- ✅ **Video Analysis & Tracking Foundation:** Implemented YOLO vehicle detection, video traffic and parking analyzers, and persistent tracking with a fallback in [`yolo_detector.py`](../../src/vision/yolo_detector.py), [`traffic_analyzer.py`](../../src/vision/traffic_analyzer.py), [`parking_analyzer.py`](../../src/vision/parking_analyzer.py), and [`tracker.py`](../../src/vision/tracker.py).
- ⬜ **Speed & Dwell Calibration:** Add ROI homography / perspective calibration to measure real-world vehicle speeds and actual drop-off dwell durations (seconds).

---

## Stage 8: P3 — Live Streams, Multi-Camera Operations & Scale
**Goal:** Evolve the current local API and dashboard into a live, multi-camera campus system, using archived specifications in `docs/99_ARCHIVE/` as future context.

- ✅ **Local Backend & Persistence:** Implemented FastAPI media upload, processing, analytics, and health endpoints with SQLite storage in [`src/api/main.py`](../../src/api/main.py) and [`src/api/functions.py`](../../src/api/functions.py).
- ✅ **Web Dashboard Foundation:** Implemented the React + Vite dashboard in [`src/web/`](../../src/web/) for traffic and parking views, uploads, media library, charts, and gate recommendations.

---

## Immediate Next Steps
1. Complete [atria-gate-field-counts.csv](../10_DISCOVERY/atria-gate-field-counts.csv) with observed counts and timings.
2. Run [`static_detector.py`](../../src/vision/static_detector.py) on representative gate images; compare results with manual counts and calibrate [`simulator.py`](../../src/analytics/simulator.py).
3. Run `python -m unittest discover -s tests -v`, resolve any failures, and complete team review/merge for the P1 demo.
