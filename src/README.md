# Source Code (`src/`)

## Purpose
Application code for **CampusFlow (`traffic-BYOX`)** P1, scoped to a single-laptop Python pipeline:

| Folder | Role | Status |
|---|---|---|
| `vision/` | Prerecorded video frame extraction (`video_reader.py`) and OpenCV static image detection (`static_detector.py`) | Active P1 |
| `analytics/` | Area-weighted congestion math model (`congestion_model.py`), fast decision engine (`decision_engine.py`), and 8:00–8:45 AM simulator (`simulator.py`) | Active P1 |
| `api/` | Reserved for P2/P3 REST & WebSocket layer | Deferred (P2/P3) |
| `frontend/` | Reserved for P2/P3 web dashboard | Deferred (P2/P3) |
