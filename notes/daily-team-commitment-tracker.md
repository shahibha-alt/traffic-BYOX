# CampusFlow (`traffic-BYOX`) – Daily Team Commitment Tracker

**Purpose:** To record individual work commitments, review their completion status the following day, and maintain an evidence-backed record of team progress.

**Rules:**
- Mark a commitment `✅` **only** when a merged PR, commit SHA, or verified file path exists on `Develop`.
- Status: `✅` Done (verified on `Develop`) · `🟡` In progress · `⬜` Not started

---

## 1. Yashwanth – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Explore and identify reliable ways to capture live data from different sources. | 3-12-26 | ✅ | None | `origin/capture/data` (`README.md`) | Documented phone video acquisition. |
| 3-12-26 | 2 | Research and document the technical approach for connecting cameras to our application. | 4-12-26 | ✅ | None | `origin/capture/data` (`README.md`, `structure/code`) | OpenCV capture prototype recorded. |
| 4-12-26 | 3 | Organize code under `src/`, clean up camera-capture code, read PEP 8, commit coding-standards & how-to docs, and keep meeting notes. | 7-12-26 | 🟡 | None | `src/vision/video_reader.py` (branch `feature/issue-3-campusflow-mvp`) | Pending PR merge into `Develop`. |
| 7-12-26 | 4 | Review Issue #3, add Atria 8:00–8:45 AM sample clip/image baseline, and clean capture integration. | 8-12-26 | 🟡 | None | `docs/10_DISCOVERY/atria-gate-field-counts.csv` (template) | Needs on-site field counts filled in. |
| 10-12-26 | 5 | Complete picture-related tasks (10 timestamped gate sample images + OpenCV static detection output) via PR. | 13-12-26 | 🟡 | Needs 10 real gate images | `src/vision/static_detector.py` (pipeline ready) | Reminded on 12 Dec to complete picture tasks without blocking analytics. |

---

## 2. Thanmayee – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Define problem statement, implementation plan, and documentation structure. | 3-12-26 | ✅ | None | `docs/00_INDEX.md`, `docs/10_DISCOVERY/DISCOVERY.md` | Restructured under `docs/`. |
| 3-12-26 | 2 | Develop system architecture depiction and outline required algorithms. | 4-12-26 | ✅ | None | `docs/30_ARCHITECTURE/design-doc.md` | Updated to fixed-viewport density-trend architecture. |
| 4-12-26 | 3 | Draft new problem statement, elaborate requirements, and improve file structure. | 7-12-26 | ✅ | None | `docs/20_ACTIVE_SPECS/prd.md` | Replaced city-scale specs with Atria P1 PRD. |
| 7-12-26 | 4 | Combine everyone's requirements into clear templates. | 8-12-26 | 🟡 | None | `docs/20_ACTIVE_SPECS/prd.md`, `.agents/templates/` | Consolidated into P1 PRD + templates. |
| 10-12-26 | 5 | Resolve Issue #3 via plan-first Antigravity PR into `Develop` and attach Wispr Flow transcript. | 12-12-26 | 🟡 | None | `notes/2026-12-10-mentor-session.md`, `feature/issue-3-campusflow-mvp` | Ready for PR merge into `Develop`. |
| 12-12-26 | 6 | Move `MEMORY.md` to root, remove `.agents/agents.md`, write SDLC `BUILD_PLAN.md` + `TEST_CASES.md`, and build density-trend + decision analytics model before Monday. | 14-12-26 | 🟡 | None | `MEMORY.md`, `docs/20_ACTIVE_SPECS/BUILD_PLAN.md`, `src/analytics/`, `tests/TEST_CASES.md` | Implemented on `feature/issue-3-campusflow-mvp`; pending PR merge to `Develop`. |

---

## 3. Shahibha – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Prepare and organize project documentation for clarity and completeness. | 3-12-26 | ✅ | None | `docs/README.md`, `README.md` | Lifecycle folder structure live. |
| 3-12-26 | 2 | Define traffic rules and approach for identifying traffic congestion/violations. | 4-12-26 | 🟡 | None | `src/analytics/decision_engine.py` | Scoped to P1 density-trend gate rules. |
| 4-12-26 | 3 | Write research document explaining vehicle counting/density scope and resolve Git issues. | 7-12-26 | 🟡 | None | `docs/40_RESEARCH_AND_BRAINSTORMING/research.md` | Added 15 img/min sampling & oversampling debate. |
| 7-12-26 | 4 | Clean up repository and set up repo for AI CLI agents. | 8-12-26 | 🟡 | None | `MEMORY.md`, `.agents/personas/` | Migrated from `.gemini/` to `.agents/` + root `MEMORY.md`. |
| 10-12-26 | 5 | Review Issue #3 PR, debate image-sampling edge cases, and validate Monday density-trend demo. | 14-12-26 | 🟡 | None | `docs/40_RESEARCH_AND_BRAINSTORMING/research.md` | Next Monday demo target. |

---

**Maintained by:** Thanmayee  
**Project:** CampusFlow (`traffic-BYOX`)  
**Review Frequency:** Daily
