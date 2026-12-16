# Documentation (`docs/`)

## Purpose
Keeps discovery, active P1 build plan & specs, P1 density-trend architecture, research notes, scratchpads, and archived future-vision docs separated by lifecycle stage. Start at [00_INDEX.md](00_INDEX.md).

## Active P1 Documents
- [00_INDEX.md](00_INDEX.md) — Master documentation index
- [10_DISCOVERY/DISCOVERY.md](10_DISCOVERY/DISCOVERY.md) — Atria gate 8:00–8:45 AM discovery & [field counts template](10_DISCOVERY/atria-gate-field-counts.csv)
- [20_ACTIVE_SPECS/BUILD_PLAN.md](20_ACTIVE_SPECS/BUILD_PLAN.md) — Milestone-based SDLC build plan & quality gate
- [20_ACTIVE_SPECS/prd.md](20_ACTIVE_SPECS/prd.md) — Active P1 PRD, sampling rate, & bounding box color contract
- [30_ARCHITECTURE/design-doc.md](30_ARCHITECTURE/design-doc.md) — P1 density-trend math model, congestion use cases, and decision engine
- [30_ARCHITECTURE/CODING_STANDARDS.md](30_ARCHITECTURE/CODING_STANDARDS.md) — Python PEP 8, safety contracts, and PR quality gate
- [HOW_TO_GUIDE.md](HOW_TO_GUIDE.md) — Installation, CLI/Streamlit commands, and troubleshooting
- [40_RESEARCH_AND_BRAINSTORMING/research.md](40_RESEARCH_AND_BRAINSTORMING/research.md) — Image sampling debate (`15 img/min`), OpenCV, Haar cascades, and Type One notes
- [40_RESEARCH_AND_BRAINSTORMING/phone-video-acquisition.md](40_RESEARCH_AND_BRAINSTORMING/phone-video-acquisition.md) — Phone-based video acquisition & transfer workflow
- [50_SCRATCHPAD/README.md](50_SCRATCHPAD/README.md) — Plan-first AI scratchpad
- `99_ARCHIVE/` — Archived stadium/city-scale specs (not active for P1)

## Review & Preview
- Open any `.md` file in VS Code / Antigravity IDE and press `Ctrl + Shift + V` to verify Mermaid diagrams and tables render cleanly.
- Review changes within the team (and with `.agents/personas/`) via PRs into `Develop`.
