# Product Requirements Document

## AI-Based Traffic Analysis and Decision-Support System

*Defining what the system must do and why*

| Field | Details |
|---|---|
| **Document** | Product Requirements Document |
| **Project** | AI-Based Traffic Analysis and Decision-Support System |
| **Version** | 1.0 |
| **Status** | Draft for review |
| **Date** | 5 December 2026 |

---

## 1. Purpose of This Document

This Product Requirements Document (PRD) defines the problem, goals, users, scope and requirements of the AI-Based Traffic Analysis and Decision-Support System. It is the reference for what the product must deliver. How the system is built is covered separately in the Design Document.

---

## 2. Problem Statement

### 2.1 Background

High-traffic locations such as stadiums, concert venues, religious places, educational institutions and commercial areas attract a large number of vehicles during peak hours and mass gatherings. Vehicle volumes rise sharply within a short period, while road capacity and parking remain limited. The result is severe congestion.

### 2.2 The Problem

Traffic authorities cannot accurately and promptly determine:

- Where congestion is forming
- How severe the congestion is
- How traffic is distributed across the surrounding roads
- Which alternative routes can take the extra load

As a result, congestion is handled after it has already built up, instead of being managed before it worsens.

### 2.3 Limitations of the Current Approach

| Current Practice | Limitation |
|---|---|
| Manual monitoring | Depends on human observation; slow, error-prone and limited in coverage. |
| Temporary diversions | Reactive decisions taken without supporting data. |
| Separate surveillance systems | Cameras record footage, but it is not analysed or combined into a single view. |
| No historical analysis | Past traffic patterns are not used to anticipate or prevent congestion. |

---

## 3. Product Vision

Turn existing camera footage into a single, live, data-driven picture of traffic conditions. Use that picture to give traffic authorities timely alerts and route recommendations, so they can manage congestion before it builds up instead of after.

---

## 4. Goals and Objectives

| ID | Objective |
|---|---|
| G1 | Automatically detect, track and count vehicles from video feeds. |
| G2 | Measure traffic density and vehicle speed for each monitored road segment. |
| G3 | Identify congestion hotspots and classify their severity in near real time. |
| G4 | Store traffic data and analyse historical patterns, such as peak hours and recurring hotspots. |
| G5 | Recommend alternative routes based on current road conditions. |
| G6 | Present all information on one dashboard for traffic authorities. |

---

## 5. Scope

### 5.1 In Scope

- Processing of live and recorded video from fixed cameras
- Vehicle detection, classification, tracking and counting
- Traffic density and speed estimation
- Congestion hotspot detection, severity levels and alerts
- Storage of traffic metrics and historical trend analysis
- Alternative route recommendation
- Web-based dashboard and reports for traffic authorities
- **P1 Scope — GUI Simulation:** Interactive web-based GUI simulation allowing operators to replay or simulate traffic flows, congestion hotspots, alerts, and route recommendations in the dashboard UI.

### 5.2 Out of Scope

- Automatic control of traffic signals or physical barriers
- Number plate recognition, challan generation or law enforcement
- Navigation apps or direct routing for the public
- Pedestrian and crowd analysis
- Installation of new camera hardware

---

## 6. Target Users and Stakeholders

| User / Stakeholder | Role | Primary Need |
|---|---|---|
| Traffic Control Room Operator | Monitors live conditions | Live view of congestion and instant alerts |
| Traffic Police Officer (Field) | Executes diversions on the ground | Clear, actionable diversion instructions |
| Traffic Manager / Planner | Plans event and peak-hour arrangements | Historical patterns and reports |
| Venue / Event Management | Coordinates with authorities | Expected traffic load and parking pressure |
| System Administrator | Maintains the system | Camera configuration and system health |

---

## 7. User Stories

| ID | As a ... | I want to ... | So that ... |
|---|---|---|---|
| US-01 | Control room operator | See vehicle count, density and speed for each camera zone | I understand current traffic conditions at a glance |
| US-02 | Control room operator | Receive an alert when a road becomes congested | I can respond before the jam spreads |
| US-03 | Control room operator | View congestion hotspots on a map | I know exactly where to focus |
| US-04 | Field officer | Receive a recommended alternative route | I can divert vehicles to less crowded roads |
| US-05 | Traffic manager | View historical peak hours and recurring hotspots | I can plan deployment for future events |
| US-06 | Traffic manager | Export daily and event-wise reports | I can review performance and share findings |
| US-07 | Administrator | Add cameras and mark counting lines and zones | The system measures the correct road areas |

---

## 8. Functional Requirements

Priority levels: **P0** = must have (core analysis and routing pipeline), **P1** = should have (**GUI simulation** and supporting dashboard, multi-camera, reporting, and access-control features), **P2** = nice to have.

