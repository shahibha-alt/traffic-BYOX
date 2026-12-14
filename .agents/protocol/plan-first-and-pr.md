# Plan-First, SDLC & PR Protocol

## 1. Session Startup
1. Root `AGENTS.md` is loaded automatically; read `MEMORY.md` and `docs/20_ACTIVE_SPECS/BUILD_PLAN.md` immediately.
2. Verify which SDLC stage and milestone (`M1`–`M6`) the task belongs to, along with its entry and exit criteria.

## 2. Plan-First Antigravity Workflow
1. Ensure you are on a `feature/<topic>` or `chore/<topic>` branch created from up-to-date `Develop`.
2. Paste the task/issue and ask the AI to **plan only**—save the plan in `docs/50_SCRATCHPAD/<topic>-plan.md`.
3. Answer clarifying questions, then review the plan using Markdown `>` blockquotes for corrections.
4. Open a fresh session, point to the reviewed plan, and implement step by step.
5. Act as a sparring partner: ask *why* for critical lines and verify every output with automated tests.

## 3. PR & Automated Quality Gate Checklist
- [ ] Scope matches `MEMORY.md` (picture samples + density-trend model; no perspective distance hacks).
- [ ] SDLC stage input/output criteria in `docs/20_ACTIVE_SPECS/BUILD_PLAN.md` are satisfied.
- [ ] `python -m unittest discover -s tests -v` (or `pytest tests -v`) passes with zero failures or skipped assertions.
- [ ] `tests/TEST_CASES.md` and `MEMORY.md` updated if behavior or scope changed.
- [ ] Merged into `Develop` via PR (never direct push or manual copy-paste).
