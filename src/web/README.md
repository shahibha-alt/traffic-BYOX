# CampusFlow Frontend

React + Vite dashboard for the **CampusFlow** Traffic & Parking Analytics backend (`../api/main.py`).

## Features

- **Campus Operations Overview**: Summary KPIs, fleet composition breakdown, parking utilization gauge, and recent recordings table.
- **Video Acquisition & Processing**: Drag-and-drop MP4 upload (`POST /videos/upload`) with category auto-detection or manual override (`traffic` / `parking`), plus one-click processing triggers.
- **Traffic Analytics**: Unique tracked vehicles, incoming/outgoing midline crossing counts, vehicle classification (`cars`, `motorcycles`, `buses`, `trucks`), traffic density, congestion level (`Low`, `Moderate`, `High`), BYOX Type-One gate recommendations, and engine telemetry (`yolo` / `opencv_fallback`).
- **Parking Analytics**: Configurable `total_spaces`, zone grid occupancy visualization, occupied vs. available counts, and occupancy percentage gauge.
- **Gate Sim & BYOX (`traffic-BYOX`)**: Interactive PCU-weighted congestion index evaluator (`people`, `scooters`, `motorbikes`, `cars`), deterministic Type-One gate action engine (`action_code`, `priority`, `summary`, `reasons`), and the 08:00–08:45 AM Atria Main Gate peak-hour queue simulator with batch JSON loading and CSV/JSON export.
- **Demo Preview Mode**: Built-in simulated dataset for previewing all charts and workflows even when no videos are uploaded yet.

## Running Locally

1. Start the FastAPI backend (from the repository root):

   ```powershell
   .\.venv\Scripts\uvicorn.exe src.api.main:app --reload --port 8001
   ```

2. Start the frontend dev server (from `src/web/`):

   ```bash
   npm install
   npm run dev
   ```

3. Open `http://127.0.0.1:5173` in your browser. Use **API Settings** in the top bar if your FastAPI backend runs on a different host/port.
