# Consolidated Requirements – AI Traffic Analysis and Decision-Support System

## Overview

This is the single requirements list for the project. It merges four source documents and ranks every requirement as P0, P1 or P2.

### Priority Definitions

| Priority | Meaning | Delivery Rule |
|---|---|---|
| P0 – Must Have | The system does not work without it. | Required for the first working release. |
| P1 – Should Have | **GUI simulation** & supporting features; the core pipeline runs without it. | Build the interactive web GUI simulation and supporting features after all P0 items work end to end. |
| P2 – Nice to Have | Future scope or extensions. | Build only if time allows. |

### Source Documents

How priorities were set: Where the Product Requirements Document (PRD) gave a priority, it is kept unchanged. Items that appear only in the other documents were ranked by how essential they are to the camera → detection → dashboard pipeline. Items the research document listed as future scope are P2.

| Code | Source Document |
|---|---|
| PRD | Requirements-doc.md – Product Requirements Document v1.0 (FR-xx IDs) |
| PR | PROJECT_REQUIREMENTS.md – modules, APIs and database |
| RS | complete-research.md – research and brainstorming |
| AS | ACTIVE_SPECS.md – problem statement and flowcharts |

Each requirement has a stable ID by area:

- VI – Video and locations
- DT – Detection, tracking and counting
- CG – Density, speed and congestion
- HS – Historical analysis
- RT – Route recommendation
- DB – Dashboard and reports
- AC – Access control
- PK – Parking
- EX – External integration

---

## Decisions to Resolve

The source documents disagree on six points. This document follows the PRD on each one; the team should confirm or change these before building.

| No. | Topic | What the Sources Say | Followed Here | Why It Matters |
|---|---|---|---|---|
| 1 | Traffic Levels | RS: Low / Moderate / High by vehicle count (0–19, 20–40, above 40). PR: Low / Medium / High from density, speed and queues. PRD: Free Flow / Moderate / Heavy / Severe from a Congestion Index. | PRD (4 levels, Congestion Index) | The count thresholds in RS are simpler and need no calibration. They are a fallback if speed estimation slips. |
| 2 | Speed Estimation | RS: Future scope. PRD: P0 (FR-09). | PRD (P0) | Speed in km/h needs camera calibration for every camera. This is the riskiest P0 item. |
| 3 | Counting Method | RS: Vehicles present inside a zone. PR and PRD: Vehicles crossing virtual lines. | Line crossing is P0; zone count is P1 (FR-07) | The two give different numbers: total flow versus current load. |
| 4 | Vehicle Classes | RS and PR: Car, motorcycle, bus, truck. PRD: Car, two-wheeler, auto-rickshaw, bus, truck. | PRD (5 classes) | Standard pretrained YOLO models do not include an auto-rickshaw class. Adding it means training on extra labelled data. |
| 5 | User Roles | PR: Traffic manager and viewer. PRD: Operator, Manager, Administrator. | PRD, with Viewer added as read-only | Decides what the login screens and permissions must handle. |
| 6 | Charts Library | RS: Chart.js or Recharts (in React). PR: Matplotlib or Plotly. | Recharts fits a React dashboard; Matplotlib suits reports generated on the server. | |

---

# P0 – Must Have

**26 requirements.** Together they take a camera feed or video through to live congestion levels, alerts and a recommended route on the dashboard. Low-level upload/CRUD hygiene (file validation, location metadata CRUD, upload status tracking) is treated as baseline engineering hygiene rather than P0 product scope.

## Video Input and Locations

| ID | Requirement | Source |
|---|---|---|
| VI-01 | Accept live video streams (RTSP / HTTP) from IP and CCTV cameras. | PRD FR-01 |
| VI-02 | Accept uploaded recorded video files (MP4, AVI) for offline analysis. | PRD FR-02, PR M1 |
| VI-06 | Let the user pick a stored video to analyse. | PR M1 |
| VI-07 | Let an administrator add cameras and mark each camera's monitoring zones (region of interest) and counting lines. | PRD US-07, PR Add., RS |

