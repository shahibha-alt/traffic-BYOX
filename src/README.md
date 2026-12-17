# Source Code (`src/`)

## Purpose
Application code for **CampusFlow (`traffic-BYOX`)**, combining the P1 static-detection & congestion simulator with the FastAPI backend, YOLO/ByteTrack video analyzers, and React web dashboard:

| Folder | Role | Key Files |
|---|---|---|
| `vision/` | OpenCV static detector (`static_detector.py`), video reader (`video_reader.py`), YOLO detector (`yolo_detector.py`), ByteTrack/centroid tracker (`tracker.py`), traffic & parking analyzers (`traffic_analyzer.py`, `parking_analyzer.py`) | `static_detector.py`, `traffic_analyzer.py`, `parking_analyzer.py` |
| `analytics/` | Area-weighted congestion math model (`congestion_model.py`), decision engine (`decision_engine.py`), and simulator (`simulator.py`) | `congestion_model.py`, `decision_engine.py`, `simulator.py` |
| `api/` | FastAPI REST backend & SQLite persistence (`data/campusflow.db`) for video + image upload/analysis | `main.py`, `functions.py` |
| `frontend/` | Interactive Streamlit P1 presentation dashboard | `app.py`, `presenter.py` |
| `web/` | React + Vite web dashboard for video uploads, traffic, and parking analytics | `package.json`, `src/App.jsx`, `src/api/campusflow.js` |
