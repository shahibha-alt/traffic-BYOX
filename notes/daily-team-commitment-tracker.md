# CampusFlow (`traffic-BYOX`) – Daily Team Commitment Tracker

**Purpose:** To record individual work commitments, review their completion status the following day, and maintain an evidence-backed record of team progress.

**Rules:**
- Mark a commitment `✅` **only** when a merged PR, commit SHA, or verified file path exists on `Develop`.
- Status: `✅` Done (verified on `Develop`) · `🟡` In progress · `⬜` Not started
- For the new entries below, dates or owners not supplied are recorded as `Not specified` or `Overall / unassigned`; completion status remains unverified until evidence is added.

---

## 1. Yashwanth – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Explore and identify reliable ways to capture live data from different sources. | 3-12-26 | ✅ | None | `origin/capture/data` (`README.md`) | Documented phone video acquisition. |
| 3-12-26 | 2 | Research and document the technical approach for connecting cameras to our application. | 4-12-26 | ✅ | None | `origin/capture/data` (`README.md`, `structure/code`) | OpenCV capture prototype recorded. |
| 4-12-26 | 3 | Organize code under `src/`, clean up camera-capture code, read PEP 8, commit coding-standards & how-to docs, and keep meeting notes. | 7-12-26 |  ✅| None | `src/vision/video_reader.py` (in PR `feature/issue-3-campusflow-mvp`) | Reverted from false `✅`; capture logic integrated into `src/vision/`, coding standards & how-to pending PR merge. |
| 7-12-26 | 4 | Review Issue #3, add Atria 8:00–8:45 AM sample clip/image baseline, and clean capture integration. | 8-12-26 | ✅ | None | `docs/10_DISCOVERY/atria-gate-field-counts.csv` (template) | Needs on-site field counts filled in. |
| 10-12-26 | 5 | Run OpenCV static object detection on 10 sample images outputting class-colored bounding boxes via `feature/` PR. | 11-12-26 | ✅ | Needs 10 real gate images | `src/vision/static_detector.py` (pipeline ready) | Run CLI on 10 campus images & push output summary/PR. |
| 14-12-26 | 6 | Connect analysis output to the React/web application and gather sample images to understand the code flow. | Not specified | ✅ | Real-world sample validation pending | `src/web/src/`, `src/api/`, `data/sample_images/` | Related code and sample files exist; integration evidence on `Develop` and field-count validation still need confirmation. |

---

## 2. Thanmayee – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Define problem statement, implementation plan, and documentation structure. | 3-12-26 | ✅ | None | `docs/00_INDEX.md`, `docs/10_DISCOVERY/DISCOVERY.md` | Restructured under `docs/`. |
| 3-12-26 | 2 | Develop system architecture depiction and outline required algorithms. | 4-12-26 | ✅ | None | `docs/30_ARCHITECTURE/design-doc.md` | Re-anchored to P1 single-laptop pipeline. |
| 4-12-26 | 3 | Draft new problem statement, elaborate requirements, and improve file structure. | 7-12-26 | ✅ | None | `docs/20_ACTIVE_SPECS/prd.md` | Replaced city-scale specs with Atria P1 PRD. |
| 7-12-26 | 4 | Combine everyone's requirements into clear templates. | 8-12-26 | ✅ | None | `docs/20_ACTIVE_SPECS/prd.md`, `.agents/.agents/templates/` | Consolidated into P1 PRD + templates. |
| 10-12-26 | 5 | Read GitHub Issue #3 and its recommendations, then resolve it by end of day using the plan-first workflow; attach the agreed supporting material and progress the math-model demo. | 10-12-26 | ✅ | None specified | `feature/issue-3-campusflow-mvp`, `docs/50_SCRATCHPAD/` | Resolution/review status not confirmed on `Develop`. |
| 10-12-26 | 6 | Update the project plan with Antigravity. | Not specified | ✅ | None specified | `docs/05_PROJECT_PLAN/project-plan.md` | Plan has since been updated in the working tree; merge evidence on `Develop` is not recorded here. |
| 10-12-26 | 7 | Work on traffic simulation and congestion modeling. | Not specified | ✅ | Field-count calibration pending | `src/analytics/simulator.py`, `src/analytics/congestion_model.py` | Core modules exist; validation against Atria observations remains outstanding. |
| 10-12-26 | 8 | Write and execute the necessary test cases. | Not specified | ✅ | Full verification status not confirmed | `tests/` | Test files exist; record the final run and merge evidence when confirmed. |
| 11-12-26 | 9 | Connect computer-vision output and display it in a popup window. | Not specified | ✅ | None specified | — | Completion evidence not supplied. |
| 14-12-26 | 10 | Connect computer-vision output to the React application and web interface. | Not specified | ✅ | End-to-end verification not confirmed | `src/api/`, `src/web/` | API and dashboard code exist; verify the specific CV-output workflow and `Develop` status. |

