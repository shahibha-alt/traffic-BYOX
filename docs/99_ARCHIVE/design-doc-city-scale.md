# Design Document

## AI-Based Traffic Analysis and Decision-Support System

*Defining how the system is built*

| Field | Details |
|---|---|
| **Document** | Design Document |
| **Project** | AI-Based Traffic Analysis and Decision-Support System |
| **Status** | Draft for review |
| **Date** | 5 December 2026 |

---

## 1. Introduction

### 1.1 Purpose

This Design Document describes the technical design of the AI-Based Traffic Analysis and Decision-Support System. It explains the architecture, components, algorithms, data model, interfaces and deployment that together meet the requirements in the Product Requirements Document (PRD).

### 1.2 Scope

The design covers video ingestion, the computer vision pipeline, traffic analytics, route recommendation, data storage, the backend API and the dashboard. Hardware procurement and camera installation are outside its scope.

### 1.3 Problem Summary

At high-traffic locations, sudden surges in vehicles, limited road capacity and poor traffic distribution cause severe congestion. Current monitoring is manual and fragmented, so authorities lack a unified, data-driven view. This system analyses camera footage automatically to measure traffic, detect congestion hotspots, learn from historical patterns and recommend alternative routes.

---

## 2. Design Goals and Principles

- **Real-time first:** live feeds are processed continuously with low latency.
- **Modular:** each stage (detection, tracking, analytics, routing) is a separate component that can be replaced or upgraded.
- **Scalable:** new cameras are added through configuration, and processing workers scale horizontally.
- **Privacy by design:** only anonymous, aggregated traffic metrics are stored long term.
- **Explainable:** every alert and recommendation shows the measurements behind it.

---

## 3. System Architecture

### 3.1 Architecture Overview

The system has six layers. Video sources feed the Computer Vision Layer, which produces per-vehicle and per-zone measurements. The Analytics Layer turns these into congestion levels and patterns. The Decision Support Layer generates alerts and route recommendations. All results are stored in the Data Storage Layer and delivered to users through the Backend API and Dashboard.

![Figure 1: High-level system architecture](assets/system-architecture.png)

*Figure 1: High-level system architecture*

### 3.2 Layer Responsibilities

| Layer | Responsibility |
|---|---|
| Video Sources | Provide live streams and recorded footage. |
| Computer Vision Layer | Detect, track and count vehicles; estimate density and speed. |
| Analytics Layer | Compute the Congestion Index, detect hotspots, analyse historical trends. |
| Decision Support Layer | Generate alerts and recommend alternative routes. |
| Data Storage Layer | Store configuration, time-series metrics, events and short video clips. |
| API and Presentation Layer | Serve data to the dashboard through REST and WebSocket interfaces. |

---

## 4. Technology Stack

| Area | Technology | Reason |
|---|---|---|
| Programming language | Python 3.11 | Strong ecosystem for AI and computer vision |
| Object detection | YOLOv8 / YOLO11 (Ultralytics) | Fast, accurate, real-time detection |
| Object tracking | ByteTrack (alternative: DeepSORT) | Reliable tracking in dense traffic |
| Video processing | OpenCV, FFmpeg | Stream decoding, frame handling, calibration |
| Deep learning runtime | PyTorch, ONNX Runtime / TensorRT | GPU-accelerated inference |
| Backend API | FastAPI | High-performance async REST and WebSocket |
| Message queue | Redis Streams | Decouples vision workers from analytics |
| Database | PostgreSQL with TimescaleDB | Relational data with efficient time-series storage |
| Cache / live state | Redis | Fast access to current zone metrics |
| Routing | NetworkX, OpenStreetMap (OSMnx) | Road graph modelling and shortest-path search |
| Analytics | Pandas, scikit-learn, Prophet | Trend analysis and forecasting |
| Frontend | React, Leaflet, Chart.js | Interactive map and charts |
| Deployment | Docker, Docker Compose / Kubernetes | Portable and scalable deployment |

---

## 5. Component Design

### 5.1 Video Ingestion Service

- Connects to each camera using RTSP/HTTP, or reads uploaded video files.
- Decodes frames with OpenCV/FFmpeg and samples them at a configurable rate (default 15 FPS).
- Reconnects automatically when a stream drops, and reports camera health.
- Publishes frames, with camera ID and timestamp, to the vision workers.

### 5.2 Vehicle Detection

- A YOLO model, fine-tuned on Indian traffic datasets (for example IDD and UVH-26), detects vehicles in each frame.
- Output classes: car, two-wheeler, auto-rickshaw, bus, truck.
- Detections below a confidence threshold (default 0.4) are discarded; Non-Maximum Suppression removes duplicates.
- Each detection carries a bounding box, class label and confidence score.

### 5.3 Vehicle Tracking

- ByteTrack links detections across frames and assigns each vehicle a persistent track ID.
- A Kalman filter predicts each vehicle's next position, which keeps tracking stable through short occlusions.
- For each track, the system keeps its trajectory (position over time), class and first and last seen time.

