# Product Requirements Document (PRD) — CampusFlow (`traffic-BYOX`)

**Project:** CampusFlow (`traffic-BYOX`)  
**Target Wedge (P1):** Atria University Main Gate Peak-Hour Bottleneck (8:00–8:45 AM)  
**Status:** Active P1 Baseline  
**Date:** 10 December 2026  

---

## 1. Problem Statement & P1 Boundary

During the **8:00–8:45 AM** arrival window at Atria University's main gate, mixed arrival flows (cars, motorbikes, scooters, drop-off vehicles, and pedestrians) converge on a constrained gate throat and approach buffer. Short drop-off dwell spikes and uncoordinated entry rapidly create queues on the approach road.

**P1 Goal:** Build a **single-laptop**, **prerecorded-input** analysis and simulation pipeline that turns sample gate images/clips into object detections, a mathematical congestion index, and fast deterministic diversion/gate-control recommendations.

### P1 In Scope (Locked)
- Prerecorded video clips (`.mp4`, `.avi`) and static sample images (`.jpg`, `.png`) processed locally on one laptop.
- OpenCV static image object detection outputting annotated images with **per-class bounding box colors** and structured JSON detection arrays.
- Target detection classes: **`people`**, **`gates`**, **`roads`**, **`cars`**, **`motorbikes`**, **`scooters`**.
- Mathematical congestion model using object counts, object footprint/size weights, available road/gate area ratio, and queue/dwell simulation.
- Fast deterministic decision recommendation engine ("Type One" rule/scoring logic, no LLM latency in the decision loop) and CLI/plot simulation for the Monday demo.

### Out of Scope for P1 (Deferred to P2 / P3)
- Live RTSP/CCTV camera streaming or HTTP MJPEG camera servers.
- Multi-camera tracking (`ByteTrack`), homography speed calibration, or parking occupancy detection.
- Distributed infrastructure (Redis Streams, PostgreSQL/TimescaleDB, Docker/Kubernetes, React/Leaflet/OSMnx).
- Automated signal hardware control, ANPR / number-plate recognition, or challan generation.

---

## 2. P1 Functional Requirements

| ID | Requirement | Acceptance / Specification Details |
|---|---|---|
| **P1-VI-01** | Prerecorded media ingestion | Read local `.mp4`/`.avi` clips to extract sample frames and accept a folder of static `.jpg`/`.png` images without failing on missing/corrupted files. |
| **P1-DT-01** | Multi-class static detection | Detect or annotate `people`, `gates`, `roads`, `cars`, `motorbikes`, and `scooters` in static images using OpenCV-based detectors and configured scene ROIs. |
| **P1-DT-02** | Per-class bounding box colors | Draw bounding boxes, class labels, and confidence scores using the fixed color map in Section 3 so all generated outputs are consistent. |
| **P1-DT-03** | Structured detection export | Emit a JSON record per image containing image metadata, detected objects (`class`, `bbox`, `confidence`, `area_px`), and per-class counts. |
| **P1-CM-01** | Area-weighted congestion model | Compute effective occupied area from object counts and class/bbox size weights, divide by available road/gate area, and output a normalized Congestion Index (`0.00–1.00`). |
| **P1-CM-02** | Congestion level classification | Map Congestion Index into `Free Flow` (`0.00–0.30`), `Moderate` (`0.31–0.55`), `Heavy` (`0.56–0.75`), `Severe` (`0.76–1.00`), or `No Data` when input is unavailable. |
| **P1-CM-03** | Peak-window queue simulation | Simulate 8:00–8:45 AM queue buildup using arrival rate, gate clearance capacity, and drop-off dwell time. |
| **P1-DE-01** | Decision recommendations | Generate targeted, explainable gate actions (e.g., open secondary lane, divert drop-offs, deploy marshal, hold heavy entry) from congestion & queue thresholds. |

---

## 3. Bounding Box Color Contract (Required for All Vision Code)

All OpenCV visualization outputs must use these exact **BGR** colors (`cv2` convention):

| Class | BGR Tuple | Visual Color |
|---|---|---|
| `people` | `(0, 255, 255)` | Yellow |
| `gates` | `(255, 0, 255)` | Magenta |
| `roads` | `(128, 128, 128)` | Gray |
| `cars` | `(255, 0, 0)` | Blue |
| `motorbikes` | `(0, 165, 255)` | Orange |
| `scooters` | `(0, 255, 0)` | Green |

---

## 4. Prioritized Roadmap After P1

- **P2:** Frame-by-frame object tracking across video clips (object arrays with persistent IDs feeding the congestion model) and calibrated speed/dwell measurement.
- **P3:** Multi-camera dashboard, historical time-series storage, and city/campus road-graph routing (archived enterprise specs live in [docs/99_ARCHIVE/](../99_ARCHIVE/requirements-city-scale.md)).