## Detection, Tracking and Counting

| ID | Requirement | Source |
|---|---|---|
| DT-01 | Detect vehicles in each frame with YOLO and classify them as car, two-wheeler, auto-rickshaw, bus or truck. | PRD FR-04, PR M2 |
| DT-02 | Draw bounding boxes with confidence scores around detected vehicles. | PR M2, RS |
| DT-03 | Give each vehicle a unique ID and track it across frames with ByteTrack. | PRD FR-05, PR M3 |
| DT-04 | Count vehicles crossing configurable virtual lines, by direction (incoming / outgoing) and vehicle class. | PRD FR-06, PR M3 |
| DT-05 | Count each line crossing only once, even when a vehicle stays in view for many frames. | PR M3, RS |
| DT-06 | Count only vehicles inside the configured zone, not the whole camera image. | RS §12 |
| DT-07 | Produce per-class counts and save a detection summary and an annotated output video. | PR M2 |

## Density, Speed and Congestion

| ID | Requirement | Source |
|---|---|---|
| CG-01 | Estimate density for each zone as occupancy percentage and vehicles per unit length. | PRD FR-08, PR M4 |
| CG-02 | Estimate each tracked vehicle's speed in km/h using camera calibration. | PRD FR-09, PR M4 |
| CG-03 | Calculate average zone speed and flow rate (vehicles per minute). | PRD FR-10, PR M4 |
| CG-04 | Compute a Congestion Index for each zone from density and speed. | PRD FR-11 |
| CG-05 | Classify each zone as Free Flow, Moderate, Heavy or Severe and show it with a colour indicator. | PRD FR-12, PR M4 |
| CG-06 | Mark a zone as a hotspot when it stays Heavy or Severe longer than a configurable duration. | PRD FR-13, PR M4 |
| CG-07 | Raise a dashboard alert when a hotspot appears or gets worse. | PRD FR-14, PR Add. |
| CG-08 | Show "No Data" for a disconnected camera, never a low-traffic level. | RS §8, §12 |

## Historical Data

| ID | Requirement | Source |
|---|---|---|
| HS-01 | Store timestamped, aggregated traffic metrics at a regular interval (for example every minute) in SQLite. | PRD FR-15, PR M7, RS |

## Route Recommendation

| ID | Requirement | Source |
|---|---|---|
| RT-01 | Model the surrounding road network as a graph of road segments and junctions, each with distance, approximate capacity and restrictions. | PRD FR-19, PR M5 |
| RT-02 | Recommend one or more alternative routes that avoid congested segments, using NetworkX. | PRD FR-20, PR M5 |
| RT-03 | Never recommend a route that breaks a road restriction or blocks emergency access. | PR NFR |

## Dashboard

| ID | Requirement | Source |
|---|---|---|
| DB-01 | Show a live map with zones colour-coded by congestion level and hotspots marked. | PRD FR-22, PR M6 |
| DB-02 | Show live count, density and speed for each camera, with its location name and connection status. | PRD FR-23, RS §9 |
| DB-03 | Show active alerts and current route recommendations. | PRD FR-24, PR M6 |

---

# P1 – Should Have

**P1 Scope: GUI Simulation (20 requirements).** P1 covers the interactive web-based GUI simulation (visualizing simulated and recorded traffic feeds, congestion levels, alerts, and route comparisons on the dashboard) alongside multi-camera use, trend analysis, richer route comparison, reports and user accounts.

## Video Input and Counting

| ID | Requirement | Source |
|---|---|---|
| VI-08 | Process several camera feeds at the same time and show all monitored locations in one dashboard. | PRD FR-03, PR Add., RS |
| DT-08 | Count the vehicles present inside a configured zone at any moment (current load). | PRD FR-07, RS |

## Congestion

