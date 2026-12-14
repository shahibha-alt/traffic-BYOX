# CampusFlow (`traffic-BYOX`) — Stage-by-Stage Project Plan

**Target Wedge (P1):** Atria University Main Gate Peak-Hour Bottleneck (8:00–8:45 AM)  
**Date:** 14 December 2026  
**Status Legend:** `✅` Done · `🟡` In Progress / Ready for Data · `⬜` Not Started

---

## Stage 1: Problem Discovery & Documentation Foundation
**Goal:** Define the exact real-world bottleneck, organize the documentation lifecycle, and gather baseline field data.

- ✅ **Problem Framing & Lifecycle Structure:** Organized documentation under `docs/` with [00_INDEX.md](../00_INDEX.md), [DISCOVERY.md](../10_DISCOVERY/DISCOVERY.md), and [research.md](../40_RESEARCH_AND_BRAINSTORMING/research.md).
- 🟡 **Field Observation Data:** Record 8:00–8:45 AM peak-hour counts (cars, motorbikes, scooters, pedestrians, drop-off dwell times) at Atria University's main gate in [atria-gate-field-counts.csv](../10_DISCOVERY/atria-gate-field-counts.csv). *(Template ready; needs on-site counts filled in.)*

---

## Stage 2: Requirements, System Architecture & Math Design
**Goal:** Lock the P1 single-laptop scope, define contracts, and design the congestion math before writing production code.

- ✅ **Product Requirements (PRD):** Locked P1 scope (prerecorded `.mp4`/`.avi` and `.jpg`/`.png`, 6 target classes: `people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`, and the fixed BGR bounding-box color contract) in [prd.md](../20_ACTIVE_SPECS/prd.md).
- ✅ **Architecture & Mathematical Model:** Designed the 5-step pipeline, area-weighted Congestion Index (`CI ∈ [0.0, 1.0]`), congestion levels (`Free Flow` to `Severe` + `No Data`), and deterministic "Type One" decision rules in [design-doc.md](../30_ARCHITECTURE/design-doc.md).
- ✅ **Deferred Scope Archival:** Isolated city/stadium-scale specs in [requirements-city-scale.md](../99_ARCHIVE/requirements-city-scale.md) and [design-doc-city-scale.md](../99_ARCHIVE/design-doc-city-scale.md) so P1 stays focused.

---

## Stage 3: Repository Governance, Git Workflow & AI Setup
**Goal:** Establish clean branching, team accountability, and plan-first AI workflows.

- ✅ **Agent & Repo Setup:** Configured `.agents/` (personas, skills, templates, memory), [README.md](../../README.md), [AGENTS.md](../../AGENTS.md), and [daily-team-commitment-tracker.md](../../notes/daily-team-commitment-tracker.md).
- 🟡 **Branching & PR Discipline:** Develop on `feature/*` branches off `Develop`, log plans in `docs/50_SCRATCHPAD/` (e.g., [issue-3-plan.md](../50_SCRATCHPAD/issue-3-plan.md)), and merge via team-reviewed PRs into `Develop`. *(PR `feature/issue-3-campusflow-mvp` pending review & merge into `Develop`.)*

---

## Stage 4: P1 Media Ingestion & Static Computer Vision
**Goal:** Turn prerecorded clips and sample gate images into annotated images and structured JSON detections.

- ✅ **Frame Extraction:** Implemented sampled frame extraction from `.mp4`/`.avi` clips in [`src/vision/video_reader.py`](../../src/vision/video_reader.py).
- ✅ **Static Object Detection:** Implemented multi-class detection/annotation with the exact PRD BGR colors and per-image JSON output (`detections`, `counts_by_class`, `occupied_area_px`, `available_road_area_px`) in [`src/vision/static_detector.py`](../../src/vision/static_detector.py).
- 🟡 **Real Gate Image Run:** Place 10 real Atria gate `.jpg`/`.png` images into [`data/sample_images/`](../../data/sample_images/README.md) and run `static_detector.py` to generate real `outputs/detections/` artifacts.

