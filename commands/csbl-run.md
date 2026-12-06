---
description: "Pre-Flight Scoping + Domain Research + Single or 3-LLM Arena Compare + 2-3 Round Refinement (>=95) + Golden Template Distillation"
---

Load `skills/csbl-workflow-orchestrator/SKILL.md` and `docs/PREFLIGHT_PROTOCOL.md`, then guide the user through the CSBL end-to-end workflow for `$ARGUMENTS`:

1. **Pre-Flight Scoping Gate**: If target skill, audience/language, domain research (`facts.md`), execution mode (`single` vs `compare` across Claude·Codex·Gemini), refinement rounds (`1–3`), or target Peer-2 score (`90/93/95`) is unspecified, ask 1 concise clarifying message with recommended defaults (`compare` or `single`, `rounds=2–3`, `target=95`, `domain research=yes`).
2. **Domain Research Gate**: If enabled, verify regulatory/literature facts and lock `facts.md` with citations and `[확인 필요]` markers first.
3. **Execute & Refine**: Run the selected `csbl-*` skill (or `csbl run --skill ... --mode compare --rounds 3 --target 95.0 --distill`) and verify `Auto High = 0` + visual PNG self-check.
4. **Distill & Offer Evolution**: Present the winning deliverable, Peer-2 scores + Self-Bias Δ, and `distilled_template/`, and ask if the user wants to run `csbl evolve` to save improvements into `csbl_skills`.