| ID | Requirement | Source |
|---|---|---|
| CG-09 | Use queue build-up as an extra input when judging congestion. | PR M4 |
| CG-10 | Smooth readings over a short time window so the level does not flicker as vehicles enter and leave the view. | RS §8 |

## Historical Analysis

| ID | Requirement | Source |
|---|---|---|
| HS-02 | Show trends by hour, day of week and event type, and compare different dates and time periods. | PRD FR-16, PR M7 |
| HS-03 | Identify peak traffic hours and recurring hotspots. | PRD FR-17, PR M7 |
| HS-04 | Display historical traffic charts on the dashboard. | PR M6, RS §11 |

## Route Recommendation

| ID | Requirement | Source |
|---|---|---|
| RT-04 | Show the expected load and estimated travel time for each recommended route. | PRD FR-21 |
| RT-05 | Compare and rank routes on congestion, distance and travel time using a configurable scoring system. | PR M5 |
| RT-06 | Flag roads that should not receive more diverted traffic. | PR M5 |
| RT-07 | Explain in plain words why each route is recommended. | PR M5, PR NFR |
| RT-08 | Let traffic managers review and approve a recommendation before it is acted on. | PR M5 |

## Dashboard and Reports

| ID | Requirement | Source |
|---|---|---|
| DB-04 | Show totals: monitored locations, analysed videos, incoming and outgoing counts, and counts by vehicle class. | PR M6 |
| DB-05 | Play the live or uploaded video with the annotated (bounding-box) version alongside. | PR M6, RS §11 |
| DB-06 | Show a side-by-side comparison of alternative routes. | PR M6 |
| DB-07 | Export daily and event-wise reports as PDF and CSV. | PRD FR-26, PRD US-06, PR M7 |

## Access Control

| ID | Requirement | Source |
|---|---|---|
| AC-01 | Provide user login and logout. | PR Add. |
| AC-02 | Support roles: Operator, Manager, Administrator and a read-only Viewer. | PRD FR-25, PR Add. |
| AC-03 | Restrict administrative functions (cameras, zones, road network, users) to administrators. | PR Add. |
| AC-04 | Protect user accounts and uploaded files. | PR NFR, PRD NFR |

---

# P2 – Nice to Have

**7 requirements.** These are extensions for a later version.

| ID | Requirement | Source |
|---|---|---|
| HS-05 | Forecast expected congestion for an upcoming time window from historical patterns. | PRD FR-18, RS §15 |
| PK-01 | Configure parking regions for a location. | PR Add., PR API, AS |
| PK-02 | Detect parking occupancy (free and occupied spaces) and parking-entry queues from video. | PR Add., AS, RS §15 |
| DB-08 | Provide a mobile-friendly version of the web dashboard. | PR Comm. |
| EX-01 | Send traffic alerts to authorities outside the dashboard when a defined high level is reached. | RS §15 |
| EX-02 | Let authorities publish approved recommendations through official traffic channels. | PR Comm. |
| EX-03 | Share traffic information with authorised personnel's existing traffic-management systems. | RS §15 |

---

# Non-Functional Requirements

These apply to every priority level. The numeric targets come from the PRD.

| Category | Requirement | Source |
|---|---|---|
| Performance | Process each live stream at 15 frames per second or more on the target GPU. | PRD |
| Latency | Show updated metrics on the dashboard within 5 seconds of an event on the road. | PRD, RS |
| Accuracy | Detection precision 90% or more; counting accuracy 90% or more; speed error within ±10%. | PRD, PR |
| Calibration | Validate congestion thresholds against real footage for each camera location, since zone size differs per camera. | RS §9, §12 |
| Robustness | Handle invalid videos and camera failures without crashing the backend. | PR, RS |
| Scalability | Add new cameras and locations without changing the core system. | PRD, PR |
| Availability | 99% uptime or more during scheduled events. | PRD |
| Security | Authenticated access, role-based permissions and HTTPS. | PRD, PR |
| Privacy | Store no faces or number plates; keep only aggregated, anonymous metrics long term. Use cameras only with the institution's authorisation. | PRD, RS §12 |
| Usability | An operator can understand the dashboard with no more than one hour of training. | PRD, PR |
| Maintainability | Modular, beginner-friendly code; components such as the detection model can be updated independently. | PRD, PR |

