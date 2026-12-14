# Long-Term Project Memory (`MEMORY.md`)

Cross-session architectural decisions, scope boundaries, and mentor feedback for **CampusFlow (`traffic-BYOX`)**. Always read at session start and update when core decisions change.

## 1. Locked Scope & Pivot Decisions
- **Project Name:** CampusFlow (`traffic-BYOX`)
- **P1 Target Wedge:** Atria University Main Gate morning peak (**8:00–8:45 AM**), single-laptop execution.
- **Picture Samples First (12 Dec 2026):** Use timestamped picture samples only until the core density-to-decision analytics engine works; defer continuous video processing (`30–60 FPS`) to later phases.
- **Sampling Cadence:** Target **~15 timestamped images per minute** (1 image every **3–4 seconds**; specifically `15 images/min = 1 frame every 4 s`). Avoid oversampling.
- **Deferred (P2/P3):** Live RTSP, multi-route inlets/outlets, Redis Streams, TimescaleDB, OSMnx, React/Leaflet, Docker/K8s, ANPR, hardware signal control.

## 2. Core Congestion Model Decisions (12 Dec 2026)
- **No Perspective Distance Estimation:** Do not measure vehicle-to-vehicle or vehicle-to-gate distances; camera perspective distortion makes distance estimation unreliable.
- **Fixed Viewport Density:** A fixed camera viewport represents a known area, so vehicle count (and class-weighted load) per frame directly yields density.
- **Frame-to-Frame Trend:** Compare density across snapshots **5–10 seconds apart** and track trend slopes over a **30 s to 2 min** window (`BUILDING_UP`, `CLEARING`, `CONSTANT`).
- **Constant Density Disambiguation (2–3 Frames):**
  - **Stagnant (`STAGNANT`):** Vehicles remain in the same placements across 2–3 frames with no movement.
  - **Steady Flow (`STEADY_FLOW`):** Density stays constant because inflow ≈ outflow while vehicles keep moving.

## 3. Repository & SDLC Habits
- **Root `AGENTS.md` + `MEMORY.md`:** Root `AGENTS.md` is auto-loaded by coding agents and points to `MEMORY.md` for long-term memory. Subagent personas, protocols, skills, and templates live under `.agents/`.
- **SDLC Build Plan:** Follow [docs/20_ACTIVE_SPECS/BUILD_PLAN.md](docs/20_ACTIVE_SPECS/BUILD_PLAN.md) with explicit stage input/output criteria and automated `unittest`/`pytest` quality gates.
- **Git Workflow:** Never push directly to `Develop` or `main`. Branch `feature/<topic>` or `chore/<topic>` from `Develop`, review across the team, raise a PR, merge, then delete the branch.
- **Privacy & Hygiene:** Never commit secrets, PII, faces/plates, `.mp4`/`.avi` binaries, or model weights (`*.pt`, `*.onnx`).