### 5.4 Vehicle Counting

- Administrators draw virtual lines and zones (polygons) on each camera view.
- **Line counting:** a vehicle is counted once when its track centre crosses a line. The direction of crossing gives the travel direction.
- **Zone counting:** the number of unique track IDs inside a zone gives the current vehicle count.
- Counts are kept by vehicle class and direction and aggregated every minute.

### 5.5 Density Estimation

Density is calculated for each zone in two ways:

- **Occupancy ratio:** the share of the zone area covered by vehicle bounding boxes, measured in a top-down (bird's-eye) view.
- **Vehicle density:** vehicles per 100 metres of road, using the calibrated road length of the zone.

Vehicles are weighted by Passenger Car Units (PCU), for example two-wheeler 0.5, car 1.0, auto-rickshaw 1.2, bus or truck 3.0, so that mixed traffic is measured fairly.

### 5.6 Speed Estimation

- Each camera is calibrated once by marking four points on the road with known real-world distances.
- A homography matrix maps image pixels to ground positions in metres.
- Vehicle speed = distance travelled on the ground ÷ time between frames, smoothed over a short window.
- Zone speed is the average speed of all vehicles inside the zone; stationary vehicles are included.

### 5.7 Congestion Hotspot Detection

A Congestion Index (CI) between 0 and 1 is calculated for each zone every few seconds:

> **CI = w1 × (Density ÷ Maximum Density) + w2 × (1 − Average Speed ÷ Free-Flow Speed)**

By default w1 = 0.5 and w2 = 0.5. Free-flow speed and maximum density are set for each road segment.

| Congestion Level | CI Range | Description | Map Colour |
|---|---|---|---|
| Free Flow | 0.00 – 0.30 | Vehicles move freely | Green |
| Moderate | 0.31 – 0.55 | Traffic is slowing down | Yellow |
| Heavy | 0.56 – 0.75 | Slow, stop-and-go movement | Orange |
| Severe | 0.76 – 1.00 | Traffic nearly stationary | Red |

A zone is marked as a hotspot when it stays Heavy or Severe for longer than a configurable time (default 2 minutes). This avoids false alerts caused by short stops. An alert is closed when the zone drops below Moderate for the same duration.

### 5.8 Historical Pattern Analysis

- Per-minute metrics are stored in TimescaleDB and rolled up into hourly and daily summaries.
- Analysis covers peak hours, day-of-week trends, event versus normal days and recurring hotspots.
- Forecasting (Prophet or a time-series model) predicts the expected Congestion Index for the next 30 to 120 minutes and for planned events.

### 5.9 Route Recommendation Engine

- The road network around the venue is loaded from OpenStreetMap as a directed graph (junctions are nodes, road segments are edges).
- Monitored zones are mapped to graph edges.
- Each edge has a dynamic cost:

  > **Cost = Base Travel Time × (1 + α × CI)**

  where α (default 2) controls how strongly congestion is penalised.
- For unmonitored edges, the expected CI from historical data is used.
- Shortest paths are found with Dijkstra's or the A* algorithm. The top alternative routes that avoid hotspots are returned, with expected travel time and load.
- Routes are recalculated whenever a hotspot is opened or closed.

### 5.10 Alert Service

- Generates alerts for new hotspots, worsening congestion, camera failure and forecast congestion.
- Alerts have a severity level, location, supporting metrics and a suggested action.
- Delivered instantly to the dashboard through WebSocket.

---

## 6. Data Flow

| Step | Process | Output |
|---|---|---|
| 1 | Ingestion service reads a frame from the camera | Frame + camera ID + timestamp |
| 2 | Detection model finds vehicles in the frame | Bounding boxes, classes, confidence |
| 3 | Tracker links detections to existing tracks | Track IDs and trajectories |
| 4 | Counting, density and speed modules process tracks | Zone metrics |
| 5 | Metrics are published to Redis Streams | Live metric events |
| 6 | Analytics computes CI and checks hotspot rules | Congestion level, hotspot events |
| 7 | Route engine updates edge costs and routes | Route recommendations |
| 8 | Results are stored and sent to the dashboard | Live dashboard update |

---

## 7. Data Model

| Table | Key Fields | Purpose |
|---|---|---|
| `cameras` | camera_id, name, stream_url, location (lat, lng), status, calibration_matrix | Camera configuration and health |
| `zones` | zone_id, camera_id, polygon, road_length_m, free_flow_speed, max_density, edge_id | Monitored road areas |
| `count_lines` | line_id, camera_id, coordinates, direction_label | Virtual counting lines |
| `zone_metrics` (time-series) | time, zone_id, vehicle_count, pcu_count, density, avg_speed, flow_rate, ci, level | Per-minute traffic measurements |
| `line_counts` (time-series) | time, line_id, vehicle_class, direction, count | Per-minute crossing counts |
| `congestion_events` | event_id, zone_id, start_time, end_time, peak_ci, max_level | Hotspot history |
| `alerts` | alert_id, type, severity, zone_id, message, created_at, status | Alerts for operators |
| `route_recommendations` | rec_id, event_id, origin, destination, path, est_time, created_at | Suggested alternative routes |
| `users` | user_id, name, role, password_hash | Access control |

Individual vehicle tracks are kept only in memory and short-term storage (default 24 hours) for debugging. Only aggregated metrics are kept long term.

---

## 8. API Design

The backend exposes a REST API for data and configuration, and a WebSocket channel for live updates. All endpoints need a JWT token.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login` | Authenticate the user and return a token |
| GET | `/api/cameras` | List cameras and their status |
| POST | `/api/cameras` | Register a new camera |
| PUT | `/api/cameras/{id}/zones` | Configure zones and counting lines |
| POST | `/api/videos/upload` | Upload recorded video for analysis |
| GET | `/api/metrics/live` | Current metrics for all zones |
| GET | `/api/metrics/history` | Historical metrics (filter by zone and time range) |
| GET | `/api/hotspots` | Active and past congestion hotspots |
| GET | `/api/alerts` | List alerts |
| PATCH | `/api/alerts/{id}` | Acknowledge or resolve an alert |
| GET | `/api/routes/recommend` | Alternative routes between an origin and a destination |
| GET | `/api/analytics/patterns` | Peak hours and recurring hotspots |
| GET | `/api/reports/export` | Export a report as PDF or CSV |
| WS | `/ws/live` | Push live metrics, alerts and route updates |

---

## 9. Dashboard Design

| Screen | Contents |
|---|---|
| Live Overview | Map with colour-coded zones, summary cards (total vehicles, average speed, active hotspots) and an alert panel. |
| Camera View | Live video with detection boxes, track IDs, counting lines and zone metrics. |
| Hotspots and Routes | Active hotspots, their severity and duration, and recommended alternative routes drawn on the map. |
| Analytics | Charts of traffic volume, speed and CI over time; peak-hour heatmap; forecasts. |
| Reports | Daily and event-wise summaries, exportable as PDF or CSV. |
| Administration | Camera setup, zone and line drawing, calibration, users and thresholds. |

---

## 10. Deployment Architecture

- **Edge or on-site server (GPU):** runs the ingestion and vision workers close to the cameras, to reduce bandwidth.
- **Central server:** runs the analytics, routing, API, database and dashboard.
- **Containers:** every service is packaged with Docker; Docker Compose for a pilot and Kubernetes for city-scale use.
- **Recommended GPU:** one NVIDIA GPU (for example RTX 4070 or T4) handles about 4 to 8 streams at 15 FPS with an optimised model.

---

## 11. Performance and Scalability

- Models are exported to ONNX/TensorRT and use half-precision (FP16) inference for speed.
- Frames from several cameras are batched together on the GPU.
- Vision workers are stateless per camera, so more workers can be added as cameras increase.
- Redis Streams buffers bursts of data so that slow consumers do not block the vision pipeline.
- TimescaleDB compression and retention policies keep storage growth under control.

---

## 12. Security and Privacy

- JWT-based authentication and role-based access control (Operator, Manager, Administrator).
- HTTPS/TLS for all communication; camera credentials stored encrypted.
- No face recognition or number plate reading; vehicles are identified only by temporary track IDs.
- Raw video is not stored by default; short clips are saved only for flagged events and deleted automatically.
- Audit logs of user logins and configuration changes.

---

## 13. Reliability and Error Handling

| Failure | Handling |
|---|---|
| Camera stream lost | Automatic retry with back-off; camera marked offline; alert raised. |
| Low detection confidence (night, rain) | Metrics flagged as low confidence on the dashboard. |
| Vision worker crash | Container restarts automatically; the stream is reassigned. |
| Database unavailable | Metrics buffered in Redis and written once the database is back. |
| Missing map data for a road | Route engine falls back to historical or default travel times. |

---

## 14. Testing Strategy

| Test Type | Approach |
|---|---|
| Model evaluation | Precision, recall and mAP on a labelled test set of local traffic video. |
| Counting accuracy | Compare system counts with manual counts on sample videos. |
| Speed accuracy | Compare with vehicles driven at known speeds or GPS data. |
| Hotspot detection | Compare detected hotspots with operator-labelled congestion periods. |
| Unit and integration tests | Automated tests for each service and API endpoint (pytest). |
| Load testing | Simulate multiple concurrent streams and dashboard users. |
| User acceptance testing | Pilot with traffic control room operators. |

---

## 15. Future Enhancements

- Integration with adaptive traffic signal control
- Parking occupancy detection and guidance
- Public alerts through navigation apps and variable message signs
- Drone-based monitoring for large events
- Incident detection, such as breakdowns, accidents and wrong-way driving
