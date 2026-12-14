# `.agents/` Workspace Guide — CampusFlow (`traffic-BYOX`)

Harness-agnostic AI agent workspace following the repository protocol.

## Layout
- `agents.md` — Entry point and persona selection rules
- `memory.md` — Cross-session decisions, scope boundaries, and active constraints
- `personas/` — Narrow specialist personas (always pick/define the right expert before each task)
- `protocol/` — Plan-first workflow, `>` quote review rules, and Git PR workflow
- `skills/` — Reusable domain skills (e.g., OpenCV static detection)
- `templates/` — Templates for plans and meeting notes

## How to Use Before Any Task
1. Read `memory.md` and `docs/20_ACTIVE_SPECS/prd.md`.
2. Choose the narrowest matching persona in `personas/` (or define one first if none fits).
3. Follow `protocol/plan-first-and-pr.md`: plan in `docs/50_SCRATCHPAD/` → review with `>` quotes → implement in a fresh session → verify with `unittest`.
