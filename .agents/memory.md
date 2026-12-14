# Cross-Session Project Memory (`memory.md`)

## Locked Scope & Decisions
- **Project Name:** CampusFlow (`traffic-BYOX`)
- **P1 Target Wedge:** Atria University Main Gate morning peak (**8:00–8:45 AM**), single-laptop execution, prerecorded clips and static sample images only.
- **P1 CV Scope (10 Dec 2026):** Static image object detection first (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`) with per-class BGR bounding box colors documented in `docs/20_ACTIVE_SPECS/prd.md`. Multi-frame tracking comes in P2.
- **P1 Core Engine:** Area-weighted mathematical congestion model → fast deterministic ("Type One") decision recommendation algorithm → simulation for Monday demo.
- **Deferred (P2/P3):** Live RTSP, Redis Streams, TimescaleDB, OSMnx, React/Leaflet, Docker/K8s, ANPR, hardware signal control.

## Repository Habits
- Always branch from `Develop` (`feature/<topic>` or `chore/<topic>`), never push directly to `Develop`.
- Externalize plans (`docs/50_SCRATCHPAD/`) and Wispr Flow transcripts (`notes/`) in Git.
- Never commit secrets, PII, faces/plates, `.mp4`/`.avi` binaries, or model weights (`*.pt`, `*.onnx`).
