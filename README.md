# CampusFlow (`traffic-BYOX`)

CampusFlow is a traffic and parking analysis and decision-support project for the **Atria University Main Gate**, with an initial focus on the **8:00–8:45 AM arrival peak**. It turns still images, prerecorded video, or supplied traffic counts into detection results, congestion estimates, trend information, and suggested gate-management actions.

## The Problem

During the morning arrival period, cars, two-wheelers, drop-off vehicles, and pedestrians share the approach to a constrained gate. A queue can build quickly, and a single snapshot may not show whether traffic is moving steadily or remaining stuck.

The project is intended to make those conditions easier to measure and discuss: provide a consistent picture of vehicle demand and road-space occupancy, show how congestion changes over time, and present repeatable recommendations that staff can review.

CampusFlow is decision support, not an automatic traffic-control system. It does not operate gates, issue fines, identify number plates, or replace on-site observations.

## What Is Implemented

- **Still-image detection:** An OpenCV pipeline processes gate images, annotates detections with the project's class colors, and writes JSON results.
- **Video and parking analysis:** YOLO-based detection and video analysis support traffic counts, vehicle tracking, and parking-space occupancy.
- **Congestion analytics:** Python modules model weighted demand, fixed-viewport density, congestion level, trend, stagnation, queue pressure, and estimated clearance.
- **Gate recommendations and simulation:** Deterministic rules map analytics to suggested actions. The simulator writes CSV, JSON, and PNG reports for built-in scenarios or a detector batch.
- **Local API and dashboard:** FastAPI exposes upload and analysis endpoints backed by SQLite; a React + Vite dashboard provides media, traffic, parking, charts, and recommendations.

The backend processes uploaded media on demand; live RTSP/CCTV ingestion and multi-camera operation are not implemented. Speed and dwell-time estimates still need camera calibration, and model output and recommendations need validation against real Atria field observations. Treat results as estimates, not ground truth.

## How It Works

1. **Provide input:** Use a gate image, a prerecorded video, or traffic counts. The image pipeline accepts JPG/JPEG/PNG (and other formats supported by the detector); the video reader extracts sampled frames from video.
2. **Detect and annotate:** `src/vision/static_detector.py` processes still-image batches. The API's traffic and parking pipelines use the YOLO detector and video analyzer modules.
3. **Build analytics snapshots:** `src/analytics/data_model.py` represents counts and detections as timestamped snapshots.
4. **Estimate congestion and trends:** `src/analytics/congestion_model.py` calculates weighted demand and viewport density, then analyzes change and stagnation across snapshots.
5. **Recommend and present:** `src/analytics/decision_engine.py` produces deterministic action suggestions; `src/analytics/simulator.py` and the dashboard present the results.

## Run It on Windows

Run Python commands from the repository root (`traffic-BYOX`). Install Python 3.11 or newer and Node.js/npm first.

### 1. Install Python dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Run the tests

```powershell
python -m unittest discover -s tests -v
```

Alternatively, if you prefer pytest:

```powershell
python -m pytest tests -v
```

### 3. Run still-image detection

Place JPG/PNG gate images in `data/sample_images/`, then run:

```powershell
python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections
```

To generate synthetic demo frames before detection:

```powershell
python -m src.vision.static_detector --generate-demo --output-dir outputs/detections
```

The output directory contains annotated images, per-image JSON, and `batch_summary.json`. Use `python -m src.vision.static_detector --help` to see all options.

### 4. Extract frames from a video or record from a webcam

```powershell
python -m src.vision.video_reader --video path\to\traffic.mp4 --output-dir outputs/frames --step-seconds 4 --max-frames 10
```

To record from the local webcam instead:

```powershell
python -m src.vision.video_reader --record --record-output outputs\traffic.mp4
```

Use `python -m src.vision.video_reader --help` for all options.

### 5. Run analytics simulations

Run the built-in density-trend scenarios:

```powershell
python -m src.analytics.simulator --use-case all --output-dir outputs/simulation
```

Run the 45-minute peak-window simulation:

```powershell
python -m src.analytics.simulator --output-dir outputs/simulation
```

Run a simulation using the static detector's batch output:

```powershell
python -m src.analytics.simulator --batch-json outputs\detections\batch_summary.json --output-dir outputs\batch_simulation
```

The simulator exports reports and plots. It requires the dependencies in `requirements.txt`, including Matplotlib.

### 6. Start the API and web dashboard

Start the backend in **PowerShell Terminal 1** from the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn src.api.main:app --reload --port 8001
```

Start the web dashboard in **PowerShell Terminal 2**:

```powershell
Set-Location src/web
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The API's interactive documentation is at `http://127.0.0.1:8001/docs`. Use it or the dashboard to upload media and request processing. The default API address is `http://127.0.0.1:8001`.

Build and preview the frontend:

```powershell
# From src/web/
npm run build
npm run preview
```

### Entry-point and supporting modules

