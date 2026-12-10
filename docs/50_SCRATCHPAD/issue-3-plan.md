# Plan: Resolve GitHub Issue #3 & Ship CampusFlow P1 Spine

**Issue:** `https://github.com/shahibha-alt/traffic-BYOX/issues/3`  
**Branch:** `feature/issue-3-campusflow-mvp` (branched from `Develop`)  
**Date:** 10 December 2026  

## Goal
Re-anchor `traffic-BYOX` (CampusFlow) to the locked Atria University 8:00–8:45 AM single-gate P1 wedge, clean up broken assets/docs, integrate Yashwanth's OpenCV capture work, and deliver an executable, tested static-detection + congestion-model + simulation spine for Monday's demo.

## Steps
1. **Archive enterprise/city-scale docs:** Move stadium-scale `requirements.md`, `PRIORITIZING_REQUIREMENTS.md`, and `design-doc.md` to `docs/99_ARCHIVE/`; remove unused `docs/30_ARCHITECTURE/assets/`.
2. **Write locked P1 specs & architecture:** Create `docs/20_ACTIVE_SPECS/prd.md` (with 6 classes + BGR box color table), P1 `docs/30_ARCHITECTURE/design-doc.md` (Mermaid diagram + math model), and populated `docs/40_RESEARCH_AND_BRAINSTORMING/research.md`.
3. **Ground discovery:** Update `docs/10_DISCOVERY/DISCOVERY.md` for Atria gate 8:00–8:45 AM and add `atria-gate-field-counts.csv` template.
4. **Notes, transcript & tracker:** Add today's Wispr Flow mentor transcript (`notes/2026-12-10-mentor-session.md`) and update `notes/daily-team-commitment-tracker.md` with honest statuses + evidence column.
5. **Upgrade `.gemini/` → `.agents/`:** Set up `agents.md`, `memory.md`, `personas/` (narrow specialists), `protocol/`, `skills/`, and `templates/`.
6. **Ship `src/` & `tests/`:** Implement `src/vision/video_reader.py` (Yashwanth's capture/reader refactored), `src/vision/static_detector.py` (10-image static detection + per-class colors), `src/analytics/congestion_model.py`, `src/analytics/decision_engine.py`, `src/analytics/simulator.py`, `requirements.txt`, and `tests/`.