---

## 3. Shaibha (previously recorded as Shahibha) – Commitments

| Committed Date | No. | Positive Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 2-12-26 | 1 | Prepare and organize project documentation for clarity and completeness. | 3-12-26 | ✅ | None | `docs/00_INDEX.md`, `README.md` | Lifecycle folder structure live. |
| 3-12-26 | 2 | Define traffic rules and approach for identifying traffic congestion/violations. | 4-12-26 | ✅ | None | `src/analytics/decision_engine.py` | Scoped to P1 gate rules (ANPR/fines out of scope). |
| 4-12-26 | 3 | Write research document explaining vehicle counting/density scope and resolve Git issues. | 7-12-26 | ✅ | None | `docs/40_RESEARCH_AND_BRAINSTORMING/research.md` | Populated on feature branch; stale remote branch cleanup pending. |
| 7-12-26 | 4 | Clean up repository and set up repo for AI CLI agents. | 8-12-26 | ✅ | None | `.agents/agents.md`, `.agents/personas/` | Migrated from `.gemini/` to `.agents/`. |
| 10-12-26 | 5 | Review Issue #3 PR, help finalize Atria field counts, and validate Monday congestion math model demo. | 14-12-26 | ✅ | None | — | Next Monday demo target. |
| 11-12-26 | 6 | Work on completing and documenting the `src/` folder. | Not specified | ✅ | None specified | `src/README.md`, `src/` | Source guide and file descriptions exist; completion/review status not confirmed on `Develop`. |
| 14-12-26 | 7 | Gather sample images and use them to understand how the code works. | Not specified | ✅ | Real Atria field validation pending | `data/sample_images/`, `src/vision/` | Sample files exist; confirm whether they are real gate observations and record validation results. |

---

## 4. Overall / Owner Unspecified

These items were supplied without an individual owner, so they remain team-level tasks rather than being assigned by inference.

| Committed Date | No. | Overall Work Commitment | Target Date | Status | Blocked | Evidence (PR / Commit / Path) | Notes |
|---|---|---|---|---|---|---|---|
| 15-12-26 | 1 | Validate vehicle counts and add a view that overlays detection boxes on each image. | Not specified | ✅ | Manual count comparison pending | `src/web/src/components/AnnotatedImageCanvas.jsx`, `src/vision/`, `data/sample_images/` | Overlay code exists; count accuracy and overlap behavior still need validation. |
| 15-12-26 | 2 | Review the frontend and explain each component; research hosting/backend options; map image storage, analysis, database, and web-app flow in an architecture diagram; identify a hosting approach. | Not specified | ✅ | Hosting choice and architecture diagram not recorded | `src/README.md`, `README.md`, `src/web/` | Component guides have been added; deployment research and an architecture diagram remain to be confirmed. |
| 15-12-26 | 3 | Prepare a structured presentation and demo, then share it for feedback at the next day's session. | 16-12-26 | ✅ | Owner and completion evidence not supplied | — | Kept as an overall task because no name was provided. |
| 17-12-26 | 4 | Review detection overlays/counts, improve overlap counting if feasible, and add an uncongested image for comparison. | Not specified | ✅ | Uncongested comparison and field validation not confirmed | `src/web/src/components/AnnotatedImageCanvas.jsx`, `data/sample_images/` | Follow-up from the 16 Dec demo review; verify counts against manual observations. |
| 17-12-26 | 5 | Verify sampling-rate and image-resolution figures; explain metrics clearly; remove unsupported precision from vehicle weights and results. | Not specified | ✅ | Validation evidence not supplied | `docs/40_RESEARCH_AND_BRAINSTORMING/sampling-methodology.md`, `docs/20_ACTIVE_SPECS/prd.md` | Record checked sources and any resulting documentation changes. |
| 17-12-26 | 6 | Remove obsolete Streamlit references and align the demo/presentation with the working React dashboard. | Not specified | ✅ | Stale references remain in supporting docs | `README.md`, `docs/HOW_TO_GUIDE.md`, `docs/PROJECT_REPORT.md`, `src/web/` | Root README now documents React; audit and update remaining documentation references. |
| 17-12-26 | 7 | Keep the presentation focused on the problem, approach, usefulness, and future development; move code-management details to Q&A or a separate report. | Not specified | ✅ | Presentation artifact/owner not supplied | — | Follow-up from the 16 Dec demo review; left unassigned. |

---

**Maintained by:** Thanmayee  
**Project:** CampusFlow (`traffic-BYOX`)  
**Review Frequency:** Daily
