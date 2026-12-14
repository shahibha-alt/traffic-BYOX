# AGENTS.md — Team & AI Agent Guidelines

## Project Overview
**CampusFlow (`traffic-BYOX`)** is a single-laptop traffic analysis and decision-support tool scoped to **Atria University's Main Gate (8:00–8:45 AM peak window)**. The core P1 engine converts **timestamped snapshot counts/placements (~15 images/minute, 1 image every 4 s)** into fixed-viewport density, frame-to-frame trends (5–10 s delta over 30 s–2 min), stagnant-vs-steady disambiguation, and fast deterministic gate recommendations.

## Long-Term Memory
- **Always read [MEMORY.md](MEMORY.md) at the start of every session** for locked mentor decisions, sampling constraints, and architectural boundaries.
- Update [MEMORY.md](MEMORY.md) whenever a milestone decision, model formula, or scope boundary changes.

## Source of Truth
- **SDLC Build Plan:** [docs/20_ACTIVE_SPECS/BUILD_PLAN.md](docs/20_ACTIVE_SPECS/BUILD_PLAN.md)
- **Active P1 PRD & Box Color Contract:** [docs/20_ACTIVE_SPECS/prd.md](docs/20_ACTIVE_SPECS/prd.md)
- **P1 System & Density-Trend Design:** [docs/30_ARCHITECTURE/design-doc.md](docs/30_ARCHITECTURE/design-doc.md)
- **Test Case Matrix & Quality Gate:** [tests/TEST_CASES.md](tests/TEST_CASES.md)
- **Master Docs Index:** [docs/00_INDEX.md](docs/00_INDEX.md)
- **Discovery & Field Counts:** [docs/10_DISCOVERY/DISCOVERY.md](docs/10_DISCOVERY/DISCOVERY.md)
- **Research & Sampling Debate:** [docs/40_RESEARCH_AND_BRAINSTORMING/research.md](docs/40_RESEARCH_AND_BRAINSTORMING/research.md)
- **Plans & Scratchpad:** [docs/50_SCRATCHPAD/README.md](docs/50_SCRATCHPAD/README.md)

## Agent Workspace & Personas (`.agents/`)
- Subagent personas, protocols, skills, and templates live under `.agents/` (`personas/`, `protocol/`, `skills/`, `templates/`).
- Pick the narrowest matching persona before each task (`math-modeler.md`, `opencv-expert.md`, `python-developer.md`, `requirements-analyst.md`, `repository-guardian.md`, `test-specialist.md`, `video-analysis.md`, `project-manager.md`).
- **Plan first & SDLC gates:** Write milestone/task plans in `docs/50_SCRATCHPAD/`, review using `>` quote markers, verify entry/exit criteria in `BUILD_PLAN.md`, implement in a fresh session, and run the automated test gate before opening a PR.

## Engineering & Git Rules
1. Keep docs in `docs/`, transcripts/trackers in `notes/`, code in `src/`, and tests in `tests/`.
2. Build and test the core analytics engine (`src/analytics/`) on picture/traffic-number inputs before integrating continuous video processing.
3. Never store faces or number plates, and never commit `.env`, secrets, PII, model weights (`*.pt`, `*.onnx`), or video binaries (`*.mp4`, `*.avi`).
4. **Never push directly to `Develop` or `main`:** Branch `feature/<topic>` or `chore/<topic>` from `Develop`, use conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`), get team review, merge via PR, then delete the branch.
5. **Automated Quality Gate:** All tests in `tests/` must pass (`python -m unittest discover -s tests -v` or `pytest tests -v`) before any PR merges to `Develop`.
