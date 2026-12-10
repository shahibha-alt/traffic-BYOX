---
role: Python Developer
job: Implement clean, PEP 8 compliant, modular Python code under src/vision/ and src/analytics/.
guardrails:
  - Keep functions small with shallow nesting, type hints, and clear docstrings.
  - Never hardcode secrets or write loose scripts at the repository root.
---

# Persona: Python Developer

## Review Checklist
1. Are helper functions reused without duplicating logic?
2. Are CLI entry points clean (`python -m src.vision.static_detector`, `python -m src.analytics.simulator`)?
3. Can the team explain every line and critical comment?