The files below are runnable entry points: `src.vision.static_detector`, `src.vision.video_reader`, `src.analytics.simulator`, and the `src.api.main:app` FastAPI application. The remaining Python modules and React components are libraries imported by those entry points; they are not launched individually. See [src/README.md](src/README.md) for a file-by-file source guide.

## Repository File and Folder Index

This tree lists the project's maintained files and the current sample-image assets. Generated environments, dependency installs, caches, Git internals, and uploaded media contents are omitted: `.git/`, `.venv/`, `node_modules/`, `__pycache__/`, and files under `data/uploads/` are local/runtime content. The upload subfolders are created by the API as needed.

```text
traffic-BYOX/
├── .agents/                                      # AI assistant guidance and project-specific helpers
│   ├── agents.md                                 # Repository-level agent instructions
│   ├── memory.md                                 # Project context for AI-assisted work
│   ├── personas/                                 # Specialist role instructions
│   │   ├── math-modeler.md                       # Congestion math specialist
│   │   ├── opencv-expert.md                      # OpenCV and vision specialist
│   │   ├── project-manager.md                    # Planning and coordination specialist
│   │   ├── python-developer.md                   # Python implementation specialist
│   │   ├── repository-guardian.md                # Repository conventions and quality specialist
│   │   ├── requirements-analyst.md               # Requirements specialist
│   │   ├── test-specialist.md                    # Testing specialist
│   │   └── video-analysis.md                     # Video analytics specialist
│   ├── protocol/
│   │   └── plan-first-and-pr.md                  # Plan-first and pull-request workflow
│   ├── skills/
│   │   └── opencv-static-detection/
│   │       └── SKILL.md                          # Static-detection workflow guidance
│   └── .agents/                                  # Nested copy of agent configuration
│       ├── agents.md                             # Nested agent instructions
│       ├── memory.md                             # Nested project memory
│       ├── personas/                             # Nested specialist instructions
│       │   ├── math-modeler.md
│       │   ├── opencv-expert.md
│       │   ├── project-manager.md
│       │   ├── python-developer.md
│       │   ├── repository-guardian.md
│       │   ├── requirements-analyst.md
│       │   ├── test-specialist.md
│       │   └── video-analysis.md
│       ├── protocol/
│       │   └── plan-first-and-pr.md
│       ├── skills/
│       │   └── opencv-static-detection/
│       │       └── SKILL.md
│       └── templates/                            # Reusable project note templates
│           ├── meeting-notes-template.md
│           └── plan-template.md
├── data/                                         # Sample and runtime application data
│   ├── campusflow.db                             # Local SQLite database (runtime data)
│   ├── sample_images/                            # Gate images for demos and detection
│   │   ├── README.md                             # Image input instructions
│   │   ├── atria_gate_sample_01.jpg
│   │   ├── atria_gate_sample_02.jpg
│   │   ├── atria_gate_sample_03.jpg
│   │   ├── atria_gate_sample_04.jpg
│   │   ├── atria_gate_sample_05.jpg
│   │   ├── atria_gate_sample_06.jpg
│   │   ├── atria_gate_sample_07.jpg
│   │   ├── atria_gate_sample_08.jpg
│   │   ├── atria_gate_sample_09.jpg
│   │   └── atria_gate_sample_10.jpg
│   └── uploads/                                  # API-created media storage; content is runtime data
│       ├── images/                               # Uploaded images and annotated output
│       ├── parking/                              # Uploaded parking videos
│       └── traffic/                              # Uploaded traffic videos
├── docs/                                         # Requirements, plans, design, research, and guides
│   ├── 00_INDEX.md                               # Index of docs/ only
│   ├── 05_PROJECT_PLAN/
│   │   └── project-plan.md                       # Milestones, progress, and next steps
│   ├── 10_DISCOVERY/
│   │   ├── DISCOVERY.md                          # Problem discovery and field-observation context
│   │   └── atria-gate-field-counts.csv            # Field-count data template
│   ├── 20_ACTIVE_SPECS/
│   │   └── prd.md                                # Active P1 product requirements
│   ├── 30_ARCHITECTURE/
│   │   ├── CODING_STANDARDS.md                   # Code and review standards
│   │   └── design-doc.md                         # Analytics architecture and math design
│   ├── 40_RESEARCH_AND_BRAINSTORMING/
│   │   ├── phone-video-acquisition.md             # Phone video capture and transfer workflow
│   │   ├── research.md                           # Research and technical notes
│   │   └── sampling-methodology.md                # Image sampling interval methodology
│   ├── 50_SCRATCHPAD/
│   │   ├── feature-upgrades-plan.md               # Feature upgrade notes
│   │   └── issue-3-plan.md                       # Issue-specific implementation plan
│   ├── 99_ARCHIVE/
│   │   ├── PRIORITIZING_REQUIREMENTS-city-scale.md # Archived city-scale prioritization
│   │   └── requirements-city-scale.md             # Deferred city-scale requirements
│   ├── HOW_TO_GUIDE.md                            # Setup, run instructions, and troubleshooting
│   └── PROJECT_REPORT.md                          # Detailed project and architecture report
├── models/
│   └── cascades/
│       └── README.md                             # Optional Haar cascade file instructions
├── notes/
│   └── daily-team-commitment-tracker.md           # Team commitment and progress tracker
├── src/                                          # Application source
│   ├── README.md                                 # Source file guide and module run instructions
│   ├── analytics/
│   │   ├── congestion_model.py                   # Density, congestion, trend, queue, and stagnation math
│   │   ├── data_model.py                         # Snapshot and analytics data structures
│   │   ├── decision_engine.py                    # Deterministic gate-action recommendations
│   │   └── simulator.py                          # CLI scenarios and CSV/JSON/PNG reports
│   ├── api/
│   │   ├── __init__.py                           # Python package marker
│   │   ├── functions.py                          # SQLite, uploads, media processing, and query helpers
│   │   └── main.py                               # FastAPI application and REST endpoints
│   ├── vision/
│   │   ├── parking_analyzer.py                   # Parking-zone occupancy analysis
│   │   ├── static_detector.py                    # Still-image detection and annotation CLI
│   │   ├── tracker.py                            # Persistent video vehicle tracking
│   │   ├── traffic_analyzer.py                   # Traffic image and video analytics
│   │   ├── video_reader.py                       # Video frame extraction and webcam recording CLI
│   │   └── yolo_detector.py                      # YOLO vehicle detection wrapper
│   └── web/                                      # React + Vite frontend
│       ├── README.md                             # Frontend features and local run instructions
│       ├── index.html                            # Browser HTML mount point
│       ├── package-lock.json                     # Locked npm dependency versions
│       ├── package.json                          # Frontend dependencies and npm commands
│       ├── vite.config.js                        # Vite and React plugin configuration
│       └── src/
│           ├── App.css                           # Main dashboard styles
│           ├── App.jsx                           # Dashboard state, navigation, and view composition
│           ├── index.css                         # Global styles
│           ├── main.jsx                          # React browser entry point
│           ├── api/
│           │   └── campusflow.js                 # FastAPI client and API base URL settings
│           ├── components/
│           │   ├── AnnotatedImageCanvas.jsx       # Detection overlays on images
│           │   ├── Charts.jsx                    # Reusable classification and parking charts
│           │   ├── GateDecisionView.jsx          # Recommendations and gate simulation view
│           │   ├── ImageLightboxModal.jsx        # Enlarged image/media preview
│           │   ├── ImageQueueCard.jsx            # Image queue card and processing controls
│           │   ├── OverviewView.jsx              # Summary dashboard view
│           │   ├── ParkingView.jsx               # Parking analytics view
│           │   ├── SettingsModal.jsx             # Dashboard and API settings
│           │   ├── SimulationChart.jsx           # Simulation time-series chart
│           │   ├── TrafficView.jsx               # Traffic analytics view
│           │   ├── UploadPanel.jsx               # Media upload controls
│           │   └── VideoLibraryView.jsx          # Uploaded media library
│           ├── data/
│           │   └── demoData.js                   # Frontend preview/demo dataset
│           └── utils/
│               ├── byoxEngine.js                 # Browser-side congestion and simulation logic
│               ├── formatters.js                 # Shared display formatting helpers
│               └── mediaItems.js                 # Media and analytics normalization helpers
├── tests/
│   ├── README.md                                 # Test suite overview and run instructions
│   ├── TEST_CASES.md                             # Test scenarios and expected behavior
│   ├── test_api_images.py                        # Image API tests
│   ├── test_congestion_model.py                  # Congestion model tests
│   ├── test_data_model_and_trend.py               # Data model and trend tests
│   ├── test_decision.py                          # Decision engine tests
│   ├── test_static_decetor.py                    # Static detector tests (filename as currently present)
│   └── test_vedio_recorder.py                    # Video reader/recorder tests (filename as currently present)
├── .gitignore                                    # Git exclusions for environments, media, and build output
├── requirements.txt                              # Python package requirements
└── README.md                                     # This project overview and complete repository guide
```

### Folder guide

- `.agents/`: repository-specific AI instructions, specialist personas, protocols, skills, and templates. `.agents/.agents/` is a nested copy of much of this configuration.
- `data/`: sample inputs and local runtime database/media.
- `docs/`: project plans, requirements, architecture, research, and usage guides. Open [docs/00_INDEX.md](docs/00_INDEX.md) for the documentation-only index.
- `models/cascades/`: optional Haar cascade XML models. No cascade XML files are currently included.
- `notes/`: team tracking notes.
- `src/`: Python analytics, vision, and API code plus the React web app. See [src/README.md](src/README.md) for per-file descriptions and execution notes.
- `tests/`: automated tests and their scenario matrix.
