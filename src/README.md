# CampusFlow Source Guide

This guide covers the application code under `src/`: Python vision, analytics, and API modules, plus the React + Vite dashboard. Run commands from the repository root unless a step says otherwise.

## Setup

Install the project's Python dependencies and the web dependencies before running the relevant application:

```powershell
# From the repository root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For the web dashboard, install its npm packages from `src/web/`:

```powershell
Set-Location src/web
npm install
```

## Source Layout

```text
src/
├── analytics/
│   ├── congestion_model.py
│   ├── data_model.py
│   ├── decision_engine.py
│   └── simulator.py
├── api/
│   ├── __init__.py
│   ├── functions.py
│   └── main.py
├── vision/
│   ├── parking_analyzer.py
│   ├── static_detector.py
│   ├── tracker.py
│   ├── traffic_analyzer.py
│   ├── video_reader.py
│   └── yolo_detector.py
└── web/
    ├── README.md
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vite.config.js
    └── src/
        ├── App.jsx, App.css, main.jsx, index.css
        ├── api/campusflow.js
        ├── components/
        ├── data/demoData.js
        └── utils/
```

`__pycache__/` and `web/node_modules/` are generated runtime/dependency folders, not source modules; do not run their contents directly.

## Python Modules

### `vision/` — image and video analysis

| File | What it does | How to run or use it |
|---|---|---|
| `vision/static_detector.py` | Detects and annotates gate-scene classes in still images, then saves per-image results and a batch summary. | Runnable CLI from the repository root: `python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections`. Add `--generate-demo` to create synthetic input images first. |
| `vision/video_reader.py` | Extracts sampled frames from a video, or records video from a local webcam. | Runnable CLI: `python -m src.vision.video_reader --video path\to\traffic.mp4 --output-dir outputs/frames --step-seconds 4 --max-frames 10`. For webcam recording, use `python -m src.vision.video_reader --record --record-output outputs\traffic.mp4`. |
| `vision/yolo_detector.py` | Wraps vehicle detection and converts model results into the categories and bounding boxes used by the analyzers. | Imported by the traffic and parking analyzers; not a standalone command. |
| `vision/tracker.py` | Assigns persistent IDs to detected vehicles across frames, using the configured tracker with a centroid-based fallback. | Imported by `traffic_analyzer.py`; not a standalone command. |
| `vision/traffic_analyzer.py` | Analyzes traffic images and videos, aggregating vehicle counts, movement, density, and congestion metrics. | Called by the API in `api/functions.py`; start the API as shown under `api/main.py` and submit media through its endpoints or the web dashboard. |
| `vision/parking_analyzer.py` | Estimates parking occupancy by checking detected vehicles against parking zones. | Called by the API in `api/functions.py`; run through the API or web dashboard rather than directly. |

### `analytics/` — congestion math and decisions

| File | What it does | How to run or use it |
|---|---|---|
| `analytics/data_model.py` | Defines frame snapshots, vehicle placements, density-trend results, and sample use-case data. | Imported by the congestion model and simulator; not a standalone command. |
| `analytics/congestion_model.py` | Computes weighted demand, density, congestion level, trend, stagnation, queue pressure, and clearance estimates. | Imported by the decision engine, simulator, and API; not a standalone command. |
| `analytics/decision_engine.py` | Turns congestion and trend metrics into gate-action recommendations, priorities, and explanations. | Imported by the simulator and API; not a standalone command. |
| `analytics/simulator.py` | Runs built-in congestion scenarios or processes detector batch output; exports reports and plots. | Runnable CLI: `python -m src.analytics.simulator --use-case all --output-dir outputs/simulation`. Use `--batch-json outputs\detections\batch_summary.json` to simulate detector output. Requires the Python dependencies in `requirements.txt`, including Matplotlib. |

### `api/` — FastAPI service and persistence

| File | What it does | How to run or use it |
|---|---|---|
| `api/__init__.py` | Marks `api` as a Python package. | Package support file; no command to run. |
| `api/functions.py` | Implements SQLite setup, upload handling, media processing, and database queries used by the API. | Imported by `main.py`; not a standalone command. |
| `api/main.py` | Defines FastAPI routes for health checks, media upload/listing, processing, and analytics. | Start from the repository root with `uvicorn src.api.main:app --reload --port 8001`. API documentation is available at `http://127.0.0.1:8001/docs`. |

