# Discovery — CampusFlow (`traffic-BYOX`)

**Target Wedge:** Atria University Main Gate — Morning Peak (8:00–8:45 AM)  
**Updated:** 10 December 2026  

---

## 1. Problem in One Line

Between **8:00 AM and 8:45 AM**, mixed arrivals (cars, motorbikes, scooters, drop-off vehicles, and pedestrians) converge at Atria University's main gate throat, causing sudden queue build-ups on the approach road before gate staff can coordinate lane splits or drop-off diversions.

---

## 2. Locked P1 Scope & Stakeholders

| Stakeholder | Need | P1 Deliverable |
|---|---|---|
| Campus Gate Security / Marshals | Know when drop-off dwell or 2-wheeler surges are blocking the gate | Clear congestion level (`Free Flow` / `Moderate` / `Heavy` / `Severe`) + actionable gate directive |
| Campus Operations / Mentors | Verify congestion math and recommendations without live CCTV hardware | Reproducible single-laptop simulation using prerecorded clips and 10+ static sample frames |

**Explicit P1 Exclusions:** Live RTSP camera streams, physical signal hardware, number-plate reading (ANPR), fines/challans, and multi-campus city routing.

---

## 3. Clip & Sample Image Capture Convention

- **Recording source:** Stationary mobile phone camera (landscape, 1080p, fixed vantage point covering the gate throat and approach buffer).
- **Authorization & privacy:** Record only with campus permission; never commit raw `.mp4`/`.avi` video files to Git (`.gitignore` excludes video binaries) and never store faces or number plates long term.
- **File naming convention (local `data/` folder, untracked):**
  - Videos: `atria_gate_YYYYMMDD_HHMM_clipNN.mp4`
  - Extracted/sample images (10-image baseline set): `atria_gate_YYYYMMDD_sample_NN.jpg` (`NN = 01..10`)

---

## 4. Baseline Campus Field Evidence (To Be Completed On-Site)

> [!IMPORTANT]
> The table below is a structured template for Atria gate field measurements (`atria-gate-field-counts.csv`). Do **not** replace `TBD` values with estimates—fill them in directly from 8:00–8:45 AM observation or manual counts of recorded clips.

See [atria-gate-field-counts.csv](atria-gate-field-counts.csv) for the CSV template:

| Metric | Observation Window | Value | Source |
|---|---|---|---|
| Approach road usable buffer length (m) | Static site check | `TBD` | Gate measurement |
| Effective gate width / active lanes | Static site check | `TBD` | Gate measurement |
| Cars count (8:00–8:45 AM) | 5-min / 15-min bins | `TBD` | Manual count / clip |
| Motorbikes + scooters count | 5-min / 15-min bins | `TBD` | Manual count / clip |
| Pedestrians (`people`) crossing gate | 5-min / 15-min bins | `TBD` | Manual count / clip |
| Average drop-off dwell time (s) | Sampled 10+ drop-offs | `TBD` | Stopwatch / clip |

---

## 5. Key Assumptions & Constraints

- **Hardware:** Runs on a single student laptop (CPU-only Python + OpenCV; no GPU cluster required for P1).
- **Stage 1 CV:** Static image detection (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`) precedes multi-frame tracking.
- **Calibration:** Pixel-to-area occupancy uses a configured road/gate ROI mask per camera angle until full homography calibration is added in P2.
