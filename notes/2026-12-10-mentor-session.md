# Mentor Session Notes & Transcript — 10 December 2026

**Date:** 10 December 2026  
**Mentors:** Prasanna Neelavar, Hemanth Sethuram  
**Team:** S Thanmayee, Yashwanth Gowda, Shahiba Arshiya Banu  
**Source:** Wispr Flow Session Transcription  

---

## Transcript Summary (Provided in Session)

> S Thanmayee will resolve GitHub issue #3 today using a plan-first Antigravity workflow; the team should have a demo by next Monday, starting with OpenCV object detection on 10 sample images.
>
> **Progress Update and Expectations**
> - S Thanmayee trimmed `requirements.md` as asked, created four persona folders, and shared sample videos with YASHWANTH GOWDA; now helping with video connections.
> - Prasanna Neelavar asked for honest, attentive answers, citing a missed earlier commitment to provide notes after every meeting.
> - S Thanmayee had not yet read issue #3 closely; it covers how the `develop` branch works and deleting some `assets` folders, plus Prasanna Neelavar's recommendations.
>
> **Plan-First Workflow with Antigravity**
> - Start Antigravity in the project folder on the right branch, paste the public issue URL, and ask it to plan the fix, not solve it.
> - Answer its questions, have it save the plan to a markdown document, then implement from that document, ideally in a fresh session.
> - Review the plan by adding notes with the markdown `>` quote marker; the agent picks them up and adjusts before implementing.
> - Keep an ad hoc notes directory (e.g. under `docs`) as a scratchpad for AI interactions and thoughts.
>
> **Project Direction: Congestion Model**
> - Core engine: turn traffic density capture into a mathematical model, then an algorithm that produces targeted decision recommendations, then simulate.
> - Later steps: object and object-size detection, weighted average on area availability, a congestion index, and real-time analytics.
> - Fast 'Type One' models were suggested alongside OpenCV and ML for real-time decisions, as they are faster than LLMs.
>
> **Repository Structure for AI Agents**
> - Use a `.agents` folder instead of tool-specific ones like `.gemini`, since most coding harnesses read from it; current work is fine, rename next time.
> - Structure: `agents.md`, `memory.md` for cross-session memory, and subfolders for `personas`, `protocol`, `skills`, and `templates`.
> - Useful personas: project manager, Python developer, analyst or requirements specialist, and a repository guardian that files things and keeps an index file.
> - Read about agent skills and browse `skills.sh` for relevant ones, especially computer vision skills.
> - Advanced option: custom agents defined with YAML front matter (`role`, `job`, `guardrails`) under `.agents`, using skills from the `skills` folder.
>
> **Using Personas and AI Effectively**
> - Hemanth Sethuram advised conversing open-endedly with AI, asking why, rather than command-and-accept.
> - Create narrow expert personas (e.g. graph algorithms, video analysis, OpenCV expert, Python programmer, test specialist) and invoke them per task.
> - Before each task, ask which expert fits; if no persona exists, define it first.
> - Use AI as a sparring partner: question each generated line, ask for comments on critical code, request simple then in-depth explanations.
> - Keep learning questions in a separate browser chat (e.g. ChatGPT) to keep the project context clean; read and be able to explain all generated code.
>
> **Computer Vision Approach**
> - Design before coding: OpenCV expert persona drafts algorithm and architecture, then Python and test personas implement and validate it.
> - Learn OpenCV vocabulary: detection, segmentation and identification are technically different and invoke different algorithms.
> - Do static image object detection first (`people`, `gates`, `roads`, `cars`, `motorbikes`, `scooters`), outputting objects with bounding boxes overlaid on the image.
> - Object tracking comes later: detection across frames, producing arrays of objects with tracking data to feed the mathematical model.
> - Use different box colors per object class, and write such details into requirements so generated code honours them.
> - Read about Haar cascades to understand how detection works, so code can be debugged and maintained.
>
> **Git Workflow and Repository Habits**
> - Do not commit directly to `Develop`; branch from `Develop`, commit, and raise a PR into `Develop`.
> - Example: a `mathematical model design` feature branch with assumptions and specifications, reviewed by all three, merged, then deleted.
> - Put everything in the repository, including scratch notes, except passwords, secrets, API keys and PII; externalizing thoughts aids review.

---

## Action Items
- [ ] **S Thanmayee:** Read Issue #3 and resolve it via PR into `Develop` using plan-first Antigravity workflow + attach this transcript.
- [ ] **Yashwanth Gowda:** Review Issue #3 and run OpenCV object detection on 10 sample images outputting per-class colored bounding boxes (via PR).
- [ ] **Team:** Prepare Monday demo focused on the congestion mathematical model and decision recommendation algorithm.
