# traffic-BYOX
# CampusFlow (`traffic-BYOX`)

**Atria University Main Gate Congestion Analysis & Simulation System (P1)** — turning timestamped gate snapshots (`~15 images/minute`, every `4 s`) or traffic-number series into fixed-viewport density, frame-to-frame density trends, stagnant-vs-steady disambiguation, and fast deterministic gate-management recommendations.

---

## Project Structure

```text
traffic-BYOX/
├── .agents/
│   ├── personas/                           # Narrow specialist AI personas
│   ├── protocol/                           # Plan-first, SDLC & PR protocols
│   ├── skills/                             # Domain skills (OpenCV static detection)
│   └── templates/                          # Plan & meeting-note templates
├── docs/
│   ├── 00_INDEX.md                         # Master documentation map
│   ├── 10_DISCOVERY/                       # Atria gate discovery & field-count template
│   ├── 20_ACTIVE_SPECS/                    # SDLC BUILD_PLAN.md & P1 PRD (prd.md)
│   ├── 30_ARCHITECTURE/                    # Density-trend math model & use cases
│   ├── 40_RESEARCH_AND_BRAINSTORMING/      # Sampling debate (15 img/min) & OpenCV notes
│   ├── 50_SCRATCHPAD/                      # Plan-first AI plans & '>' review notes
│   └── 99_ARCHIVE/                         # Deferred city/stadium-scale specs
├── notes/
│   ├── daily-team-commitment-tracker.md    # Evidence-backed team commitments
│   ├── 2026-12-10-mentor-session.md        # 10 Dec mentor session transcript
│   └── 2026-12-12-mentor-session.md        # 12 Dec mentor session transcript
├── src/
│   ├── vision/                             # Static OpenCV, YOLO, ByteTrack, traffic & parking analyzers
│   ├── analytics/                          # Data model, density-trend engine, decisions, simulator
│   ├── api/                                # FastAPI REST + SQLite backend
│   ├── frontend/                           # Interactive Streamlit presentation dashboard
│   └── web/                                # React + Vite web dashboard
├── scripts/                                # CLI camera/frame/upload helper scripts
├── data/
│   ├── sample_images/                      # Atria Gate sample JPG frames
│   └── uploads/                            # Uploaded traffic/parking clips (gitignored)
├── tests/
│   ├── TEST_CASES.md                       # SDLC test case matrix & quality gate
│   └── test_*.py                           # Automated unittest / pytest suite
├── AGENTS.md                               # Auto-loaded agent rules & source-of-truth links
├── MEMORY.md                               # Cross-session long-term project memory
├── requirements.txt                        # Python dependencies
└── README.md
```

---

## Quick Start (Single Laptop)

1. **Create and activate a virtual environment (Python 3.11+):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Run the automated quality gate (`unittest` or `pytest`):**
   ```powershell
   python -m unittest discover -s tests -v
   ```
3. **Run the Core Analytics & Congestion Use-Case Simulation (No video required):**
   ```powershell
   python -m src.analytics.simulator --use-case all --output-dir outputs/simulation
   ```
4. **Launch the Interactive Demo Dashboard (Presentation UI):**
   ```powershell
   streamlit run src/frontend/app.py
   ```
5. **Run OpenCV static detection on 10 sample images (Picture Adapter):**
   Place up to 10 `.jpg`/`.png` gate images in `data/sample_images/` (or pass `--generate-demo` for synthetic test frames):
   ```powershell
   python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections
   ```

6. **Run the FastAPI Backend & React Web Dashboard (Video & Parking Analytics):**
   ```powershell
   # Terminal 1: FastAPI backend (port 8001)
   uvicorn src.api.main:app --reload --port 8001

   # Terminal 2: React + Vite web dashboard (port 5173)
   cd src/web
   npm install
   npm run dev
   ```

See [docs/HOW_TO_GUIDE.md](docs/HOW_TO_GUIDE.md) for troubleshooting and input/output details.

---

## Git Workflow

- **Integration branch:** `Develop` (all PRs target `Develop`; `main` holds milestone baselines).
- **No direct commits to `Develop`:** Create a `feature/<topic>` or `chore/<topic>` branch from `Develop`, use conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`), pass the automated test gate, review across the team, merge via PR, and delete the feature branch.