## Success Metrics

| Metric | Target |
|---|---|
| Vehicle Counting Accuracy (against a manual count) | 90% or more |
| Hotspot Detection Rate (against ground truth) | 85% or more |
| False Alert Rate | Below 10% |
| Time from Congestion Forming to Alert | Under 60 seconds |
| Average Clearance Time at Monitored Sites | Measurable reduction against the baseline |
| Operator Satisfaction (feedback survey) | 4 out of 5 or higher |

## Out of Scope

The system will not do the following, at any priority (PRD §5.2):

- Control traffic signals or physical barriers automatically
- Recognise number plates, issue challans or carry out law enforcement
- Provide navigation apps or direct routing for the public
- Analyse pedestrians or crowds
- Install new camera hardware

---

# Technical Reference

The planned APIs and tables cover most P0 needs, but three P0 areas and login have no endpoint or table yet (see Gaps).

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python |
| Video Processing | OpenCV |
| Detection | YOLO |
| Tracking | ByteTrack |
| Data Processing | Pandas |
| Route Calculation | NetworkX |
| Backend | FastAPI (REST over HTTP) |
| Database | SQLite |
| Frontend | React + Vite, JavaScript, CSS |
| Charts | Chart.js / Recharts or Matplotlib / Plotly (see decision 6) |

**Hardware Requirements:**

- A development laptop or desktop
- Webcam, CCTV footage or recorded traffic videos
- An internet connection for datasets and model downloads
- Storage for videos, models and results
- A GPU is optional but needed to reach the 15 fps target

## API Endpoints

| Endpoint | Purpose | Priority |
|---|---|---|
| `POST /locations` | Create a monitored location | Implementation support |
| `GET /locations` | List monitored locations | Implementation support |
| `POST /videos/upload/{location_id}` | Upload a traffic video | P0 |
| `POST /traffic/process/{video_id}` | Run AI analysis on a video | P0 |
| `GET /traffic/summary/{video_id}` | Get traffic analytics | P0 |
| `GET /traffic/hotspots/{video_id}` | Get congestion hotspots | P0 |
| `GET /traffic/history` | Get historical analysis | P0 |
| `POST /roads/configure/{location_id}` | Configure the road network | P0 |
| `POST /routes/recommend/{location_id}` | Generate route recommendations | P0 |
| `GET /routes/summary/{location_id}` | Get route comparisons | P1 |
| `GET /reports/{video_id}` | Get or download reports | P1 |
| `POST /parking/configure/{location_id}` | Configure parking regions | P2 |
| `POST /parking/process/{video_id}` | Analyse parking occupancy | P2 |
| `GET /parking/summary/{video_id}` | Get parking analytics | P2 |

## Database Tables

| Table | Contents | Priority |
|---|---|---|
| `locations` | Monitored locations and their types | Implementation support |
| `videos` | Uploaded videos and processing status | Implementation support |
| `traffic_analytics` | Counts, density, speed estimates and congestion levels | P0 |
| `road_segments` | Roads, distance, capacity and restrictions | P0 |
| `route_recommendations` | Alternative routes, scores and reasons | P0 |
| `users` | User details, login information and roles | P1 |
| `parking_analytics` | Parking occupancy and queue data | P2 |

## Gaps

- **Live Streams (VI-01, P0):** No endpoint to register an RTSP / HTTP camera stream; all planned processing endpoints take a `video_id`.
- **Cameras, Zones and Counting Lines (VI-07, P0):** No endpoint or table to store them.
- **Alerts (CG-07, P0):** No endpoint or table for active alerts.
- **Login and Roles (AC-01, AC-02, P1):** A users table exists but there are no login or logout endpoints.

---