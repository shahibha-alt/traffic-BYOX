# Plan-First & PR Protocol

## 1. Plan-First Antigravity Workflow
1. Ensure you are on a `feature/<topic>` or `chore/<topic>` branch created from up-to-date `Develop`.
2. Paste the task/issue and ask the AI to **plan only**—save the plan in `docs/50_SCRATCHPAD/<topic>-plan.md`.
3. Answer clarifying questions, then review the plan using Markdown `>` blockquotes for corrections.
4. Open a fresh session, point to the reviewed plan, and implement step by step.
5. Act as a sparring partner: ask *why* for critical lines and verify every output with tests.

## 2. PR & Review Checklist
- [ ] Only P1-scoped files touched (or P2/P3 clearly archived).
- [ ] All requirements/box colors match `docs/20_ACTIVE_SPECS/prd.md`.
- [ ] `python -m unittest discover -s tests -v` passes with zero skipped checks.
- [ ] Reviewed by teammates (Yashwanth, Thanmayee, Shahibha) before merging PR into `Develop`.
- [ ] `notes/daily-team-commitment-tracker.md` updated with PR/commit evidence.