## Web Dashboard Files

The React files are bundled by Vite and run together. Individual JSX components and utility modules are imported by the app; they are not launched as separate processes.

### Web app entry points and configuration

| File | What it does | How to run or use it |
|---|---|---|
| `web/README.md` | Frontend-specific feature summary and local run instructions. | Read for web-app usage; follow the commands in this guide to start the backend as well. |
| `web/index.html` | HTML page into which Vite mounts the React app. | Loaded by Vite; not run directly. |
| `web/package.json` | Declares frontend scripts and dependencies. | From `src/web/`, run `npm run dev`, `npm run build`, or `npm run preview`. |
| `web/package-lock.json` | Locks exact npm dependency versions for repeatable installs. | Used by `npm install`; not run directly. |
| `web/vite.config.js` | Configures the React plugin and local Vite server address/port. | Read automatically by Vite. |
| `web/src/main.jsx` | Browser entry point that mounts `App` and loads global CSS. | Started by `npm run dev`; not run directly. |
| `web/src/App.jsx` | Coordinates dashboard state, navigation, API calls, and top-level views. | Started by `npm run dev`; not run directly. |
| `web/src/App.css` | Styles the main dashboard layout and components. | Imported by `main.jsx`; not run directly. |
| `web/src/index.css` | Provides global styles and base layout rules. | Imported by `main.jsx`; not run directly. |
| `web/src/api/campusflow.js` | Makes requests to the FastAPI backend and stores the configured API base URL. | Imported by dashboard components; configure the API URL in the dashboard settings. |

### `web/src/components/`

| File | What it does | How to run or use it |
|---|---|---|
| `AnnotatedImageCanvas.jsx` | Draws detection boxes and controls the annotated-image view. | Rendered by the traffic/image views in the dashboard. |
| `Charts.jsx` | Provides reusable vehicle-classification and parking-occupancy charts. | Imported by dashboard views. |
| `GateDecisionView.jsx` | Presents congestion recommendations and the gate simulation. | Open the Gate Decision view in the running dashboard. |
| `ImageLightboxModal.jsx` | Shows an enlarged media preview and related image actions. | Opened from dashboard media/image controls. |
| `ImageQueueCard.jsx` | Displays an uploaded image, its analysis state, and available actions. | Rendered in the image queue/library. |
| `OverviewView.jsx` | Shows the operations summary and overview metrics. | Open the Overview view in the running dashboard. |
| `ParkingView.jsx` | Displays parking analytics, occupancy, and available-space information. | Open the Parking view in the running dashboard. |
| `SettingsModal.jsx` | Lets the user configure the backend API connection and dashboard settings. | Open Settings in the running dashboard. |
| `SimulationChart.jsx` | Charts the simulated congestion/queue time series. | Used by the simulation and gate-decision views. |
| `TrafficView.jsx` | Displays traffic analytics, detections, and congestion information. | Open the Traffic view in the running dashboard. |
| `UploadPanel.jsx` | Provides controls for selecting and uploading media. | Used by the video library view. |
| `VideoLibraryView.jsx` | Lists uploaded media and brings together upload and processing controls. | Open the media/video library in the running dashboard. |

### `web/src/data/` and `web/src/utils/`

| File | What it does | How to run or use it |
|---|---|---|
| `web/src/data/demoData.js` | Supplies sample media and analytics data for dashboard demo/preview states. | Imported by `App.jsx`; not a standalone command. |
| `web/src/utils/byoxEngine.js` | Implements browser-side density, queue, decision, and peak-window simulation helpers. | Imported by dashboard views; not a standalone command. |
| `web/src/utils/formatters.js` | Formats timestamps, categories, badges, engine names, and vehicle labels/colors. | Imported by dashboard components. |
| `web/src/utils/mediaItems.js` | Normalizes image/video analytics into a shared format for dashboard lists and charts. | Imported by dashboard views. |

## Run the Applications

Run the backend and web dashboard in separate PowerShell terminals from the repository root.

**Terminal 1 — backend:**

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn src.api.main:app --reload --port 8001
```

**Terminal 2 — web dashboard:**

```powershell
Set-Location src/web
npm run dev
```

Open `http://127.0.0.1:5173`. To create a production web bundle, run `npm run build` from `src/web/`; to preview that bundle locally, run `npm run preview`.
