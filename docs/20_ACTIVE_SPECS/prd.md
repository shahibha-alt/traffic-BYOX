# Product Requirements Document (PRD) — CampusFlow (`traffic-BYOX`)

**Project:** CampusFlow (`traffic-BYOX`)  
**Target Wedge (P1):** Atria University Main Gate Peak-Hour Bottleneck (8:00–8:45 AM)  
**Build Plan:** [BUILD_PLAN.md](BUILD_PLAN.md)  
**Status:** Active P1 Baseline (Updated with 12 Dec 2026 Sampling & Density-Trend Rules)  
**Date:** 12 December 2026  

---

## 1. Problem Statement & P1 Boundary

During the **8:00–8:45 AM** arrival window at Atria University's main gate, mixed arrival flows (cars, motorbikes, scooters, and pedestrians) converge on a fixed gate viewport. Instead of measuring perspective-distorted distances or storing continuous 30–60 FPS video, CampusFlow samples **timestamped static snapshots (~15 images per minute)** to measure fixed-viewport density, track short-term density trends, detect stagnant gridlock, and emit fast gate recommendations.

### P1 In Scope (Locked)
- **Picture-first sampling:** Timestamped static images (`.jpg`, `.png`) at **~15 images/minute** (`1 frame every 4 seconds`, or `3–4 s` configurable interval), plus pure traffic-number test/simulation inputs.
- **Core analytics engine first:** Fixed-viewport density, frame-to-frame delta (5–10 s apart), rolling trend (30 s–2 min window), stagnant-vs-steady disambiguation (2–3 frames), and fast deterministic decision support.
- **OpenCV static image detection:** Target classes **`people`**, **`gates`**, **`roads`**, **`cars`**, **`motorbikes`**, **`scooters`** outputting annotated images with **per-class BGR bounding box colors** and `FrameSnapshot`-compatible JSON.

### Out of Scope for P1 (Deferred to P2 / P3)
- Continuous 30–60 FPS video processing (held until the core picture-to-decision analytics engine passes demo validation).
- Perspective-based vehicle-to-vehicle or vehicle-to-gate distance measurement.
- Multi-route inlets/outlets graph routing, live RTSP CCTV feeds, Redis Streams, TimescaleDB, React/Leaflet, Docker/K8s, ANPR, and hardware signal control.

---

## 2. P1 Functional & Real-World Sampling Requirements

| ID | Requirement | Acceptance / Specification Details |
|---|---|---|
| **P1-SM-01** | Fixed snapshot sampling cadence | Default sampling rate is **15 images/minute** (`4.0 s` interval, configurable `3–4 s`); reject continuous 30–60 FPS processing in P1 to avoid oversampling defects and wasted storage. |
| **P1-DM-01** | Timestamped snapshot data model | Represent each input frame (from traffic numbers or picture detections) as a timestamped `FrameSnapshot` containing fixed viewport area, per-class counts, and normalized vehicle placements. |
| **P1-CM-01** | Fixed-viewport density | Compute density directly from vehicle counts and class weights over the fixed camera viewport area (`No Data` if viewport area `<= 0` or input is missing). |
| **P1-CM-02** | Density threshold classification | Map normalized density index into `Free Flow` (`0.00–0.30`), `Moderate` (`0.31–0.55`), `Heavy` (`0.56–0.75`), `Severe` (`0.76–1.00`), or `No Data`. |
| **P1-CM-03** | Frame-to-frame density trend | Compare density between frames **5–10 seconds apart** and track rolling slope over a **30 s–2 min** window to detect `BUILDING_UP` vs. `CLEARING` vs. constant density. |
| **P1-CM-04** | Constant-density disambiguation | Inspect vehicle placements across **2–3 consecutive frames**: classify unchanging placements as **`STAGNANT`** (gridlocked) and moving placements with constant density as **`STEADY_FLOW`** (inflow ≈ outflow). |
| **P1-DE-01** | Trend-aware decision support | Emit fast deterministic (`< 1 ms`) gate recommendations keyed to density level, trend state, stagnation ratio, and dominant vehicle class. |
| **P1-DT-01** | Multi-class static picture detection | Detect or annotate `people`, `gates`, `roads`, `cars`, `motorbikes`, and `scooters` in sample images using OpenCV and export `FrameSnapshot`-ready JSON. |
| **P1-DT-02** | Per-class bounding box colors | Draw bounding boxes, labels, and confidence scores using the exact BGR color contract in Section 3. |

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