---

### Stage 5: P1 Congestion Model, Decision Engine & Simulation
**Goal:** Convert detection counts/areas into a Congestion Index, fast gate-control actions, and an 8:00–8:45 AM simulation.

- ✅ **Congestion Model:** Implemented area-weighted demand, queue-pressure ratio, `CI`, and severity level classification in [`src/analytics/congestion_model.py`](../../src/analytics/congestion_model.py).
- ✅ **Decision Engine:** Implemented deterministic rules mapping `CI`, dominant class, and queue growth to gate actions (e.g., `ENFORCE_15S_DROP_OFF_MARSHAL`, `OPEN_DEDICATED_2W_LANE`, `DIVERT_DROP_OFF_BEFORE_GATE`) in [`src/analytics/decision_engine.py`](../../src/analytics/decision_engine.py).
- 🟡 **Peak-Window Simulator:** Implemented 45 one-minute interval simulation (8:00–8:45 AM) in [`src/analytics/simulator.py`](../../src/analytics/simulator.py), producing `outputs/simulation/simulation_plot.png`, `simulation_report.csv`, and `simulation_summary.json`. *(Baseline outputs generated; needs calibration & validation against real Atria field counts.)*

---

## Stage 6: P1 Verification, PR Merge & Demo Delivery
**Goal:** Verify all modules with automated tests, land the code on `Develop`, and deliver the P1 demo.

- 🟡 **Automated Testing:** Run and pass all unit/integration tests under `tests/` (`python -m unittest discover -s tests -v`).
- ⬜ **PR Review & Merge:** Cross-review `feature/issue-3-campusflow-mvp` across the team, merge into `Develop`, update [daily-team-commitment-tracker.md](../../notes/daily-team-commitment-tracker.md), and tag a milestone baseline on `main`.
- ⬜ **P1 Demo:** Present the 10-image detection outputs and 8:00–8:45 AM mathematical simulation & decision recommendations.

---

## Stage 7: P2 — Video Object Tracking & Calibrated Flow Metrics
**Goal:** Upgrade from static image snapshots to continuous video understanding across frames.

- ⬜ **Multi-Frame Object Tracking:** Replace per-image counts with frame-by-frame object tracking (persistent object IDs across frames, e.g., ByteTrack/SORT).
- ⬜ **Speed & Dwell Calibration:** Add ROI homography / perspective calibration to measure real-world vehicle speeds and actual drop-off dwell durations (seconds).
- ⬜ **Live Analytics Integration:** Feed tracked object arrays and measured dwell times directly into `congestion_model.py` and `decision_engine.py`.

---

## Stage 8: P3 — Backend API, Live Streams, Dashboard & Scale
**Goal:** Move from a single-laptop CLI tool to a live, multi-camera campus/city system (referencing archived specs in `docs/99_ARCHIVE/`).

- ⬜ **Backend API (`src/api/`):** Build REST/WebSocket endpoints (e.g., FastAPI) serving live `CI`, camera health, and decision alerts.
- ⬜ **Frontend Dashboard (`src/frontend/`):** Build an operator UI showing annotated camera feeds, real-time congestion gauges, historical charts, and actionable marshal/gate alerts.
- ⬜ **Live Ingestion & Persistence:** Connect live RTSP/CCTV streams, store time-series metrics in a database (e.g., PostgreSQL/TimescaleDB), and expand to multi-gate/road-graph routing and containerized deployment.

---

## Immediate Next Steps
1. Add 10 real Atria gate images to `data/sample_images/` and fill in [atria-gate-field-counts.csv](../10_DISCOVERY/atria-gate-field-counts.csv).
2. Run `src/vision/static_detector.py` on those 10 images and calibrate `src/analytics/simulator.py` against the field counts.
3. Run `python -m unittest discover -s tests -v`, review and merge `feature/issue-3-campusflow-mvp` into `Develop`, and present the P1 demo.
