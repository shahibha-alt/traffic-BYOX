# Mentor Session Notes & Transcript — 12 December 2026

**Date:** 12 December 2026  
**Mentors:** Prasanna Neelavar, Hemanth Sethuram  
**Focus:** Density-Trend Model Pivot, 15 Images/Min Sampling, SDLC Build Plan & Root `MEMORY.md`  

---

## Session Summary

- **Simpler Density-Trend Model (Instead of Perspective Distance):**
  - Prasanna Neelavar noted measuring vehicle-to-vehicle or gate distances is unreliable due to camera perspective.
  - Use a **fixed viewport** (known area) so vehicle count per frame yields **density**; apply density thresholds to flag congestion.
  - Compare density between frames **5–10 seconds apart** and track trends over **30 seconds to 2 minutes** (`BUILDING_UP` vs `CLEARING` vs constant).
  - Disambiguate constant density across **2–3 frames**: stationary vehicles across 2–3 frames = **stagnant**, vs moving vehicles with equal inflow/outflow = **steady flow**.
- **Sampling Rate & Requirements Feedback:**
  - Hemanth Sethuram advised **timestamped snapshots at fixed intervals** (~15 images/minute, every 3–4 s) instead of 30–60 FPS video, preventing oversampling defects and wasted storage.
  - Feed sampling constraints directly into `prd.md` and debate oversampling/edge cases in `research.md`.
- **Repo Structure (`.agents/`, `AGENTS.md`, `MEMORY.md`):**
  - Remove redundant lowercase `.agents/agents.md` (only root `AGENTS.md` is auto-loaded; subagents follow `.agents/`).
  - Move `.agents/memory.md` to root `MEMORY.md` and have `AGENTS.md` reference it for long-term cross-session memory.
  - Merge `.agents` and Issue #3 work into `Develop` via PR—never manual copy-paste.
- **SDLC Build Plan & Test-First Core Analytics:**
  - Add a **milestone-based SDLC build plan** (`docs/20_ACTIVE_SPECS/BUILD_PLAN.md`) with branch/rules, executive summary, architecture, SDLC stage input/output criteria, phased milestones (data model → density analysis → congestion detection → plots → simulation → decision support → picture detection adapter), and an automated quality gate (`unittest` / `pytest`).
  - Use picture samples and traffic-number test cases first; pause continuous video processing until the core analytics model is demonstrated before next Monday.
  - Don't block on absent teammates—coordinate picture tasks with the teammate owning them and keep moving with AI as a team partner.