### 8.1 Video Input

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | The system shall accept live video streams (RTSP / HTTP) from IP and CCTV cameras. | P0 |
| FR-02 | The system shall accept uploaded recorded video files (MP4, AVI) for offline analysis. | P0 |
| FR-03 | The system shall support several camera feeds at the same time. | P1 |

### 8.2 Vehicle Detection, Tracking and Counting

| ID | Requirement | Priority |
|---|---|---|
| FR-04 | The system shall detect vehicles in each frame and classify them as car, two-wheeler, auto-rickshaw, bus or truck. | P0 |
| FR-05 | The system shall give each vehicle a unique ID and track it across frames. | P0 |
| FR-06 | The system shall count vehicles crossing configurable virtual lines, by direction and vehicle class. | P0 |
| FR-07 | The system shall count vehicles present inside a configurable zone at any moment. | P1 |

### 8.3 Density and Speed Estimation

| ID | Requirement | Priority |
|---|---|---|
| FR-08 | The system shall estimate traffic density for each zone as occupancy percentage and vehicles per unit length. | P0 |
| FR-09 | The system shall estimate the speed of each tracked vehicle in km/h using camera calibration. | P0 |
| FR-10 | The system shall calculate average zone speed and flow rate (vehicles per minute). | P0 |

### 8.4 Congestion Hotspot Detection

| ID | Requirement | Priority |
|---|---|---|
| FR-11 | The system shall compute a Congestion Index for each zone from density and speed. | P0 |
| FR-12 | The system shall classify each zone as Free Flow, Moderate, Heavy or Severe. | P0 |
| FR-13 | The system shall mark a zone as a hotspot when it stays Heavy or Severe beyond a configurable duration. | P0 |
| FR-14 | The system shall raise an alert on the dashboard when a hotspot is detected or becomes worse. | P0 |

### 8.5 Historical Analysis

| ID | Requirement | Priority |
|---|---|---|
| FR-15 | The system shall store aggregated traffic metrics at regular intervals (for example, every minute). | P0 |
| FR-16 | The system shall show trends by hour, day of week and event type. | P1 |
| FR-17 | The system shall identify peak hours and recurring hotspots. | P1 |
| FR-18 | The system shall forecast expected congestion for an upcoming time window. | P2 |

### 8.6 Route Recommendation

| ID | Requirement | Priority |
|---|---|---|
| FR-19 | The system shall model the surrounding road network as a graph of road segments. | P0 |
| FR-20 | The system shall recommend one or more alternative routes that avoid congested segments. | P0 |
| FR-21 | Each recommendation shall show the expected load and estimated travel time of the suggested route. | P1 |

### 8.7 Dashboard and Reporting

| ID | Requirement | Priority |
|---|---|---|
| FR-22 | The dashboard shall display a live map with zones colour-coded by congestion level. | P0 |
| FR-23 | The dashboard shall display live count, density and speed for each camera. | P0 |
| FR-24 | The dashboard shall display active alerts and route recommendations. | P0 |
| FR-25 | The system shall support role-based login (Operator, Manager, Administrator). | P1 |
| FR-26 | The system shall export reports in PDF and CSV formats. | P1 |

---

## 9. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Performance | Process each live stream at 15 frames per second or more on the target GPU hardware. |
| Latency | Show updated metrics on the dashboard within 5 seconds of an event on the road. |
| Accuracy | Vehicle detection precision of 90% or more; counting accuracy of 90% or more; speed error within ±10%. |
| Scalability | Add new cameras without changes to the core system. |
| Availability | System uptime of 99% or more during scheduled events. |
| Security | Authenticated access, role-based permissions and encrypted communication (HTTPS). |
| Privacy | No storage of faces or number plates; only aggregated, anonymous metrics are kept long term. |
| Usability | An operator can understand the dashboard with no more than one hour of training. |
| Maintainability | Modular components that can be updated independently, such as the detection model. |

---

## 10. Success Metrics

| Metric | Target |
|---|---|
| Vehicle counting accuracy (compared with manual count) | 90% or more |
| Hotspot detection rate (compared with ground truth) | 85% or more |
| False alert rate | Below 10% |
| Time from congestion forming to alert | Under 60 seconds |
| Reduction in average clearance time at monitored sites | Measurable reduction compared with the baseline |
| Operator satisfaction (feedback survey) | 4 out of 5 or higher |

---

## 11. Assumptions and Constraints

### 11.1 Assumptions

- Camera feeds are available with a stable network connection.
- Cameras are fixed and have a clear view of the monitored road sections.
- Road network map data is available for the area around the venue.
- Traffic authorities will act on the system's recommendations.

### 11.2 Constraints

•	Detection accuracy may drop at night, in rain or under heavy occlusion.
•	Real-time processing of several streams requires GPU hardware.
•	Speed estimation requires one-time calibration of each camera.
•	Recommendations are limited to the road network that is mapped and monitored.
